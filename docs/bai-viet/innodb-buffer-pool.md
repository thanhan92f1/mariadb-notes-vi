# Kích thước InnoDB buffer pool

Buffer pool là vùng nhớ InnoDB dùng để giữ trang dữ liệu và trang index. Truy vấn
đọc trang có sẵn trong buffer pool thì không phải chờ đĩa; vì vậy đây thường là
tham số ảnh hưởng hiệu năng nhiều nhất.

## Bắt đầu từ đâu

* Máy chủ **chỉ chạy MariaDB**: điểm xuất phát phổ biến là khoảng 50–75% RAM,
  phần còn lại cho hệ điều hành, bộ nhớ theo kết nối (sort buffer, join buffer,
  bảng tạm) và page cache.
* Máy chủ **dùng chung** với ứng dụng: tính phần RAM thật sự dành cho MariaDB
  rồi mới áp tỉ lệ.
* Không cần lớn hơn tổng dữ liệu + index đang dùng (working set). Cơ sở dữ liệu
  2 GB không cần buffer pool 20 GB.

## Ước lượng dữ liệu InnoDB

```sql
SELECT ROUND(SUM(DATA_LENGTH + INDEX_LENGTH) / 1024 / 1024, 1) AS tong_mb,
       ROUND(SUM(INDEX_LENGTH) / 1024 / 1024, 1) AS index_mb
FROM information_schema.TABLES
WHERE ENGINE = 'InnoDB'
  AND TABLE_SCHEMA NOT IN ('mysql', 'information_schema', 'performance_schema', 'sys');
```

Con số này là kích thước trên đĩa (gồm cả khoảng trống trong trang), là trần
trên của working set. Phần "nóng" thực tế thường nhỏ hơn nhiều.

## Đo xem buffer pool có đủ không

```sql
SELECT @@innodb_buffer_pool_size / 1024 / 1024 AS buffer_pool_mb;

SELECT VARIABLE_NAME, VARIABLE_VALUE
FROM information_schema.GLOBAL_STATUS
WHERE VARIABLE_NAME IN (
  'INNODB_BUFFER_POOL_READ_REQUESTS',
  'INNODB_BUFFER_POOL_READS',
  'INNODB_BUFFER_POOL_PAGES_FREE',
  'INNODB_BUFFER_POOL_PAGES_DATA',
  'INNODB_BUFFER_POOL_PAGES_DIRTY'
);
```

* `Innodb_buffer_pool_read_requests`: số lần đọc trang logic.
* `Innodb_buffer_pool_reads`: số lần phải đọc từ đĩa vì trang không có sẵn.

Tỉ lệ đọc đĩa = `reads / read_requests`. Một con số tức thời ít ý nghĩa: hãy
lấy **hiệu** giữa hai lần đo cách nhau vài phút trong giờ cao điểm.

```sql
SELECT
  SUM(IF(VARIABLE_NAME = 'INNODB_BUFFER_POOL_READS', VARIABLE_VALUE + 0, 0)) /
  NULLIF(SUM(IF(VARIABLE_NAME = 'INNODB_BUFFER_POOL_READ_REQUESTS', VARIABLE_VALUE + 0, 0)), 0)
    AS ti_le_doc_dia
FROM information_schema.GLOBAL_STATUS
WHERE VARIABLE_NAME IN ('INNODB_BUFFER_POOL_READS', 'INNODB_BUFFER_POOL_READ_REQUESTS');
```

Nếu tỉ lệ đọc đĩa trong giờ cao điểm cao kéo dài *và* đĩa là nút cổ chai (độ trễ
I/O cao), tăng buffer pool có ích. Nếu `PAGES_FREE` luôn lớn, buffer pool đang
thừa.

## Đổi kích thước

`innodb_buffer_pool_size` đổi được khi đang chạy, nhưng cách MariaDB thực hiện
và các giới hạn liên quan đã thay đổi giữa các phiên bản. Kiểm tra tài liệu đúng phiên bản trước khi đổi
trên máy chủ thật. Ví dụ minh hoạ (không chạy tự động):

<!-- norun -->
```sql
SET GLOBAL innodb_buffer_pool_size = 8 * 1024 * 1024 * 1024;
```

Ghi giá trị mới vào tệp cấu hình để giữ sau khi khởi động lại:

```ini
[mariadb]
innodb_buffer_pool_size = 8G
```

## Đừng quên bộ nhớ theo kết nối

Mỗi kết nối có thể dùng thêm `sort_buffer_size`, `join_buffer_size`,
`tmp_table_size`… khi cần. Với hàng trăm kết nối đồng thời, phần này có thể lớn
hơn bạn nghĩ. Xem thêm [Connection pooling](connection-pooling.md).

```sql
SELECT @@max_connections, @@sort_buffer_size, @@join_buffer_size, @@tmp_table_size;
```
