# Đọc slow query log

Slow query log ghi lại các truy vấn chạy lâu hơn ngưỡng `long_query_time`
(giây). Đây là nơi bắt đầu khi "hệ thống chậm" mà chưa biết vì sao.

Từ MariaDB 10.11, các biến có tên mới (`log_slow_query`,
`log_slow_query_time`, `log_slow_query_file`); tên cũ (`slow_query_log`,
`long_query_time`, `slow_query_log_file`) vẫn dùng được. Bài này dùng tên cũ để
chạy được trên mọi bản đang hỗ trợ.

## Bật log

Trên máy chủ thật, nên bật trong tệp cấu hình:

```ini
[mariadb]
slow_query_log = 1
long_query_time = 1
log_slow_verbosity = query_plan,explain
```

Thử nghiệm nhanh: ghi log vào **bảng** `mysql.slow_log` để đọc bằng SQL, và hạ
ngưỡng về 0 chỉ cho phiên hiện tại.

```sql
SET GLOBAL log_output = 'TABLE';
SET GLOBAL slow_query_log = 1;
SET SESSION long_query_time = 0;

CREATE TABLE so (n INT PRIMARY KEY);
INSERT INTO so SELECT seq FROM seq_1_to_50000;
SELECT COUNT(*) FROM so AS a JOIN so AS b ON b.n = a.n + 1 WHERE a.n % 7 = 0;

SELECT start_time, query_time, rows_sent, rows_examined, LEFT(sql_text, 80) AS cau_lenh
FROM mysql.slow_log
WHERE db = DATABASE()
ORDER BY start_time DESC
LIMIT 5;

SET SESSION long_query_time = 10;
SET GLOBAL slow_query_log = 0;
SET GLOBAL log_output = 'FILE';
```

## Đọc các trường

| Trường | Ý nghĩa | Dấu hiệu cần xem |
|---|---|---|
| `query_time` | tổng thời gian | lớn nhưng `rows_examined` nhỏ → chờ khoá hoặc I/O |
| `lock_time` | thời gian chờ khoá | cao → tranh chấp, giao dịch dài |
| `rows_examined` | số dòng đã đọc | lớn hơn `rows_sent` hàng nghìn lần → thiếu index |
| `rows_sent` | số dòng trả về | lớn → ứng dụng kéo quá nhiều dữ liệu |

Quy tắc đơn giản: tỉ lệ `rows_examined / rows_sent` cao là ứng viên đầu tiên cho
index (xem [Index ghép](index-ghep.md)).

## Gom nhóm thay vì đọc từng dòng

Một truy vấn 50 ms chạy 10 000 lần mỗi phút quan trọng hơn một truy vấn 5 giây
chạy mỗi ngày một lần. Gom các câu giống nhau (khác tham số) rồi sắp theo tổng
thời gian:

```bash
mariadb-dumpslow -s t -t 10 /var/lib/mysql/$(hostname)-slow.log
# hoặc
pt-query-digest /var/lib/mysql/$(hostname)-slow.log > bao-cao.txt
```

## Lưu ý

* `long_query_time = 0` ghi **mọi** truy vấn — chỉ bật ngắn hạn, theo dõi dung
  lượng đĩa.
* Slow log có thể chứa dữ liệu nhạy cảm nằm trong câu SQL (e-mail, số điện
  thoại). Phân quyền đọc tệp log tương ứng.
* `log_slow_rate_limit` lấy mẫu một phần truy vấn khi tải cao.
