# Bài 02.01 — Vector: tọa độ và tổ hợp tuyến tính

> **Thử kéo hai mũi tên `a` và `b` ở khung Mô phỏng tương tác phía trên** để nhìn trực giác vector vừa là tọa độ dữ liệu vừa là mũi tên có hướng!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một **vector** đơn giản là một **danh sách số có thứ tự cố định** mô tả một đối tượng:

- Một ngôi nhà: `[diện_tích, số_phòng, khoảng_cách_trung_tâm] = [80, 3, 4.5]` (vector 3 chiều).
- Một đoạn văn trong **Repo 02 (RAG)** hay **Repo 05 (Semantic Search)**: mô hình Embedding biến cả đoạn văn thành một **vector 768 chiều** (768 con số).
- Một ngày bán hàng: `[số_bàn, số_đơn_giao] = [3, 1]` (vector 2 chiều = **1 mẫu có 2 đặc trưng**, không phải 2 mẫu!).

## 2. Hai phép toán cơ bản: Cộng & Nhân vô hướng

| Phép toán | Ví dụ số | Ý nghĩa hình học (mũi tên từ `(0,0)`) |
| --- | --- | --- |
| **Cộng vector** | `[3, 1] + [1, 2] = [4, 3]` | Đi hết mũi tên đầu rồi nối tiếp mũi tên sau |
| **Nhân số dương `2`** | `2 × [3, 1] = [6, 2]` | Kéo dài gấp đôi, **giữ nguyên hướng** |
| **Nhân số âm `-1`** | `-1 × [3, 1] = [-3, -1]` | Giữ nguyên độ dài, **đảo ngược 180°** |

## 3. Tổ hợp tuyến tính & Hướng độc lập

Lấy hai vector cơ sở `u = [1, 0]` (đi ngang) và `v = [0, 1]` (đi dọc):
- Kết hợp `3u + 2v = [3, 2]` — phép **nhân số rồi cộng** này gọi là **tổ hợp tuyến tính**.
- Thay đổi 2 hệ số `(a, b)`, bạn đi tới được **mọi điểm** trên mặt phẳng 2D vì `u` và `v` độc lập nhau.
- Ngược lại, nếu chọn `u = [1, 2]` và `v = [2, 4]`: vì `v = 2u` nằm đè lên cùng 1 đường thẳng, mọi tổ hợp `au + bv` chỉ chạy qua lại trên đúng đường thẳng đó (phụ thuộc tuyến tính — thừa thông tin!).

## 4. Chạy thử ngay bằng Python

```python
import numpy as np

a = np.array([3, 1])
b = np.array([1, 2])
print("Cộng vector NumPy:", a + b)
print("Nhân vô hướng 2*a:", 2 * a)
print("Tổ hợp 2*a - b   :", 2 * a - b)

# Cẩn thận: list Python dùng dấu + sẽ NỐI list chứ không cộng vector!
print("List Python [3,1] + [1,2] =", [3, 1] + [1, 2])
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Dùng list Python `+` thay vì NumPy:** `[3, 1] + [1, 2]` ra `[3, 1, 1, 2]` (4 phần tử) chứ không phải `[4, 3]`.
- **Đổi nhầm thứ tự cột đặc trưng:** `[3, 1]` (*3 bàn, 1 đơn*) khác hoàn toàn `[1, 3]` (*1 bàn, 3 đơn*) dù cùng là mảng 2 số.

## Tự làm

**02.01A.** Tính `2[1,2]−[3,1]` và diễn giải từng tọa độ.

**02.01B.** Hai vector `[1,1]` và `[2,2]` có cung cấp hai hướng độc lập trên mặt phẳng không?

> **Mẹo kiểm nhanh:** Câu A nhân `2` vào `[1,2]` trước thành `[2,4]` rồi trừ từng vị trí với `[3,1]`; câu B kiểm tra xem `[2,2]` có phải bội số của `[1,1]` không.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt số mẫu với số chiều đặc trưng, cộng/nhân đúng bằng NumPy và nhận ra ngay cặp vector cùng phương.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/06-sums-and-indices.md) · [Bài tiếp](../../02-linear-algebra/lessons/02-dot-product.md)
