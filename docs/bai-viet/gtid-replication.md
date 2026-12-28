# GTID replication

GTID (Global Transaction ID) đặt cho mỗi giao dịch trong binary log một mã duy
nhất dạng **`domain-server-seq`**, ví dụ `0-1-1543`:

* `domain_id` (`gtid_domain_id`): luồng sao chép độc lập; thường là `0`, chỉ
  dùng giá trị khác khi nhiều primary cùng ghi (multi-source, ghi ở nhiều nơi).
* `server_id`: máy chủ tạo ra giao dịch.
* `seq`: số thứ tự tăng dần trong domain.

Nhờ GTID, replica nhớ "đã áp dụng tới đâu" bằng một giá trị duy nhất thay vì
cặp (tên tệp binlog, vị trí), nên đổi primary dễ hơn nhiều.

## Ba biến cần biết

```sql
SELECT @@gtid_domain_id   AS domain,
       @@server_id        AS server,
       @@gtid_binlog_pos  AS da_ghi_vao_binlog,
       @@gtid_slave_pos   AS da_ap_dung_khi_lam_replica,
       @@gtid_current_pos AS vi_tri_hien_tai;
```

* `gtid_binlog_pos`: GTID cuối cùng đã ghi vào binary log của máy này.
* `gtid_slave_pos`: GTID cuối cùng đã áp dụng **qua sao chép**.
* `gtid_current_pos`: kết hợp hai giá trị trên — vị trí "mới nhất" mà máy này
  biết.

Thử tạo vài giao dịch và quan sát `gtid_binlog_pos` tăng (máy chủ cần bật
binary log):

```sql
CREATE TABLE nhat_ky (id INT AUTO_INCREMENT PRIMARY KEY, ghi_chu VARCHAR(50));
INSERT INTO nhat_ky (ghi_chu) VALUES ('một'), ('hai');
SELECT @@gtid_binlog_pos;
SHOW BINLOG EVENTS LIMIT 10;
```

## Dựng replica bằng GTID

Trên **primary** — tài khoản riêng cho sao chép, chỉ đủ quyền:

```sql
CREATE USER 'repl'@'%' IDENTIFIED BY 'doi-mat-khau-nay';
GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%';
SHOW GRANTS FOR 'repl'@'%';
DROP USER 'repl'@'%';
```

Trong thực tế, thay `'%'` bằng địa chỉ/mạng của replica và bật TLS.

Trên **replica** (cần hai máy chủ nên không chạy tự động):

1. Khôi phục bản sao lưu nhất quán của primary (`mariadb-backup` hoặc
   `mariadb-dump --single-transaction --gtid --master-data`). Bản sao lưu cho
   biết GTID tại thời điểm chụp.
2. Đặt vị trí bắt đầu và kết nối:

<!-- norun -->
```sql
SET GLOBAL gtid_slave_pos = '0-1-1543';
CHANGE MASTER TO
  MASTER_HOST = 'primary.example.internal',
  MASTER_USER = 'repl',
  MASTER_PASSWORD = '...',
  MASTER_SSL = 1,
  MASTER_USE_GTID = slave_pos;
START SLAVE;
SHOW SLAVE STATUS\G
```

Trong `SHOW SLAVE STATUS`, xem `Slave_IO_Running`, `Slave_SQL_Running` (đều
`Yes`), `Seconds_Behind_Master`, `Gtid_IO_Pos`, `Last_SQL_Error`.

## `slave_pos` hay `current_pos`?

* `MASTER_USE_GTID = slave_pos`: tiếp tục từ GTID đã áp dụng qua sao chép. Đây là
  lựa chọn an toàn mặc định.
* `current_pos`: tính cả giao dịch ghi trực tiếp trên máy này. Hữu ích khi đổi
  vai primary/replica, nhưng nếu ai đó lỡ ghi lên replica, vị trí sẽ "nhảy" và
  sao chép có thể lỗi.

Nên đặt replica `read_only = ON` để tránh ghi nhầm (tài khoản có quyền
`READ_ONLY ADMIN` vẫn ghi được, nên đừng cấp quyền đó cho ứng dụng).

## Kiểm tra độ trễ bằng GTID

So `@@gtid_binlog_pos` trên primary với `@@gtid_slave_pos` trên replica; hoặc
dùng `MASTER_GTID_WAIT('0-1-1600', 5)` trên replica để chờ tới một GTID cụ thể
(hữu ích khi cần "đọc sau khi ghi").

```sql
SELECT MASTER_GTID_WAIT(@@gtid_binlog_pos, 1) AS ket_qua;
```

Kết quả `0` nghĩa là đã tới vị trí, `-1` là hết thời gian chờ. Câu trên chỉ để
minh hoạ cú pháp: kết quả trên một máy chủ đơn lẻ tuỳ vai trò của nó, hãy chạy
trên replica thật để thấy ý nghĩa.
