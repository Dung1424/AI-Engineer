# Bài 01.05 — Đầu ra và loss phải khớp bài toán

## 1. Bảng tra cứu vàng: 3 bài toán – 3 cặp Đầu ra & Loss chuẩn

Hơn một nửa lỗi khi mới code PyTorch đến từ việc **chọn sai số đầu ra, sai hàm loss, hoặc sai `dtype` của nhãn (`target`)**. Hãy nhớ đúng bảng tra cứu này:

| Bài toán | Shape `output` (batch $N$) | Hàm Loss chuẩn trong PyTorch | Shape & `dtype` của `target` |
| --- | --- | --- | --- |
| **Hồi quy (1 giá trị)** | `[N, 1]` (hoặc `[N]`) | `nn.MSELoss()` / `nn.L1Loss()` | `[N, 1]`, `float32` |
| **Phân loại nhị phân** | `[N, 1]` (**logits thô**) | `nn.BCEWithLogitsLoss()` | `[N, 1]`, `float32` (`0.0` hoặc `1.0`) |
| **Phân loại $K$ lớp** (ví dụ 10 chữ số) | `[N, K]` (**logits thô**) | `nn.CrossEntropyLoss()` | **`[N]`** (class index $0 \dots K-1$), **`torch.long` (`int64`)** |

Trong project chữ số 10 lớp với batch `16`:
- `logits` phải có shape **`[16, 10]`** (`float32`),
- `target` phải có shape **`[16]`** với `dtype = torch.long` (chứa các số nguyên từ `0` tới `9`, **không** cần one-hot!).

## 2. Tự tính tay Softmax và Cross-Entropy cho `logits = [0, 0]`

Giả sử một mô hình 2 lớp mới khởi tạo hoàn toàn "mù mờ", chưa biết gì và xuất ra `logits = [0, 0]`:

1. **Softmax:**
   $$p_0 = \frac{e^0}{e^0 + e^0} = \frac{1}{2} = 0.5, \quad p_1 = \frac{e^0}{e^0 + e^0} = 0.5$$
2. **Cross-Entropy khi nhãn đúng là lớp `1`:**
   $$\text{CE} = -\ln(p_1) = -\ln(0.5) = \ln(2) \approx \mathbf{0.6931}$$

Tổng quát cực hữu ích để debug: với bài toán **$K$ lớp đều nhau** khi mới khởi tạo, Cross-Entropy loss ban đầu phải xấp xỉ **$\ln(K)$** (với $K = 2$ là `0.693`, với $K = 10$ là $\ln(10) \approx 2.303$). Nếu mới chạy bước đầu mà loss nhảy lên `15.0`, chắc chắn có bug ở dữ liệu hoặc khởi tạo!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để tự tính Softmax + Cross-Entropy cho `logits = [0, 0]` và kiểm tra mốc khởi tạo $\ln(10)$ của bài toán 10 chữ số:

```python
import numpy as np


def softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exps = np.exp(shifted)
    return exps / np.sum(exps)


logits_2 = np.array([0.0, 0.0])
probs_2 = softmax(logits_2)
ce_2 = -np.log(probs_2[1])
print(f"2 lớp logits=[0,0] -> probs={probs_2}, CE(nhãn=1)={ce_2:.4f} (ln(2)={np.log(2):.4f})")

logits_10 = np.zeros(10)
probs_10 = softmax(logits_10)
ce_10 = -np.log(probs_10[3])
print(f"10 lớp đều nhau    -> p=0.1000, CE={ce_10:.4f} (ln(10)={np.log(10):.4f})")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 04 (`projects/04-image-classifier`) & Repo 12 (`projects/12-video-analytics`):** Mạng nhận diện cảm xúc khuôn mặt 8 lớp xuất ra vector `logits` độ dài 8, huấn luyện bằng `CrossEntropyLoss` và chỉ áp dụng `softmax` ở tầng phục vụ để hiển thị phần trăm tin cậy cho người dùng.
- **Chặng 5 — LLM:** Dự đoán token tiếp theo trong từ điển 128,000 từ bản chất chính là bài toán phân loại $K = 128{,}000$ lớp dùng đúng hàm **`CrossEntropyLoss`** này!

## 5. Lỗi hay gặp ngoài thực tế

- **Truyền `target` kiểu `float32` vào `CrossEntropyLoss`:** PyTorch sẽ báo lỗi `expected scalar type Long but found Float`.
- **Truyền `target` shape `[16, 1]` thay vì `[16]` vào `CrossEntropyLoss`:** Báo lỗi sai chiều ngay lập tức — chỉ cần dùng `target.squeeze(1)` hoặc giữ 1 chiều ngay từ `Dataset`.

## 6. Tự kiểm tra

**01.05A.** Logits [0,0] có softmax và CE khi nhãn là 1 bằng bao nhiêu?

**01.05B.** Project 10 lớp, batch 16 cần shape logits/target và dtype target thế nào?

---

**Đáp án ngắn:**

- **01.05A:** Softmax là **`[0.5, 0.5]`** và Cross-Entropy khi nhãn là `1` bằng $-\ln(0.5) = \ln(2) \approx \mathbf{0.6931}$.
- **01.05B:** `logits` có shape **`[16, 10]`** (`float32`), còn `target` có shape **`[16]`** với **`dtype = torch.long` (`int64`)** chứa chỉ số lớp từ `0` đến `9`.

[Mục lục phần](../README.md) · [Bài trước](../../01-neurons-and-networks/lessons/04-layers-and-parameter-counts.md) · [Bài tiếp](../../02-tensors-and-pytorch/lessons/01-shape-dtype-device.md)
