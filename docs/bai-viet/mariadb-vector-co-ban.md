# MariaDB Vector cơ bản

MariaDB Vector đưa tìm kiếm vector vào ngay máy chủ MariaDB: kiểu dữ liệu
`VECTOR`, hàm khoảng cách và chỉ mục `VECTOR INDEX` (HNSW). Tính năng có từ
11.7 và ổn định (GA) ở **11.8 LTS**; các khối SQL trong bài chỉ chạy trên 11.8.

## Kiểu VECTOR

`VECTOR(n)` lưu `n` số thực 32-bit, tức `4n` byte. Ghi bằng `VEC_FromText`, đọc
bằng `VEC_ToText`.

<!-- requires: 11.8 -->
```sql
CREATE TABLE sp (
  id INT PRIMARY KEY,
  ten VARCHAR(100) NOT NULL,
  v VECTOR(3) NOT NULL
) DEFAULT CHARSET=utf8mb4;

INSERT INTO sp VALUES
  (1, 'Áo khoác', VEC_FromText('[0.9, 0.2, 0.1]')),
  (2, 'Áo mưa', VEC_FromText('[0.2, 1.0, 0.1]')),
  (3, 'Giày chạy', VEC_FromText('[0.1, 0.2, 0.9]'));

SELECT id, ten, VEC_ToText(v) AS v, LENGTH(v) AS so_byte FROM sp;
```

## Hai hàm khoảng cách

* `VEC_DISTANCE_EUCLIDEAN(a, b)`: khoảng cách đường thẳng.
* `VEC_DISTANCE_COSINE(a, b)`: `1 − cos(góc)`; chỉ quan tâm hướng, không quan
  tâm độ dài. Hầu hết embedding văn bản dùng cosine.

<!-- requires: 11.8 -->
```sql
SELECT id, ten,
       VEC_DISTANCE_EUCLIDEAN(v, VEC_FromText('[0.8, 0.3, 0.1]')) AS euclid,
       VEC_DISTANCE_COSINE(v, VEC_FromText('[0.8, 0.3, 0.1]')) AS cosine
FROM sp
ORDER BY cosine
LIMIT 2;
```

## VECTOR INDEX

Không có index, truy vấn trên phải tính khoảng cách tới **mọi** dòng. Với
`VECTOR INDEX`, MariaDB dùng đồ thị HNSW để tìm láng giềng gần **xấp xỉ** nhanh
hơn nhiều.

<!-- requires: 11.8 -->
```sql
CREATE TABLE doc (
  id INT PRIMARY KEY,
  emb VECTOR(8) NOT NULL,
  VECTOR INDEX (emb) M=16 DISTANCE=cosine
);

INSERT INTO doc
SELECT seq,
       VEC_FromText(CONCAT('[', seq MOD 7, ',', seq MOD 11, ',', seq MOD 13, ',', seq MOD 5,
                           ',', seq MOD 3, ',', seq MOD 17, ',', seq MOD 19, ',1]'))
FROM seq_1_to_2000;

SET SESSION mhnsw_ef_search = 40;

EXPLAIN SELECT id FROM doc
ORDER BY VEC_DISTANCE_COSINE(emb, VEC_FromText('[1,2,3,4,0,5,6,1]'))
LIMIT 5;

SELECT id FROM doc
ORDER BY VEC_DISTANCE_COSINE(emb, VEC_FromText('[1,2,3,4,0,5,6,1]'))
LIMIT 5;
```

Ba điều kiện để index được dùng:

1. Dạng truy vấn `ORDER BY VEC_DISTANCE_…(cột, hằng) LIMIT k`.
2. Hàm khoảng cách khớp `DISTANCE` của index.
3. Cột `VECTOR` có `NOT NULL`.

## Hai nút vặn

* `M` (khi tạo index, mặc định theo `mhnsw_default_m`): số cạnh mỗi nút. Lớn hơn
  → recall cao hơn, index lớn hơn, ghi chậm hơn.
* `mhnsw_ef_search` (biến phiên): số ứng viên xem xét khi tìm. Lớn hơn → recall
  cao hơn, truy vấn chậm hơn.

Hãy đo recall trên dữ liệu thật (so với kết quả không dùng index) trước khi chọn
giá trị. Repo [mariadb-vector-bench-vi](https://github.com/thanhan92f1/mariadb-vector-bench-vi)
làm việc này tự động.

```sql
SHOW VARIABLES LIKE 'mhnsw%';
```

Khối trên chạy được cả trên 11.4 nhưng chỉ trả về kết quả trên bản có MariaDB
Vector.
