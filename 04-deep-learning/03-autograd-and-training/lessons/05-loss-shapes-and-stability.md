# Bài 03.05 — Loss, nhãn và ổn định số: những lỗi rất dễ gặp

## 1. Quy tắc chỉ số lớp: luôn đánh số từ `0` đến `K - 1`

Khi `logits` có shape `[1, 10]` (nghĩa là $K = 10$ lớp), các chỉ số lớp hợp lệ trong `target` chỉ nằm trong tập:

$$\{0, 1, 2, 3, 4, 5, 6, 7, 8, 9\}$$

Nếu `target` chứa giá trị **`10`** (hoặc số âm như `-1`), nó **KHÔNG hợp lệ** — vượt ngoài phạm vi `[0, 9]`! PyTorch sẽ ném lỗi `IndexError: Target 10 is out of bounds` ngay lập tức (trên GPU lỗi này đôi khi báo `CUDA device-side assert triggered`, cực khó tìm nếu bạn không kiểm tra `target.min()` và `target.max()` trước!).

## 2. Ổn định số học: Tại sao `Softmax([1000, 1001]) == Softmax([0, 1])`?

Về mặt **toán học**, nếu trừ cùng một hằng số $c$ vào mọi phần tử của vector logits $z$:

$$\frac{e^{z_i - c}}{\sum_j e^{z_j - c}} = \frac{e^{-c} e^{z_i}}{e^{-c} \sum_j e^{z_j}} = \frac{e^{z_i}}{\sum_j e^{z_j}}$$

Nên về mặt toán học thuần túy, **`softmax([1000, 1001])` KHÔNG hề khác `softmax([0, 1])`** (chỉ cần chọn $c = 1000$).

Nhưng trên **máy tính dấu phẩy động (`float32`/`float64`)**:
- Tính trực tiếp $e^{1000}$ sẽ **tràn số (overflow) thành `inf`**, dẫn đến `inf / inf = NaN`!
- Thủ thuật chuẩn công nghiệp (**Max-Shift / Log-Sum-Exp trick**): luôn trừ `max(z)` trước khi lấy hàm mũ (`z - np.max(z)`). Lúc đó số mũ lớn nhất luôn là $e^0 = 1$, **tuyệt đối không bao giờ overflow**.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để chứng kiến tận mắt: công thức ngây thơ sinh ra `NaN` với `[1000, 1001]`, còn công thức trừ `max(z)` khớp từng chữ số với `softmax([0, 1])`:

```python
import numpy as np


def naive_softmax(z: np.ndarray) -> np.ndarray:
    exps = np.exp(z)
    return exps / np.sum(exps)


def stable_softmax(z: np.ndarray) -> np.ndarray:
    shifted = z - np.max(z)
    exps = np.exp(shifted)
    return exps / np.sum(exps)


with np.errstate(over="ignore", invalid="ignore"):
    print("Naive  softmax([1000, 1001]):", naive_softmax(np.array([1000.0, 1001.0])))

print("Stable softmax([1000, 1001]):", np.round(stable_softmax(np.array([1000.0, 1001.0])), 6))
print("Stable softmax([0, 1]):      ", np.round(stable_softmax(np.array([0.0, 1.0])), 6))

# Kiểm tra nhãn hợp lệ cho 10 lớp
target = np.array([10])
is_valid = bool((target >= 0).all() and (target < 10).all())
print("Target [10] có hợp lệ cho 10 lớp (0..9) không?", is_valid)
```

## 4. Liên hệ thực tế với các Repo AI

- Khi làm việc với **LLM (Chặng 5)**, phép tính Softmax trên 128,000 token và phép nhân chú ý (Attention `QK^T / sqrt(d_k)`) đều dùng biến thể ổn định số học này (như Online Softmax trong FlashAttention) để tránh `NaN` khi chạy nửa độ chính xác `float16 / bfloat16`.

## 5. Lỗi hay gặp ngoài thực tế

- **Gặp `loss = NaN` sau vài bước train:** Kiểm tra 4 nguyên nhân hàng đầu: (1) Learning rate quá cao làm trọng số phình to, (2) dữ liệu đầu vào chứa `NaN`/`inf` chưa làm sạch, (3) tự viết `log(p)` mà không có epsilon thay vì dùng `CrossEntropyLoss`, (4) chia cho `std = 0` khi chuẩn hóa ảnh toàn màu đen.

## 6. Tự kiểm tra

**03.05A.** Logits [1,10] có target [1] chứa giá trị 10 có hợp lệ không?

**03.05B.** Softmax([1000,1001]) có khác softmax([0,1]) về mặt toán không?

---

**Đáp án ngắn:**

- **03.05A:** **Không hợp lệ.** Với 10 lớp, chỉ số lớp hợp lệ chỉ nằm trong `0..9`; giá trị `10` bị vượt biên (*out of bounds*).
- **03.05B:** **Không khác về mặt toán học** (vì cùng trừ hằng số `1000` sẽ triệt tiêu cả tử và mẫu $e^{-1000}$). Tuy nhiên khi cài đặt trên máy tính phải trừ `max(z)` trước khi tính `exp` để tránh tràn số thành `NaN`.

[Mục lục phần](../README.md) · [Bài trước](../../03-autograd-and-training/lessons/04-full-training-loop.md) · [Bài tiếp](../../04-validation-and-debugging/lessons/01-train-eval-and-inference.md)
