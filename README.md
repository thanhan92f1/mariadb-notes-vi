# mariadb-notes-vi

[Tiếng Việt](README.vi.md)

Personal technical notes about MariaDB, written in Vietnamese and published as a
MkDocs Material site: <https://thanhan92f1.github.io/mariadb-notes-vi/>.

> An independent personal project. Not an official product of, and not endorsed
> by, the MariaDB Foundation or MariaDB plc. MariaDB is a trademark of MariaDB
> plc / MariaDB Foundation.

## Articles

| Article | Topic |
|---|---|
| `innodb-buffer-pool.md` | sizing the InnoDB buffer pool, measuring disk reads |
| `slow-log.md` | enabling and reading the slow query log |
| `index-ghep.md` | composite indexes: leftmost prefix, equality before range, covering |
| `gtid-replication.md` | MariaDB GTID, `gtid_*_pos`, setting up a replica |
| `utf8mb4-collation-tieng-viet.md` | utf8mb4 and choosing a Vietnamese collation |
| `mariadb-vector-co-ban.md` | `VECTOR`, distance functions, `VECTOR INDEX` |
| `backup-pitr.md` | `mariadb-dump`, `mariadb-backup`, point-in-time recovery |
| `nang-cap-10-11-len-11-4.md` | upgrading from 10.11 to 11.4 |
| `connection-pooling.md` | connections, thread pool, application pools |
| `mcp-agent-an-toan.md` | least privilege for AI agents / MCP servers |

## Every SQL example is executed

CI extracts every ` ```sql ` block and runs it against MariaDB **11.4** and
**11.8** containers (binary log enabled), one fresh database per article and
one client session per article. Markers:

* `<!-- norun -->` before a block: illustrative only (needs two servers, changes
  server memory, …).
* `<!-- requires: 11.8 -->`: run only on 11.8 (MariaDB Vector).

```bash
pip install -r requirements.txt
mkdocs serve                      # preview
docker run -d --name db -e MARIADB_ROOT_PASSWORD=pw mariadb:11.8 --log-bin
MYSQL_PWD=pw python tools/run_sql_examples.py db docs
```

## CI

* `mkdocs build --strict`
* markdownlint, unit tests for the SQL runner and the navigation
* SQL examples on 11.4 and 11.8
* deploy to GitHub Pages from `main`

## License

Text: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code (tools,
tests, workflows): MIT. See [LICENSE](LICENSE).
