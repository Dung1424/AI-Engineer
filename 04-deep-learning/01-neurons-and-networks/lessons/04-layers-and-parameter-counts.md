# Bài 01.04 — Ghép lớp và đếm tham số của một mạng

## 1. Một lớp `Linear(in_features, out_features)` chứa những gì?

Một lớp kết nối đầy đủ (**Fully Connected / Linear layer**) `Linear(d_in, d_out)` thực chất chỉ là `d_out` neuron xếp song song nhau, mỗi neuron nhận đủ `d_in` đầu vào:

- Ma trận trọng số $W$ có kích thước `(d_out, d_in)` → $d_{\text{out}} \times d_{\text{in}}$ tham số.
- Vector độ lệch $b$ (nếu `bias=True`) có kích thước `(d_out,)` → $d_{\text{out}}$ tham số.
- **Công thức đếm tham số 1 lớp Linear (có bias):**
  $$\text{Params} = d_{\text{in}} \times d_{\text{out}} + d_{\text{out}}$$

Còn lớp kích hoạt `ReLU()` chỉ tính $\max(0, z)$ theo quy tắc cố định — nó có **0 tham số học được**.

## 2. Ví dụ đếm tham số mạng 2 lớp `Linear(4, 3) → ReLU → Linear(3, 2)`

| Lớp | Shape đầu vào → đầu ra | Trọng số $W$ | Bias $b$ | Tổng tham số lớp |
| --- | --- | ---: | ---: | ---: |
| `Linear(4, 3)` | `[N, 4] → [N, 3]` | $4 \times 3 = 12$ | $3$ | **15** |
| `ReLU` | `[N, 3] → [N, 3]` | $0$ | $0$ | **0** |
| `Linear(3, 2)` | `[N, 3] → [N, 2]` | $3 \times 2 = 6$ | $2$ | **8** |
| **Toàn mạng** | **`[N, 4] → [N, 2]`** | **18** | **5** | **23 tham số** |

## 3. Phân biệt cực rõ: Tham số mạng vs Kích thước Batch (`N`)

> **Kéo thử trực tiếp ở Phòng thí nghiệm Deep Learning bên trên:** mở tab **Shape & Tham số**, thử kéo thanh trượt **Batch size `N`** từ `8` lên `16` rồi `64` — bạn sẽ thấy cột **Tổng tham số học** đứng yên bất động, chỉ có cột **Activation (floats/batch)** tăng theo `N`!

Khi tăng `batch_size` từ `8` lên `16`:

- **Số tham số của mạng KHÔNG đổi** (vẫn là 23 tham số — cả 16 mẫu đều đi qua chung một bộ trọng số $W, b$).
- **Bộ nhớ lưu kết quả trung gian (activations)** tăng gấp đôi vì phải giữ giá trị lớp ẩn của 16 mẫu song song để tính backpropagation.

## 4. Thực hành chạy thử bằng Python

Đoạn mã dưới đây tự xây hàm đếm tham số cho chuỗi lớp Linear và kiểm chứng rằng batch 8 và batch 16 dùng cùng đúng 23 tham số:

```python
import numpy as np

rng = np.random.default_rng(42)
W1, b1 = rng.normal(size=(4, 3)), np.zeros(3)
W2, b2 = rng.normal(size=(3, 2)), np.zeros(2)

n_params = W1.size + b1.size + W2.size + b2.size
print(f"Linear(4,3): {W1.size} + {b1.size} = {W1.size + b1.size}")
print(f"Linear(3,2): {W2.size} + {b2.size} = {W2.size + b2.size}")
print(f"Tổng tham số toàn mạng: {n_params}")

for batch_size in [8, 16]:
    X = rng.normal(size=(batch_size, 4))
    h = np.maximum(0.0, X @ W1 + b1)
    logits = h @ W2 + b2
    print(f"Batch={batch_size:2d} -> input {X.shape} -> logits {logits.shape} | số tham số vẫn là {n_params}")
```

## 5. Liên hệ thực tế với các Repo AI

- Khi đọc tên mô hình ngoài đời như **Llama-3.1-8B** (8 tỷ tham số) hay **YOLO11s** (~9.4 triệu tham số), con số đó chính là tổng số lượng trọng số `W` và `b` cố định trong tệp checkpoint. Còn bộ nhớ RAM/VRAM tăng vọt khi bạn xử lý video độ phân giải cao hoặc ngữ cảnh dài chủ yếu là do **activation & KV-cache** tăng theo kích thước đầu vào và batch size.

## 6. Lỗi hay gặp ngoài thực tế

- **Khớp sai chiều giữa hai lớp liên tiếp:** Ví dụ `Linear(4, 3)` nối với `Linear(5, 2)` sẽ báo lỗi ngay lập tức vì `out_features` của lớp trước (`3`) bắt buộc phải bằng `in_features` của lớp sau (`5`).

## 7. Tự kiểm tra

**01.04A.** Đếm tham số mạng Linear(4,3)→ReLU→Linear(3,2), đều có bias.

**01.04B.** Batch 16 thay batch 8 có làm số tham số mạng tăng gấp đôi không?

---

**Đáp án ngắn:**

- **01.04A:** $(4 \times 3 + 3) + 0 + (3 \times 2 + 2) = 15 + 8 = \mathbf{23}$ tham số.
- **01.04B:** **Không.** Số tham số của mạng chỉ phụ thuộc vào kiến trúc các lớp, không phụ thuộc vào `batch_size`; tăng batch từ 8 lên 16 chỉ làm tăng bộ nhớ lưu activation của batch đó.

[Mục lục phần](../README.md) · [Bài trước](../../01-neurons-and-networks/lessons/03-activation-functions.md) · [Bài tiếp](../../01-neurons-and-networks/lessons/05-outputs-and-loss.md)
