# utf8mb4 và collation tiếng Việt

## Luôn là utf8mb4

`utf8mb3` (tên cũ `utf8`) chỉ lưu ký tự tối đa 3 byte: thiếu emoji và một số ký
tự hiếm. Tiếng Việt nằm trong 3 byte nhưng dữ liệu người dùng thì không chỉ có
tiếng Việt. Đặt `utf8mb4` ở mức database để bảng mới kế thừa.

```sql
SELECT @@character_set_server, @@collation_server;
SELECT SCHEMA_NAME, DEFAULT_CHARACTER_SET_NAME, DEFAULT_COLLATION_NAME
FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = DATABASE();
```

## Collation quyết định ba việc

1. **Thứ tự** `ORDER BY`.
2. **So sánh bằng** `=`, `GROUP BY`, `DISTINCT`.
3. **UNIQUE**: hai giá trị "bằng nhau" theo collation không cùng tồn tại được.

Đo trên MariaDB 10.11, 11.4 và 11.8 cho kết quả giống nhau:

| Collation | Thứ tự tiếng Việt | `a = á` | `a = ă` | `d = đ` |
|---|---|---|---|---|
| `utf8mb4_uca1400_vietnamese_as_ci` | đúng | không | không | không |
| `utf8mb4_uca1400_vietnamese_ai_ci` | đúng (bỏ qua dấu thanh) | có | không | không |
| `utf8mb4_uca1400_ai_ci` | không đúng | có | có | có |
| `utf8mb4_unicode_ci` | không đúng | có | có | không |
| `utf8mb4_general_ci` | không đúng | có | có | không |
| `utf8mb4_bin` | theo mã Unicode | không | không | không |

Điểm dễ hiểu nhầm: collation `_ai_` **tiếng Việt** chỉ bỏ qua **dấu thanh** (và
hoa/thường với `_ci`). `ă â ê ô ơ ư đ` vẫn là chữ cái riêng, nên `pho` ≠ `phở`,
`dao` ≠ `Đào`, `ha noi` ≠ `Hà Nội`. Muốn khớp hoàn toàn không dấu, dùng
`utf8mb4_uca1400_ai_ci` hoặc một cột đã bỏ dấu.

```sql
SELECT
  'Hà' = 'Ha'      COLLATE utf8mb4_uca1400_vietnamese_as_ci AS vi_as,
  'Hà' = 'Ha'      COLLATE utf8mb4_uca1400_vietnamese_ai_ci AS vi_ai,
  'phở' = 'pho'    COLLATE utf8mb4_uca1400_vietnamese_ai_ci AS vi_ai_pho,
  'phở' = 'pho'    COLLATE utf8mb4_uca1400_ai_ci            AS ai_pho,
  'Đào' = 'dao'    COLLATE utf8mb4_uca1400_ai_ci            AS ai_dao;
```

## Sắp xếp đúng tiếng Việt

```sql
CREATE TABLE ten (t VARCHAR(20) NOT NULL) DEFAULT CHARSET=utf8mb4;
INSERT INTO ten VALUES ('Đức'), ('Dũng'), ('Ánh'), ('An'), ('Ân'), ('Ăn'), ('Bình');

SELECT GROUP_CONCAT(t ORDER BY t COLLATE utf8mb4_uca1400_vietnamese_as_ci SEPARATOR ' < ') AS vi
FROM ten;
SELECT GROUP_CONCAT(t ORDER BY t COLLATE utf8mb4_unicode_ci SEPARATOR ' < ') AS unicode_ci
FROM ten;
```

Với collation tiếng Việt: `An < Ánh < Ăn < Ân < Bình < Dũng < Đức`.

## Gợi ý theo mục đích cột

| Cột | Collation |
|---|---|
| Họ tên, tên sản phẩm (hiển thị, sắp xếp) | `utf8mb4_uca1400_vietnamese_as_ci` |
| Ô tìm kiếm bỏ qua dấu thanh | `utf8mb4_uca1400_vietnamese_ai_ci` |
| Ô tìm kiếm gõ không dấu hoàn toàn | `utf8mb4_uca1400_ai_ci` hoặc cột đã bỏ dấu |
| Mã, token, e-mail đã chuẩn hoá | `utf8mb4_bin` |

Đừng đặt UNIQUE trên tên người với collation `_ai_`: `Hà` và `Hạ` sẽ bị coi là
trùng.

## Hai bẫy ngoài collation

* **NFC và NFD**: `Việt` gõ sẵn và `Việt` ghép từ dấu rời là hai chuỗi khác nhau
  với các collation tiếng Việt. Chuẩn hoá NFC ở ứng dụng trước khi ghi.
* **Khoảng trắng cuối**: collation PAD SPACE (mọi collation không có `nopad`)
  coi `'Hà'` và `'Hà '` là bằng nhau.

```sql
SELECT 'Hà' = 'Hà ' COLLATE utf8mb4_uca1400_vietnamese_as_ci AS pad_space,
       'Hà' = 'Hà ' COLLATE utf8mb4_uca1400_vietnamese_nopad_as_ci AS nopad;
```
