# Bài 02.06 — Hệ phương trình: nhiều ràng buộc cho nhiều ẩn

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một phương trình chỉ tìm được 1 ẩn. Khi mô hình có **nhiều tham số cần tìm cùng lúc** (ví dụ cả độ dốc `w` lẫn mức nền `b`), mỗi điểm dữ liệu cho ta **một ràng buộc**:

- Điểm 1 `(x=1, y=3)` → `1·w + 1·b = 3`
- Điểm 2 `(x=2, y=5)` → `2·w + 1·b = 5`

Viết gọn lại bằng ma trận:

$$
\underbrace{\begin{bmatrix} 1 & 1 \\ 2 & 1 \end{bmatrix}}_{A}
\underbrace{\begin{bmatrix} w \\ b \end{bmatrix}}_{\theta}
=
\underbrace{\begin{bmatrix} 3 \\ 5 \end{bmatrix}}_{y}
$$

- **Trong AI:** Ngoài đời thực, dữ liệu có hàng nghìn điểm và luôn có **nhiễu**, nên không tồn tại một đường thẳng đi qua chính xác mọi điểm — lúc đó ta chuyển từ *"giải đúng `Aθ = y`"* sang *"tìm `θ` sao cho sai số nhỏ nhất"* (Hồi quy tuyến tính & Gradient Descent ở Phần 06!).

## 2. Ba tình huống của một hệ 2 phương trình

| Hệ phương trình | Quan sát nhanh | Số nghiệm | Ý nghĩa hình học |
| --- | --- | --- | --- |
| `w + b = 3` và `2w + b = 5` | 2 ràng buộc độc lập (hạng `rank = 2`) | **1 nghiệm duy nhất** (`w=2, b=1`) | 2 đường thẳng cắt nhau tại 1 điểm |
| `w + b = 3` và `2w + 2b = 6` | Phương trình 2 chỉ là `2 ×` phương trình 1 (thừa thông tin) | **Vô số nghiệm** | 2 đường thẳng trùng khít lên nhau |
| `w + b = 3` và `2w + 2b = 7` | Vế trái gấp đôi nhưng vế phải không gấp đôi (mâu thuẫn) | **Vô nghiệm** | 2 đường thẳng song song không cắt |

**Cách giải tay nhanh hệ 1:** Lấy phương trình 2 trừ phương trình 1 → `(2w - w) + (b - b) = 5 - 3` → `w = 2`; thế ngược lại `2 + b = 3` → `b = 1`.

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

A = np.array([[1.0, 1.0], [2.0, 1.0]])
y = np.array([3.0, 5.0])
theta = np.linalg.solve(A, y)
print(f"Nghiệm [w, b] = {theta} | Kiểm lại A @ theta = {A @ theta}")

# Kiểm tra hạng (rank) của ma trận thừa thông tin
A_dup = np.array([[1.0, 1.0], [2.0, 2.0]])
print("Rank(A) =", np.linalg.matrix_rank(A), "| Rank(A_dup) =", np.linalg.matrix_rank(A_dup))
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Đa cộng tuyến (Multicollinearity):** Trong dữ liệu bảng thực tế (ví dụ đưa cả cột `tuổi` lẫn `năm_sinh`, hoặc cả `chiều_dài_m` lẫn `chiều_dài_cm` vào cùng bảng), hai cột bị trùng thông tin làm ma trận mất hạng — lời giải `linalg.solve` sẽ báo `Singular matrix` hoặc làm trọng số mô hình nhảy loạn.

## Tự làm

**02.06A.** Giải `x+y=5`, `2x+y=8`; kiểm tra kết quả.

**02.06B.** Hệ `x+y=2`, `2x+2y=4` có nghiệm duy nhất không? Thay số `4` bằng `5` thì sao?

> **Mẹo kiểm nhanh:** Câu A lấy phương trình 2 trừ phương trình 1 để triệt tiêu ngay `y`; câu B đối chiếu trực tiếp với 3 dòng trong bảng phía trên.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải tay được hệ 2 ẩn bằng phép khử và nhận ra ngay hệ đủ thông tin, thừa thông tin hay mâu thuẫn.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/05-matrices-and-batches.md) · [Bài tiếp](../../02-linear-algebra/lessons/07-linear-transformations.md)
