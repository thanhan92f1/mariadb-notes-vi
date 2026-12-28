"""Extract ```sql blocks from Markdown and run them against MariaDB.

Each Markdown file runs in its own fresh database, all its blocks in one
client session (so ``SET SESSION`` carries over), via the ``mariadb`` client
inside a container (``docker exec``).

Markers on the line before a fence:
  ``<!-- norun -->``          skip the block (illustrative / expected error)
  ``<!-- requires: 11.8 -->`` skip on older servers

usage: run_sql_examples.py CONTAINER FILE_OR_DIR...
       (root password in MYSQL_PWD)
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

FENCE_RE = re.compile(r"^```sql\s*$")
MARKER_RE = re.compile(r"^<!--\s*(norun|requires:\s*(\d+)\.(\d+))\s*-->\s*$")
ERROR_LINE_RE = re.compile(r"at line (\d+)")


@dataclass(frozen=True)
class Block:
    path: Path
    line: int  # line number of the opening fence in the Markdown file
    sql: str
    norun: bool
    requires: tuple[int, int] | None


def extract(path: Path) -> list[Block]:
    lines = path.read_text(encoding="utf-8").splitlines()
    blocks: list[Block] = []
    i = 0
    while i < len(lines):
        if FENCE_RE.match(lines[i]):
            marker = MARKER_RE.match(lines[i - 1]) if i > 0 else None
            start = i
            i += 1
            body: list[str] = []
            while i < len(lines) and lines[i].strip() != "```":
                body.append(lines[i])
                i += 1
            norun = bool(marker and marker.group(1) == "norun")
            requires = (
                (int(marker.group(2)), int(marker.group(3))) if marker and marker.group(2) else None
            )
            blocks.append(Block(path, start + 1, "\n".join(body), norun, requires))
        i += 1
    return blocks


def runnable(blocks: list[Block], version: tuple[int, int]) -> list[Block]:
    return [b for b in blocks if not b.norun and (b.requires is None or version >= b.requires)]


def build_script(blocks: list[Block]) -> tuple[str, list[tuple[int, Block]]]:
    """Concatenate blocks; return script and (first script line, block) index."""
    parts: list[str] = []
    index: list[tuple[int, Block]] = []
    line = 1
    for block in blocks:
        index.append((line, block))
        text = block.sql.rstrip() + "\n"
        parts.append(text)
        line += text.count("\n")
    return "".join(parts), index


def block_for_line(index: list[tuple[int, Block]], line: int) -> Block:
    current = index[0][1]
    for start, block in index:
        if start <= line:
            current = block
    return current


def _mariadb(container: str, args: list[str], stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            "docker",
            "exec",
            "-i",
            "-e",
            f"MYSQL_PWD={os.environ.get('MYSQL_PWD', '')}",
            container,
            "mariadb",
            "-uroot",
            "--default-character-set=utf8mb4",
            *args,
        ],
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )


def server_version(container: str) -> tuple[int, int]:
    out = _mariadb(container, ["-N", "-e", "SELECT VERSION()"]).stdout.strip()
    major, minor = out.split(".")[:2]
    return int(major), int(minor)


def run_file(container: str, path: Path, version: tuple[int, int]) -> str | None:
    blocks = runnable(extract(path), version)
    if not blocks:
        return None
    db = "ex_" + hashlib.sha1(str(path).encode()).hexdigest()[:12]
    setup = f"DROP DATABASE IF EXISTS {db}; CREATE DATABASE {db} CHARACTER SET utf8mb4;"
    result = _mariadb(container, ["-e", setup])
    if result.returncode != 0:
        return f"{path}: cannot create database: {result.stderr.strip()}"
    script, index = build_script(blocks)
    result = _mariadb(container, ["--table", db], stdin=script)
    if result.returncode == 0:
        print(f"ok   {path} ({len(blocks)} blocks)")
        return None
    match = ERROR_LINE_RE.search(result.stderr)
    where = ""
    if match:
        block = block_for_line(index, int(match.group(1)))
        where = f" (block at {block.path}:{block.line})"
    return f"FAIL {path}{where}: {result.stderr.strip()}"


def markdown_files(targets: list[str]) -> list[Path]:
    files: list[Path] = []
    for target in targets:
        p = Path(target)
        files.extend(sorted(p.rglob("*.md")) if p.is_dir() else [p])
    return files


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    container, targets = argv[0], argv[1:]
    version = server_version(container)
    print(f"MariaDB {version[0]}.{version[1]}")
    failures = [f for f in (run_file(container, p, version) for p in markdown_files(targets)) if f]
    for failure in failures:
        print(failure)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
