# Index ghép (composite index)

Index ghép `(a, b, c)` được sắp theo `a`, rồi `b` trong cùng `a`, rồi `c`. Hiểu
điều này là đủ để suy ra khi nào index được dùng.

## Quy tắc tiền tố trái

`(a, b, c)` dùng được cho điều kiện trên `a`; `a` và `b`; `a`, `b` và `c`. Không
dùng được để tìm theo `b` hoặc `c` khi thiếu `a` (cùng lắm là quét toàn index).

```sql
CREATE TABLE dat_phong (
  id INT PRIMARY KEY,
  khach_san_id INT NOT NULL,
  trang_thai CHAR(1) NOT NULL,
  ngay_den DATE NOT NULL,
  so_dem TINYINT NOT NULL
) ENGINE=InnoDB;

INSERT INTO dat_phong
SELECT seq, seq MOD 100, ELT(1 + seq MOD 3, 'M', 'X', 'H'),
       '2026-01-01' + INTERVAL (seq MOD 365) DAY, 1 + seq MOD 5
FROM seq_1_to_30000;

ALTER TABLE dat_phong ADD INDEX idx_ks_tt_ngay (khach_san_id, trang_thai, ngay_den);
ANALYZE TABLE dat_phong;
```

```sql
-- Dùng cả ba cột của index
EXPLAIN SELECT id FROM dat_phong
WHERE khach_san_id = 5 AND trang_thai = 'X' AND ngay_den >= '2026-06-01';

-- Thiếu cột đầu: không tìm theo index được
EXPLAIN SELECT id FROM dat_phong WHERE trang_thai = 'X' AND ngay_den >= '2026-06-01';
```

## Bằng trước, khoảng sau

Sau cột so sánh khoảng (`>`, `<`, `BETWEEN`) đầu tiên, các cột phía sau không
còn giúp thu hẹp phạm vi tìm. Vì vậy đặt cột so sánh bằng lên trước:

```sql
-- Tốt: (khach_san_id =, trang_thai =, ngay_den >=)
EXPLAIN SELECT COUNT(*) FROM dat_phong
WHERE khach_san_id = 5 AND trang_thai = 'X' AND ngay_den BETWEEN '2026-06-01' AND '2026-06-30';

-- Index đặt sai thứ tự: ngay_den đứng đầu
ALTER TABLE dat_phong ADD INDEX idx_ngay_ks (ngay_den, khach_san_id);
EXPLAIN SELECT COUNT(*) FROM dat_phong IGNORE INDEX (idx_ks_tt_ngay)
WHERE khach_san_id = 5 AND ngay_den BETWEEN '2026-06-01' AND '2026-06-30';
ALTER TABLE dat_phong DROP INDEX idx_ngay_ks;
```

So cột `rows` của hai kế hoạch: index thứ hai phải duyệt cả tháng của mọi khách
sạn.

## Index phủ

Khi mọi cột truy vấn cần đều có trong index, MariaDB không phải đọc dòng dữ liệu
(`Extra: Using index`). Khoá chính InnoDB luôn được gắn vào cuối mỗi index phụ,
nên `id` "miễn phí".

```sql
EXPLAIN SELECT id, ngay_den FROM dat_phong
WHERE khach_san_id = 5 AND trang_thai = 'H';
```

## ORDER BY dùng index

Nếu điều kiện bằng khớp tiền tố và `ORDER BY` khớp cột kế tiếp, không cần sắp
xếp riêng:

```sql
EXPLAIN SELECT id, ngay_den FROM dat_phong
WHERE khach_san_id = 5 AND trang_thai = 'M'
ORDER BY ngay_den DESC
LIMIT 10;
```

Không có `Using filesort` trong `Extra`.

## Khi nào gộp, khi nào tách

* Hai truy vấn `WHERE a = ?` và `WHERE a = ? AND b = ?` → một index `(a, b)` đủ
  cho cả hai; index `(a)` riêng là thừa.
* `WHERE a = ?` và `WHERE b = ?` (độc lập) → hai index riêng.
* Cột có ít giá trị khác nhau (như `trang_thai`) vẫn đáng đặt trong index ghép
  khi nó luôn đi kèm điều kiện bằng.
