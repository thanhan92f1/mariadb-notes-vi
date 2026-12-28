# mariadb-notes-vi

[English](README.md)

Ghi chép kỹ thuật cá nhân về MariaDB bằng tiếng Việt, xuất bản dưới dạng trang
MkDocs Material: <https://thanhan92f1.github.io/mariadb-notes-vi/>.

> Dự án cá nhân độc lập. Không phải sản phẩm chính thức của, và không được
> MariaDB Foundation hay MariaDB plc bảo trợ. MariaDB là nhãn hiệu của MariaDB
> plc / MariaDB Foundation.

## Các bài

| Bài | Chủ đề |
|---|---|
| `innodb-buffer-pool.md` | kích thước InnoDB buffer pool, đo đọc đĩa |
| `slow-log.md` | bật và đọc slow query log |
| `index-ghep.md` | index ghép: tiền tố trái, bằng trước khoảng sau, index phủ |
| `gtid-replication.md` | GTID của MariaDB, `gtid_*_pos`, dựng replica |
| `utf8mb4-collation-tieng-viet.md` | utf8mb4 và chọn collation tiếng Việt |
| `mariadb-vector-co-ban.md` | `VECTOR`, hàm khoảng cách, `VECTOR INDEX` |
| `backup-pitr.md` | `mariadb-dump`, `mariadb-backup`, khôi phục tới thời điểm |
| `nang-cap-10-11-len-11-4.md` | nâng cấp 10.11 lên 11.4 |
| `connection-pooling.md` | kết nối, thread pool, pool phía ứng dụng |
| `mcp-agent-an-toan.md` | quyền tối thiểu cho AI agent / MCP server |

## Mọi ví dụ SQL đều được chạy

CI trích mọi khối ` ```sql ` và chạy trên container MariaDB **11.4** và
**11.8** (bật binary log), mỗi bài một database mới và một phiên client.
Đánh dấu:

* `<!-- norun -->` trước khối: chỉ minh hoạ (cần hai máy chủ, đổi bộ nhớ máy
  chủ…).
* `<!-- requires: 11.8 -->`: chỉ chạy trên 11.8 (MariaDB Vector).

```bash
pip install -r requirements.txt
mkdocs serve                      # xem trước
docker run -d --name db -e MARIADB_ROOT_PASSWORD=pw mariadb:11.8 --log-bin
MYSQL_PWD=pw python tools/run_sql_examples.py db docs
```

## CI

* `mkdocs build --strict`
* markdownlint, kiểm thử bộ chạy SQL và mục lục
* ví dụ SQL trên 11.4 và 11.8
* triển khai GitHub Pages từ `main`

## Giấy phép

Văn bản: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mã (công
cụ, kiểm thử, workflow): MIT. Xem [LICENSE](LICENSE).
