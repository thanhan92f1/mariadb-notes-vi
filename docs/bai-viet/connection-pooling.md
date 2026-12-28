# Connection pooling

Mỗi kết nối MariaDB tốn bộ nhớ và (mặc định trên Linux) một luồng hệ điều hành.
Ứng dụng mở hàng nghìn kết nối "phòng khi cần" thường chậm hơn ứng dụng dùng
vài chục kết nối được tái sử dụng.

## Đo trước

```sql
SELECT VARIABLE_NAME, VARIABLE_VALUE
FROM information_schema.GLOBAL_STATUS
WHERE VARIABLE_NAME IN (
  'THREADS_CONNECTED', 'THREADS_RUNNING', 'MAX_USED_CONNECTIONS',
  'CONNECTIONS', 'ABORTED_CONNECTS', 'CONNECTION_ERRORS_MAX_CONNECTIONS',
  'THREADS_CREATED'
);

SELECT @@max_connections, @@thread_handling, @@thread_cache_size,
       @@wait_timeout, @@interactive_timeout;
```

* `Threads_running` (đang làm việc) thường nhỏ hơn nhiều `Threads_connected`
  (đang mở). Số luồng làm việc đồng thời hiệu quả chỉ cỡ vài lần số nhân CPU.
* `Max_used_connections` gần `max_connections` hoặc
  `Connection_errors_max_connections > 0` → đã có lúc hết chỗ.
* `Threads_created` tăng nhanh so với `Connections` → tăng `thread_cache_size`.

Xem ai đang giữ kết nối:

```sql
SELECT USER, SUBSTRING_INDEX(HOST, ':', 1) AS tu_may, COMMAND, COUNT(*) AS so_ket_noi,
       MAX(TIME) AS lau_nhat_giay
FROM information_schema.PROCESSLIST
GROUP BY USER, tu_may, COMMAND
ORDER BY so_ket_noi DESC;
```

Nhiều kết nối `Sleep` lâu là dấu hiệu pool phía ứng dụng quá lớn hoặc không trả
kết nối.

## Ba tầng pooling

1. **Pool trong ứng dụng** (HikariCP, SQLAlchemy pool, pool của driver Node/Go…).
   Đây là tầng quan trọng nhất. Tổng kết nối = số tiến trình/pod × kích thước
   pool mỗi tiến trình — con số này phải nhỏ hơn `max_connections` kèm biên.
2. **Proxy** (MaxScale, ProxySQL): gom kết nối từ nhiều ứng dụng, tách đọc/ghi.
   Hữu ích khi có rất nhiều tiến trình ngắn hạn (serverless, PHP-FPM lớn).
3. **Thread pool trong máy chủ** (`thread_handling = pool-of-threads`): máy chủ
   phục vụ nhiều kết nối bằng một số luồng giới hạn, giữ thông lượng ổn định
   khi số kết nối đồng thời rất lớn.

```ini
[mariadb]
thread_handling = pool-of-threads
# thread_pool_size mặc định bằng số nhân CPU
max_connections = 500
# cổng quản trị riêng, vẫn vào được khi pool đầy
extra_port = 3307
extra_max_connections = 5
```

`thread_handling` không đổi được khi đang chạy; cần khởi động lại.

## Giới hạn theo tài khoản

Một ứng dụng lỗi không nên chiếm hết kết nối của mọi ứng dụng khác:

```sql
CREATE USER 'app_bao_cao'@'%' IDENTIFIED BY 'doi-mat-khau-nay'
  WITH MAX_USER_CONNECTIONS 20;
SELECT User, Host, max_user_connections FROM mysql.user WHERE User = 'app_bao_cao';
DROP USER 'app_bao_cao'@'%';
```

## Kích thước pool ứng dụng

Bắt đầu nhỏ (ví dụ 10–20 kết nối mỗi tiến trình), đo độ trễ chờ lấy kết nối
từ pool, rồi mới tăng. Pool lớn hơn số luồng máy chủ thực sự chạy song song
được chỉ đẩy việc xếp hàng từ ứng dụng sang máy chủ. Đặt thời gian sống tối
đa của kết nối trong pool nhỏ hơn `wait_timeout` để tránh dùng kết nối đã bị
máy chủ đóng.
