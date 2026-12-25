# Bài 02.01 — Tensor: đọc shape, dtype và device

## 1. Ba thuộc tính bạn PHẢI kiểm tra đầu tiên khi gặp bug PyTorch

Mỗi khi code PyTorch báo lỗi, 80% nguyên nhân nằm ở đúng **3 thuộc tính** của một `torch.Tensor`:

1. **`shape` (hình dạng các trục):** số lượng phần tử theo từng chiều. Với ảnh trong PyTorch, quy ước mặc định là **`NCHW`**:
   - `N` = số ảnh trong batch (*Batch size*),
   - `C` = số kênh màu (*Channels*: `1` cho ảnh xám, `3` cho ảnh RGB),
   - `H` = chiều cao (*Height*),
   - `W` = chiều rộng (*Width*).
   Ví dụ: batch **8 ảnh RGB kích thước 64×64** có shape **`[8, 3, 64, 64]`**.
2. **`dtype` (kiểu dữ liệu số):**
   - `torch.float32` cho đặc trưng đầu vào, trọng số và logits.
   - **`torch.long` (`torch.int64`)** cho nhãn chỉ số lớp (`class index`) của `CrossEntropyLoss`.
3. **`device` (thiết bị lưu trữ):** `cpu`, `cuda:0` (GPU NVIDIA) hoặc `mps` (GPU Apple Silicon). Hai tensor ở hai `device` khác nhau **không thể cộng hay nhân trực tiếp với nhau**!

> **Thử kéo trực tiếp ở Phòng thí nghiệm Deep Learning bên trên:** chọn tab **Shape & Tham số** để thay đổi `N`, `C`, `H=W` và nhìn tensor `[N, C, H, W]` đi qua mạng như thế nào.

| Hạng mục | Quy ước chuẩn trong PyTorch | Ví dụ thực tế |
| --- | --- | --- |
| Batch ảnh xám chữ số 8×8 | `[N, 1, 8, 8]`, `float32` | `[32, 1, 8, 8]` |
| Batch 8 ảnh RGB 64×64 | `[N, 3, 64, 64]`, `float32` | `[8, 3, 64, 64]` |
| Nhãn phân loại nhiều lớp | `[N]`, **`torch.long`** | `tensor([3, 0, 7, ...])` |

## 2. Thực hành chạy thử bằng Python

Đoạn mã dưới đây tạo batch ảnh `NCHW` và nhãn lớp chuẩn, đồng thời in rõ 3 thuộc tính `shape`, `dtype`, `device`:

```python
import numpy as np

# Mô phỏng quy ước NCHW bằng NumPy (tương đương torch.zeros((8, 3, 64, 64), dtype=torch.float32))
images = np.zeros((8, 3, 64, 64), dtype=np.float32)
targets = np.array([0, 3, 7, 1, 9, 2, 4, 8], dtype=np.int64)  # tương đương torch.long

print("Batch ảnh NCHW -> shape:", images.shape, "| dtype:", images.dtype)
print("Target lớp     -> shape:", targets.shape, "| dtype:", targets.dtype)
print("Tổng số phần tử float trong batch ảnh:", images.size)
```

Trong PyTorch cục bộ, câu lệnh kiểm tra tương ứng luôn là:

```python
# Ví dụ cú pháp PyTorch khi chạy cục bộ (cần đã cài torch)
example_check = """
import torch
x = torch.zeros((8, 3, 64, 64), dtype=torch.float32)
y = torch.tensor([0, 3, 7, 1, 9, 2, 4, 8], dtype=torch.long)
print(x.shape, x.dtype, x.device)
print(y.shape, y.dtype, y.device)
"""
print("Mẫu lệnh kiểm tra 3 thuộc tính trong PyTorch:", example_check.strip())
```

## 3. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** OpenCV đọc frame từ webcam ở dạng `HWC` (`[720, 1280, 3]`, `uint8`, thứ tự màu `BGR`), trong khi mô hình ONNX/PyTorch lại đòi `NCHW` (`[1, 3, 224, 224]`, `float32`, thứ tự `RGB`). Nếu lệch dù chỉ một trong ba thứ (`shape`, `dtype`, thứ tự kênh màu), model vẫn chạy ra số nhưng kết quả nhận diện sai hoàn toàn!

## 4. Lỗi hay gặp ngoài thực tế

- **Quên chuyển `batch` sang cùng `device` với `model`:** Báo lỗi `Expected all tensors to be on the same device, but found at least two devices, mps:0 and cpu!`.
- **Tạo tensor từ danh sách số nguyên Python rồi đưa thẳng vào `nn.Linear`:** `torch.tensor([[1, 2]])` mặc định là `int64` chứ không phải `float32` — cần ép `dtype=torch.float32`.

## 5. Tự kiểm tra

**02.01A.** Batch 8 ảnh RGB 64×64 theo NCHW có shape gì?

**02.01B.** Target class-index của CrossEntropyLoss nên là float32 hay long?

---

**Đáp án ngắn:**

- **02.01A:** **`[8, 3, 64, 64]`** (`N=8, C=3, H=64, W=64`).
- **02.01B:** Phải là **`long` (`torch.int64`)**, không phải `float32`.

[Mục lục phần](../README.md) · [Bài trước](../../01-neurons-and-networks/lessons/05-outputs-and-loss.md) · [Bài tiếp](../../02-tensors-and-pytorch/lessons/02-indexing-reshape-broadcast.md)
