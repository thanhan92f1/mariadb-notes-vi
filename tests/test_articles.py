from pathlib import Path

import yaml

from tools.run_sql_examples import build_script, extract, runnable

ROOT = Path(__file__).parent.parent
ARTICLES = sorted((ROOT / "docs" / "bai-viet").glob("*.md"))


def _nav_paths(node: object) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, list):
        return [p for item in node for p in _nav_paths(item)]
    if isinstance(node, dict):
        return [p for value in node.values() for p in _nav_paths(value)]
    return []


def test_every_article_is_in_nav_and_index() -> None:
    config = yaml.safe_load((ROOT / "mkdocs.yml").read_text(encoding="utf-8"))
    nav = set(_nav_paths(config["nav"]))
    index = (ROOT / "docs" / "index.md").read_text(encoding="utf-8")
    assert 8 <= len(ARTICLES) <= 10
    for article in ARTICLES:
        assert f"bai-viet/{article.name}" in nav
        assert f"(bai-viet/{article.name})" in index


def test_every_article_has_runnable_sql() -> None:
    for article in ARTICLES:
        blocks = runnable(extract(article), (11, 8))
        assert blocks, f"{article.name} has no runnable SQL"
        script, _ = build_script(blocks)
        assert script.strip().endswith(";"), article.name


def test_markers(tmp_path: Path) -> None:
    md = tmp_path / "a.md"
    md.write_text(
        "```sql\nSELECT 1;\n```\n<!-- norun -->\n```sql\nBROKEN;\n```\n"
        "<!-- requires: 11.8 -->\n```sql\nSELECT 2;\n```\n"
    )
    blocks = extract(md)
    assert [b.sql for b in runnable(blocks, (11, 4))] == ["SELECT 1;"]
    assert [b.sql for b in runnable(blocks, (11, 8))] == ["SELECT 1;", "SELECT 2;"]
