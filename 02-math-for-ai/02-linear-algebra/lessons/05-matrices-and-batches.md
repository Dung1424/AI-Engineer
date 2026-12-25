# Bài 02.05 — Ma trận: tính nhiều mẫu cùng một quy tắc

> **Bấm trực tiếp vào từng ô của ma trận kết quả `C` ở khung Mô phỏng phía trên** để thấy rõ quy tắc **Hàng `i` nhân Cột `j`** và kiểm tra `shape` chỉ trong 5 giây!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Thay vì viết vòng lặp `for` chạy từng mẫu một (rất chậm), AI gom nhiều mẫu thành một bảng gọi là **Ma trận (`X`)** để GPU/CPU tính **cả nghìn mẫu trong một phép nhân duy nhất**:

- Quy ước chuẩn trong Machine Learning: **Hàng = Mẫu (batch size `m`), Cột = Đặc trưng (`d`)**.
- **Dùng ở đâu trong AI?**
  - **Mạng Neural / PyTorch `nn.Linear(d, k)`:** chính là phép `X @ W + b` biến một batch `(m, d)` thành `(m, k)`.
  - **Transformer Attention trong LLM:** `scores = Q @ K.T` nhân ma trận hàng nghìn token cùng lúc!
  - **Repo 12 (Đo tốc độ Homography):** nhân tọa độ xe với ma trận phối cảnh `3×3` để chiếu từ pixel ảnh sang mét mặt đường.

## 2. Quy tắc vàng khớp chiều (`Shape Rule`)

```mermaid
flowchart LR
    X["X · shape (m, d)"] -->|"Nhân ma trận @"| C["Kết quả C · shape (m, k)"]
    W["W · shape (d, k)"] -->|"Chiều trong d PHẢI bằng nhau!"| C
```

Mỗi ô kết quả ở **hàng `i`, cột `j`** bằng **Dot Product của hàng `i` (trong `X`) với cột `j` (trong `W`)**.

Ví dụ với 3 ngày `X = [[1,0], [2,0], [3,1]]` (`shape (3, 2)`), `weights = [2, 1]` (`shape (2,)`), `bias = 1`:

| Ngày (hàng `i`) | Đặc trưng `[bàn, đơn]` | Phép tính `hàng · weights + bias` | Dự báo |
| :---: | --- | --- | ---: |
| 0 | `[1, 0]` | `1×2 + 0×1 + 1` | **3** |
| 1 | `[2, 0]` | `2×2 + 0×1 + 1` | **5** |
| 2 | `[3, 1]` | `3×2 + 1×1 + 1` | **8** |

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

X = np.array([[1, 0], [2, 0], [3, 1]])  # shape (3, 2)
weights = np.array([2, 1])              # shape (2,)
bias = 1

print("X.shape =", X.shape, "| weights.shape =", weights.shape)
print("Nhân từng phần tử (X * weights):\n", X * weights)
print("Dự đoán cả batch (X @ weights + bias):", X @ weights + bias)

# Nhân 2 ma trận: (2, 3) @ (3, 2) -> (2, 2)
A = np.array([[1, 2, 3], [4, 5, 6]])
B = np.array([[1, 0], [0, 1], [1, 1]])
print("A @ B (shape", (A @ B).shape, "):\n", A @ B)
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Lệch shape `(3,)` vs `(3, 1)` (bẫy Broadcasting kinh điển!):** Nếu `pred` có shape `(3, 1)` còn nhãn thật `y` có shape `(3,)`, phép trừ `pred - y` trong NumPy/PyTorch sẽ tự nhân bản thành **bảng `(3, 3)`** làm sai toàn bộ Loss mà không hề báo lỗi! Luôn in `.shape` trước khi cộng/trừ.
- **Nhầm `X.T` (chuyển vị):** `X.T` chỉ đổi hàng thành cột (`(3, 2)` → `(2, 3)`), không tạo thêm dữ liệu mới.

## Tự làm

**02.05A.** `X` có 10 mẫu, 4 đặc trưng. `W` cần shape nào cho 3 đầu ra? Kết quả shape nào?

**02.05B.** Với `X=[[2,1],[0,3]]`, `weights=[2,1]`, `bias=1`, tính từng đóng góp và dự đoán.

> **Mẹo kiểm nhanh:** Câu A áp dụng mẫu `(m, d) @ (d, k) -> (m, k)` với `m=10, d=4, k=3`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc ngay được shape đầu ra của `A @ B`, tự tính đúng 1 ô ma trận và tránh được bẫy broadcasting `(m,)` vs `(m, 1)`.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/04-cosine-similarity.md) · [Bài tiếp](../../02-linear-algebra/lessons/06-systems-of-equations.md)
