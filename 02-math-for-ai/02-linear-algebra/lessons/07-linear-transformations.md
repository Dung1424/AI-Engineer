# Bài 02.07 — Phép biến đổi tuyến tính và thứ tự xử lý

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một ma trận không chỉ là cái bảng chứa số — nó là **một cỗ máy biến đổi không gian** (kéo giãn, xoay, nghiêng, chiếu từ 3D xuống 2D hoặc nén từ 768 chiều xuống 128 chiều):

- Lấy ma trận `A = [[2, 0], [0, 1]]` nhân vector `[1, 2]` → ra `[2, 2]`: **kéo ngang gấp đôi, giữ nguyên chiều dọc**.
- **Tại sao Mạng Neural cần hàm phi tuyến (ReLU / GELU)?**
  - Nếu bạn xếp 10 lớp tuyến tính `W₁, W₂, ..., W₁₀` nối tiếp nhau **mà không có ReLU ở giữa**, tích `W₁₀ · ... · W₁` lại gộp thành **đúng 1 ma trận duy nhất** — mạng 10 lớp lúc đó chẳng mạnh hơn mạng 1 lớp!
  - Chính việc chèn hàm phi tuyến (ReLU, GELU, Softmax) giữa các phép nhân ma trận mới giúp Deep Learning học được đường cong, hình ảnh và ngôn ngữ.

```mermaid
flowchart LR
    X["Đầu vào x"] -->|"Lớp 1: W₁x + b₁"| H1["Biến đổi tuyến tính"]
    H1 -->|"ReLU / GELU (phi tuyến!)"| A1["Bẻ cong không gian"]
    A1 -->|"Lớp 2: W₂a₁ + b₂"| Y["Đầu ra cuối"]
```

## 2. Thứ tự nhân ma trận làm thay đổi kết quả (`AB ≠ BA`)

Xét vector cột `x = [1, 2]`, ma trận kéo ngang `A = [[2, 0], [0, 1]]` và ma trận trượt `B = [[1, 1], [0, 1]]`:

| Thứ tự áp dụng | Bước 1 | Bước 2 | Kết quả cuối |
| --- | --- | --- | --- |
| **Làm `A` trước, rồi `B`** (`B(Ax)`) | `Ax = [2, 2]` | `B[2, 2] = [2+2, 2]` | **`[4, 2]`** |
| **Làm `B` trước, rồi `A`** (`A(Bx)`) | `Bx = [3, 2]` | `A[3, 2] = [6, 2]` | **`[6, 2]`** |

Hai thứ tự cho hai kết quả hoàn toàn khác nhau!

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

x = np.array([1.0, 2.0])
A = np.array([[2.0, 0.0], [0.0, 1.0]])
B = np.array([[1.0, 1.0], [0.0, 1.0]])

print("Làm A trước rồi B: B @ (A @ x) =", B @ (A @ x))
print("Làm B trước rồi A: A @ (B @ x) =", A @ (B @ x))
print("Gộp ma trận (B @ A) @ x        =", (B @ A) @ x)
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Phân biệt tuyến tính thuần vs Affine:** Phép tuyến tính đúng định nghĩa toán luôn thỏa $T(0) = 0$. Khi cộng thêm `bias` ($Wx + b$), tên toán học chuẩn là **biến đổi Affine**, nhưng trong PyTorch/ML vẫn gọi quen là `Linear layer`.
- **Nhầm quy ước vector cột vs vector hàng:** Sách toán thường viết `B(Ax)` (vector cột bên phải), còn NumPy/PyTorch chạy theo batch hàng `X @ W₁ @ W₂` (áp `W₁` trước rồi `W₂`). Luôn kiểm tra theo shape thay vì nhớ vẹt thứ tự chữ!

## Tự làm

**02.07A.** Với `A=[[3,0],[0,1]]`, tính `A` nhân vector cột `[2,4]`.

**02.07B.** `T(x)=2x+1` trên số thực có tuyến tính theo định nghĩa `T(0)=0` không? Vì sao ML vẫn hay dùng cách nói lớp tuyến tính có bias?

> **Mẹo kiểm nhanh:** Câu A nhân hàng 1 `[3,0]·[2,4]` và hàng 2 `[0,1]·[2,4]`; câu B thay `x = 0` vào `T(x)` xem có ra `0` không.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nhìn được ma trận như một phép biến đổi hình học, giải thích được vì sao `AB ≠ BA` và vì sao mạng nhiều lớp bắt buộc phải có hàm phi tuyến ở giữa.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/06-systems-of-equations.md) · [Bài tiếp](../../03-statistics/lessons/01-center-and-distribution.md)
