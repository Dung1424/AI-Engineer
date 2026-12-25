# Bài 02.03 — Nhân ma trận và nn.Linear

## 1. Bên trong `nn.Linear(in_features, out_features)` diễn ra phép nhân gì?

Khi bạn đưa một batch $X$ shape `[N, in_features]` vào `nn.Linear(in_features, out_features)`:

$$Y = X W^T + b$$

- $X$ có shape `[N, in_features]`
- $W$ bên trong PyTorch lưu với shape `[out_features, in_features]`, nên $W^T$ có shape `[in_features, out_features]`
- Đầu ra $Y$ có shape **`[N, out_features]`** (giữ nguyên số mẫu `N` trong batch, đổi số chiều đặc trưng từ `in_features` thành `out_features`).

Ví dụ: `nn.Linear(3, 2)` với batch `5` sẽ **nhận shape `[5, 3]`** và **trả về shape `[5, 2]`**.

## 2. Phân biệt rõ hai phép nhân hay bị viết nhầm

| Phép toán | Ký hiệu Python / PyTorch | Yêu cầu kích thước | Ý nghĩa |
| --- | --- | --- | --- |
| **Nhân từng phần tử** (*Element-wise / Hadamard*) | `A * B` | Hai ma trận cùng shape (hoặc broadcast được) | Nhân từng ô đứng cùng vị trí `(i, j)` |
| **Nhân ma trận** (*Matrix multiplication*) | `A @ B` / `torch.matmul(A, B)` | Số cột của `A` = số hàng của `B` (`[m, k] @ [k, n] → [m, n]`) | Tích vô hướng từng hàng của `A` với từng cột của `B` |

Hai phép toán này nói chung cho **kết quả hoàn toàn khác nhau** (ngay cả với hai ma trận vuông 2×2 cùng kích thước!).

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã dưới đây để thấy: (1) `Linear(3, 2)` biến batch `[5, 3]` thành `[5, 2]`, và (2) `A * B` khác hẳn `A @ B`:

```python
import numpy as np

# 1. Mô phỏng chính xác nn.Linear(3, 2) trên batch 5
rng = np.random.default_rng(42)
X = rng.normal(size=(5, 3))
W = rng.normal(size=(2, 3))  # PyTorch lưu weight shape (out_features, in_features)
b = np.zeros(2)

Y = X @ W.T + b
print(f"Linear(3, 2): input {X.shape} -> output {Y.shape}")

# 2. So sánh nhân từng phần tử (*) vs nhân ma trận (@)
A = np.array([[1, 2], [3, 4]])
B = np.array([[2, 0], [1, 3]])
print("\nA * B (từng phần tử):\n", A * B)
print("A @ B (nhân ma trận):\n", A @ B)
```

## 4. Liên hệ thực tế với các Repo AI

- Trong mọi mô hình Transformer / LLM hiện đại (như Qwen, Llama ở Repo 10–11), phần lớn tính toán trên GPU (trên 90% FLOPs) thực chất là **nhân ma trận cực lớn (`nn.Linear`)** trong khối Self-Attention (`Q, K, V, O`) và khối Feed-Forward Network (MLP). Hiểu chắc quy tắc chiều `[N, ..., d_in] → [N, ..., d_out]` giúp bạn đọc thẳng kiến trúc của cả CNN lẫn Transformer!

## 5. Lỗi hay gặp ngoài thực tế

- **Truyền tensor 1 chiều hoặc chưa flatten vào `nn.Linear`:** Với ảnh `[5, 1, 8, 8]`, phải gọi `x.flatten(start_dim=1)` để thành `[5, 64]` trước khi đưa vào `nn.Linear(64, 10)` (vì `nn.Linear` luôn biến đổi trục cuối cùng).

## 6. Tự kiểm tra

**02.03A.** Linear(3,2) với batch 5 nhận/trả shape nào?

**02.03B.** Nhân từng phần tử và nhân ma trận có luôn cho cùng kết quả không?

---

**Đáp án ngắn:**

- **02.03A:** Nhận shape **`[5, 3]`** và trả về shape **`[5, 2]`**.
- **02.03B:** **Không.** Nhân từng phần tử (`*`) nhân các cặp ô ở cùng vị trí, còn nhân ma trận (`@`) tính tổng tích từng hàng với từng cột nên cho kết quả khác hẳn (chỉ trùng trong vài trường hợp đặc biệt như ma trận đường chéo).

[Mục lục phần](../README.md) · [Bài trước](../../02-tensors-and-pytorch/lessons/02-indexing-reshape-broadcast.md) · [Bài tiếp](../../02-tensors-and-pytorch/lessons/04-module-and-batches.md)
