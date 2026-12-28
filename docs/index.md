# Ghi chép MariaDB

Ghi chép kỹ thuật cá nhân về MariaDB, viết bằng tiếng Việt. Mỗi bài đi thẳng vào
một vấn đề vận hành hoặc thiết kế, kèm câu SQL chạy được.

!!! note "Dự án cá nhân độc lập"
    Không phải sản phẩm chính thức của, và không được MariaDB Foundation hay
    MariaDB plc bảo trợ. MariaDB là nhãn hiệu của MariaDB plc / MariaDB Foundation.

## Cách các ví dụ được kiểm chứng

Mọi khối ` ```sql ` trong các bài được CI trích ra và chạy trên container
MariaDB **11.4** và **11.8** (máy chủ bật binary log và
`innodb_ft_min_token_size = 1`). Khối chỉ chạy trên 11.8 được đánh dấu; khối
minh hoạ không chạy được (ví dụ cần hai máy chủ) được bỏ qua và ghi rõ trong bài.
Kết quả cụ thể (số dòng, thời gian) phụ thuộc máy của bạn.

## Danh sách bài

| Bài | Nội dung |
|---|---|
| [Kích thước InnoDB buffer pool](bai-viet/innodb-buffer-pool.md) | ước lượng working set, tỉ lệ đọc đĩa, đổi kích thước |
| [Đọc slow query log](bai-viet/slow-log.md) | bật log, ghi vào bảng, đọc các trường quan trọng |
| [Index ghép](bai-viet/index-ghep.md) | tiền tố trái, bằng trước khoảng sau, index phủ |
| [GTID replication](bai-viet/gtid-replication.md) | `domain-server-seq`, các biến `gtid_*_pos`, dựng replica |
| [utf8mb4 và collation tiếng Việt](bai-viet/utf8mb4-collation-tieng-viet.md) | chọn collation theo mục đích cột |
| [MariaDB Vector cơ bản](bai-viet/mariadb-vector-co-ban.md) | `VECTOR`, khoảng cách, `VECTOR INDEX` |
| [Sao lưu và PITR](bai-viet/backup-pitr.md) | `mariadb-dump`, `mariadb-backup`, binary log |
| [Nâng cấp 10.11 lên 11.4](bai-viet/nang-cap-10-11-len-11-4.md) | những gì thay đổi, cách kiểm tra |
| [Connection pooling](bai-viet/connection-pooling.md) | `max_connections`, thread pool, pool phía ứng dụng |
| [MCP và agent làm việc với DB an toàn](bai-viet/mcp-agent-an-toan.md) | quyền tối thiểu, role, giới hạn tài nguyên |
