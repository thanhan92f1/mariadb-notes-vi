# MCP và agent làm việc với DB an toàn

Cho một AI agent (qua MCP server hoặc công cụ tương tự) truy cập cơ sở dữ liệu
là cho một chương trình **tự sinh SQL** chạy với quyền bạn cấp. Agent có thể
hiểu sai yêu cầu, bị prompt injection từ dữ liệu nó đọc, hoặc đơn giản viết một
truy vấn quét cả bảng lớn. Vì vậy ranh giới an toàn phải nằm **trong máy chủ
cơ sở dữ liệu**, không nằm trong lời dặn agent.

!!! warning "Về MCP server chính thức"
    Kho `MariaDB/mcp` trên GitHub được đánh dấu là deprecated. Kiểm tra trạng
    thái hiện tại và giải pháp thay thế trước khi chọn công cụ. Các nguyên tắc
    dưới đây áp dụng cho bất kỳ MCP server nào.

## Nguyên tắc

1. **Tài khoản riêng cho agent**, không dùng chung với ứng dụng hay người.
2. **Chỉ đọc** theo mặc định; quyền ghi (nếu thật cần) cấp trên bảng cụ thể.
3. **Chỉ thấy cột cần thiết**: che dữ liệu cá nhân bằng view.
4. **Giới hạn tài nguyên**: thời gian mỗi câu, số kết nối, số truy vấn mỗi giờ.
5. **Không chạy trên primary** khi có thể: trỏ agent vào replica chỉ đọc.
6. **Ghi nhật ký** những gì agent đã chạy.

## Dữ liệu mẫu

```sql
CREATE TABLE khach_hang (
  id INT PRIMARY KEY,
  ho_ten VARCHAR(100) NOT NULL,
  email VARCHAR(200) NOT NULL,
  so_dien_thoai VARCHAR(20) NOT NULL,
  tinh_thanh VARCHAR(50) NOT NULL,
  ngay_tao DATE NOT NULL
) DEFAULT CHARSET=utf8mb4;

INSERT INTO khach_hang VALUES
  (1, 'Nguyễn Văn A', 'a@example.com', '0900000001', 'Hà Nội', '2026-01-05'),
  (2, 'Trần Thị B', 'b@example.com', '0900000002', 'Đà Nẵng', '2026-02-11'),
  (3, 'Lê Văn C', 'c@example.com', '0900000003', 'Hà Nội', '2026-03-20');
```

## View che dữ liệu cá nhân

```sql
CREATE SQL SECURITY DEFINER VIEW v_khach_hang_an_danh AS
SELECT id, tinh_thanh, ngay_tao
FROM khach_hang;

SELECT tinh_thanh, COUNT(*) AS so_khach FROM v_khach_hang_an_danh GROUP BY tinh_thanh;
```

Agent được quyền trên **view**, không được quyền trên bảng gốc: nó trả lời được
"khách ở đâu nhiều nhất" mà không đọc được email hay số điện thoại.

## Role chỉ đọc và tài khoản có giới hạn

```sql
CREATE ROLE agent_doc;
SET @grant_sql = CONCAT('GRANT SELECT ON ', DATABASE(), '.v_khach_hang_an_danh TO agent_doc');
PREPARE g FROM @grant_sql;
EXECUTE g;
DEALLOCATE PREPARE g;

CREATE USER 'mcp_agent'@'localhost' IDENTIFIED BY 'doi-mat-khau-nay'
  WITH MAX_USER_CONNECTIONS 2
       MAX_QUERIES_PER_HOUR 600
       MAX_STATEMENT_TIME 5;
GRANT agent_doc TO 'mcp_agent'@'localhost';
SET DEFAULT ROLE agent_doc FOR 'mcp_agent'@'localhost';

SHOW GRANTS FOR 'mcp_agent'@'localhost';
SHOW GRANTS FOR agent_doc;
SELECT User, max_user_connections, max_questions, max_statement_time
FROM mysql.user WHERE User = 'mcp_agent';
```

* `MAX_STATEMENT_TIME 5`: mọi câu lệnh của tài khoản này bị dừng sau 5 giây.
* `MAX_QUERIES_PER_HOUR`: chặn vòng lặp vô tận của agent.
* Dùng **role** để thay đổi quyền một chỗ cho mọi agent.
* Trong thực tế, thay `'localhost'` bằng đúng địa chỉ máy chạy MCP server và
  lưu mật khẩu trong kho bí mật, không ghi trong cấu hình agent.

Dọn dẹp ví dụ:

```sql
DROP USER 'mcp_agent'@'localhost';
DROP ROLE agent_doc;
```

## Những gì không nên làm

* Cho agent dùng tài khoản `root` hoặc tài khoản của ứng dụng chính.
* Cấp `ALL PRIVILEGES`, `FILE`, `SUPER`, `PROCESS` hay quyền quản trị binlog.
* Dựa vào lời dặn "chỉ chạy SELECT" trong prompt thay vì quyền thật.
* Để agent đọc bảng chứa nội dung do người ngoài nhập (bình luận, ticket) mà
  không lường trước prompt injection trong dữ liệu đó.

## Ghi nhật ký

Bật audit plugin cho riêng tài khoản agent để biết agent đã chạy gì:

```ini
[mariadb]
plugin_load_add = server_audit
server_audit_logging = ON
server_audit_events = CONNECT,QUERY
server_audit_incl_users = mcp_agent
```

Nhật ký có thể chứa dữ liệu nhạy cảm trong câu SQL; phân quyền và đặt thời hạn
lưu tương ứng.
