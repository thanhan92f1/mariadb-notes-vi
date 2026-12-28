# Nâng cấp 10.11 lên 11.4

10.11 và 11.4 đều là bản hỗ trợ dài hạn (LTS). Đi từ 10.11 lên 11.4 là bước qua
năm bản phát hành tính năng (11.0–11.4), nên cần đọc kỹ thay đổi thay vì chỉ
đổi gói. Bài này tóm tắt các điểm hay gây bất ngờ; nguồn chính thức là trang
"Upgrading from MariaDB 10.11 to MariaDB 11.4" và ghi chú phát hành từng bản.

## Những thay đổi đáng chú ý

| Thay đổi | Từ bản | Việc cần làm |
|---|---|---|
| Mô hình chi phí của optimizer viết lại | 11.0 | so kế hoạch (`EXPLAIN`) các truy vấn quan trọng trước và sau |
| InnoDB change buffer bị gỡ | 11.0 | bỏ tinh chỉnh `innodb_change_buffering` khỏi cấu hình |
| `ALTER TABLE` dạng `ALGORITHM=COPY` cho phép ghi đồng thời (`LOCK=NONE`) | 11.2 | xem lại quy trình đổi schema |
| Máy chủ bật SSL mặc định (tự sinh chứng chỉ nếu chưa có); client bật `--ssl-verify-server-cert` mặc định | 11.4 | kiểm tra client cũ, script, kết nối replica |
| Bỏ `innodb_defragment*`, `old_alter_table`, `debug_no_thread_alarm` | 11.x | xoá khỏi tệp cấu hình, nếu không máy chủ không khởi động |
| `innodb_purge_batch_size` mặc định 300 → 1000 | 11.x | biết để so sánh khi đo |
| Không dùng nữa: `tx_isolation`, `tx_read_only`, `innodb_purge_rseg_truncate_frequency` | 11.x | đổi sang `transaction_isolation`, `transaction_read_only` |

Ngoài ra 11.4 có thêm nhiều tính năng mới (ví dụ `mariadb-dump --parallel`,
`max_binlog_total_size`), không ảnh hưởng tới việc nâng cấp.

## Trước khi nâng cấp: kiểm tra trên 10.11

Tìm biến đã bị gỡ hoặc không dùng nữa đang được đặt khác mặc định trong cấu
hình (truy vấn này chạy được trên cả 10.11 và 11.4; trên 11.4 các biến đã gỡ
đơn giản là không còn):

```sql
SELECT VARIABLE_NAME, GLOBAL_VALUE, DEFAULT_VALUE, GLOBAL_VALUE_ORIGIN
FROM information_schema.SYSTEM_VARIABLES
WHERE VARIABLE_NAME IN (
  'INNODB_DEFRAGMENT', 'OLD_ALTER_TABLE', 'INNODB_CHANGE_BUFFERING',
  'TX_ISOLATION', 'TX_READ_ONLY', 'INNODB_PURGE_RSEG_TRUNCATE_FREQUENCY',
  'INNODB_PURGE_BATCH_SIZE'
)
ORDER BY VARIABLE_NAME;
```

`GLOBAL_VALUE_ORIGIN = CONFIG` nghĩa là giá trị đến từ tệp cấu hình — đó là dòng
cần xem lại.

Lưu kế hoạch thực thi của các truy vấn quan trọng để so sau khi nâng cấp:

```sql
CREATE TABLE don_hang (
  id INT PRIMARY KEY,
  khach_id INT NOT NULL,
  ngay DATE NOT NULL,
  tong DECIMAL(12, 2) NOT NULL,
  KEY (khach_id, ngay)
);
INSERT INTO don_hang
SELECT seq, seq MOD 500, '2026-01-01' + INTERVAL (seq MOD 300) DAY, seq MOD 997
FROM seq_1_to_20000;
ANALYZE TABLE don_hang;

EXPLAIN FORMAT=JSON
SELECT khach_id, SUM(tong) FROM don_hang
WHERE ngay >= '2026-06-01' GROUP BY khach_id ORDER BY SUM(tong) DESC LIMIT 10;
```

## Quy trình

1. **Sao lưu** (xem [Sao lưu và PITR](backup-pitr.md)) và khôi phục thử bản sao
   lưu.
2. **Nâng cấp bản thử** từ bản sao lưu, chạy bộ kiểm thử của ứng dụng và so
   `EXPLAIN` các truy vấn quan trọng.
3. Có replica: nâng cấp **replica trước**, cho chạy một thời gian, rồi chuyển
   vai trò primary. Replica mới hơn nhận được binlog từ primary cũ hơn, không
   nên làm ngược lại.
4. Trên từng máy: dừng máy chủ sạch, đổi kho gói sang 11.4, cài gói, sửa cấu
   hình, khởi động, chạy `mariadb-upgrade` (với xác thực `unix_socket`:
   `sudo mariadb-upgrade`).
5. Theo dõi slow log và cảnh báo trong vài ngày đầu.

## Sau khi nâng cấp

```sql
SELECT VERSION();
SHOW WARNINGS;
SELECT @@have_ssl, @@ssl_cert IS NOT NULL AS co_chung_chi;
SELECT @@innodb_purge_batch_size;
```

Nếu một client cũ không kết nối được vì kiểm tra chứng chỉ, cách đúng là cấp
chứng chỉ hợp lệ (hoặc cấu hình CA) cho client; tắt kiểm tra
(`--disable-ssl-verify-server-cert`) chỉ là giải pháp tạm.
