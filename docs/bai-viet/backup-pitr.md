# Sao lưu và khôi phục tới thời điểm (PITR)

Một chiến lược sao lưu đủ dùng gồm ba phần:

1. **Bản sao lưu đầy đủ** định kỳ (logic hoặc vật lý).
2. **Binary log** liên tục từ sau bản sao lưu đó.
3. **Khôi phục thử** định kỳ — bản sao lưu chưa từng khôi phục thử thì chưa
   chắc dùng được.

## Logic: mariadb-dump

```bash
mariadb-dump --single-transaction --routines --triggers --events \
  --master-data=2 --gtid --all-databases | zstd > full-$(date +%F).sql.zst
```

* `--single-transaction`: ảnh chụp nhất quán với bảng InnoDB, không khoá bảng.
* `--master-data=2`: ghi vị trí binlog (dạng chú thích) vào đầu tệp — điểm bắt
  đầu phát lại binlog khi PITR. Với `--gtid`, vị trí được ghi dạng GTID.
* Dễ đọc, khôi phục được từng bảng, nhưng chậm với dữ liệu lớn (khôi phục phải
  dựng lại toàn bộ index).

## Vật lý: mariadb-backup

```bash
mariadb-backup --backup --target-dir=/backup/full --user=backup --password=...
mariadb-backup --prepare --target-dir=/backup/full
# khôi phục: dừng máy chủ, thư mục dữ liệu rỗng
mariadb-backup --copy-back --target-dir=/backup/full
chown -R mysql:mysql /var/lib/mysql
```

Bước `--prepare` áp dụng redo log để bản sao nhất quán — bắt buộc trước khi
khôi phục. Tệp `xtrabackup_binlog_info` trong thư mục sao lưu cho biết vị trí
binlog/GTID tại thời điểm sao lưu.

Tài khoản sao lưu chỉ cần quyền vừa đủ:

```sql
CREATE USER 'backup'@'localhost' IDENTIFIED BY 'doi-mat-khau-nay';
GRANT RELOAD, PROCESS, LOCK TABLES, BINLOG MONITOR ON *.* TO 'backup'@'localhost';
SHOW GRANTS FOR 'backup'@'localhost';
DROP USER 'backup'@'localhost';
```

## Binary log: điều kiện của PITR

```sql
SELECT @@log_bin, @@binlog_format, @@expire_logs_days, @@max_binlog_size;
SHOW BINARY LOGS;
SHOW BINLOG STATUS;
FLUSH BINARY LOGS;
SHOW BINARY LOGS;
```

* `binlog_format = ROW` (mặc định) là lựa chọn an toàn cho phát lại.
* Thời gian giữ binlog (`binlog_expire_logs_seconds` hoặc `expire_logs_days`)
  phải dài hơn khoảng cách giữa hai lần sao lưu đầy đủ, cộng biên an toàn.
* Chép binlog ra nơi khác thường xuyên; binlog chỉ nằm trên máy chủ hỏng thì
  không cứu được gì.

## Khôi phục tới trước sự cố

Ví dụ: 14:05 có người chạy nhầm `DELETE`. Khôi phục bản sao lưu đêm qua, rồi phát
lại binlog từ vị trí của bản sao lưu tới **trước** 14:05:

```bash
mariadb-binlog --start-position=<vị trí trong bản sao lưu> \
  --stop-datetime="2026-12-28 14:04:59" \
  mariadb-bin.000042 mariadb-bin.000043 | mariadb
```

Khi dùng GTID: `--start-position` nhận được cả GTID (ví dụ `0-1-1543`) với các bản
`mariadb-binlog` gần đây. Có thể tìm chính xác sự kiện gây lỗi bằng
`mariadb-binlog --verbose` rồi dừng ngay trước nó (`--stop-position`).

## Kiểm tra sau khi khôi phục

```sql
CHECK TABLE mysql.user;
SELECT TABLE_SCHEMA, COUNT(*) AS so_bang
FROM information_schema.TABLES
WHERE TABLE_SCHEMA NOT IN ('information_schema', 'performance_schema', 'sys')
GROUP BY TABLE_SCHEMA;
```

So số bảng, số dòng các bảng quan trọng và vài truy vấn nghiệp vụ với kỳ vọng;
ghi lại thời gian khôi phục (RTO) thực tế.
