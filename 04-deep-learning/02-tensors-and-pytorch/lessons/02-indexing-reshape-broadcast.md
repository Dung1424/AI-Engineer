# Bài 02.02 — Indexing, reshape và broadcasting

## 1. Hai cái bẫy làm hỏng dữ liệu mà KHÔNG báo lỗi

Trong Deep Learning, lỗi báo đỏ (crash) thực ra lại dễ sửa. Nguy hiểm nhất là **lỗi im lặng (silent bug)** — code chạy mượt nhưng bên trong hình ảnh bị xé nát hoặc phép trừ bị sai kích thước do hiểu nhầm **broadcasting** và **`reshape` vs `permute`**.

### Bẫy 1: Broadcasting (tự mở rộng trục từ phải sang trái)

Khi cộng/trừ hai tensor khác shape, NumPy và PyTorch căn thẳng hai shape **từ trục bên phải sang bên trái**: hai chiều tương ứng khớp nhau nếu **bằng nhau** hoặc **một trong hai bằng `1`**.

Ví dụ kinh điển: tensor `A` shape `[2, 1]` trừ tensor `B` shape `[2]`:
- Căn từ phải sang trái: `[2, 1]` và `[1, 2]`.
- Kết quả broadcasting có shape **`[2, 2]`** (một ma trận 2×2 hiệu từng cặp!), **KHÔNG phải** vector 2 phần tử! Nếu bạn định trừ hai vector cùng chiều mà một bên lỡ có shape `[2, 1]` và bên kia `[2]`, loss của bạn sẽ sai âm thầm.

### Bẫy 2: Đổi ảnh `HWC` sang `CHW` — PHẢI dùng `permute`, KHÔNG dùng `reshape`!

```mermaid
flowchart LR
    A["Ảnh HWC<br/>[H, W, 3]"] -->|"permute(2, 0, 1)"| B["ĐÚNG: giữ nguyên từng kênh R, G, B<br/>[3, H, W]"]
    A -->|"reshape(3, H, W)"| C["SAI: cắt ngang bộ nhớ, trộn lẫn pixel R-G-B thành ảnh nhiễu sọc!"]
```

- **`reshape` / `view`** chỉ đọc lại các con số theo đúng thứ tự liên tiếp trong bộ nhớ và bọc khung mới — dùng nó để biến `[H, W, 3]` thành `[3, H, W]` sẽ trộn nát 3 kênh màu R, G, B vào nhau.
- **`permute(2, 0, 1)`** (hoặc `np.transpose(img, (2, 0, 1))`) thực sự **đổi thứ tự các trục**, tách sạch kênh R ra mặt phẳng 0, kênh G ra mặt phẳng 1, kênh B ra mặt phẳng 2.

## 2. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để thấy tận mắt cả hai bẫy: `[2, 1] - [2]` phình thành `[2, 2]` và `reshape` làm trộn kênh màu của ảnh 2×2 RGB:

```python
import numpy as np

# 1. Broadcasting [2, 1] - [2] -> [2, 2]
a = np.array([[10], [20]])  # shape (2, 1)
b = np.array([1, 2])        # shape (2,)
diff = a - b
print("Shape của [2,1] - [2]:", diff.shape)
print(diff)

# 2. Ảnh 2x2 RGB (HWC): kênh R toàn 1, kênh G toàn 2, kênh B toàn 3
img_hwc = np.zeros((2, 2, 3), dtype=int)
img_hwc[:, :, 0] = 1  # Red
img_hwc[:, :, 1] = 2  # Green
img_hwc[:, :, 2] = 3  # Blue

img_chw_correct = np.transpose(img_hwc, (2, 0, 1))  # tương đương torch .permute(2, 0, 1)
img_chw_wrong = img_hwc.reshape(3, 2, 2)

print("\nKênh R với permute (ĐÚNG — toàn số 1):\n", img_chw_correct[0])
print("Kênh R với reshape (SAI — trộn lẫn 1,2,3):\n", img_chw_wrong[0])
```

## 3. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** Khi tiền xử lý khuôn mặt 224×224 cho mô hình HSEmotion ONNX, ta dùng `img.transpose(2, 0, 1)` để đổi `HWC → CHW`, rồi trừ `mean` shape `[3, 1, 1]` và chia `std` shape `[3, 1, 1]` — nhờ đặt rõ 2 trục `1, 1` phía sau, phép broadcasting khớp chính xác từng kênh màu!

## 4. Lỗi hay gặp ngoài thực tế

- **Trừ `y_pred` (`[N, 1]`) với `y_true` (`[N]`):** Tạo ma trận sai số `[N, N]` khổng lồ thay vì vector `[N]`, vừa sai hoàn toàn loss vừa tốn RAM gấp $N$ lần. Luôn `assert y_pred.shape == y_true.shape` trước khi tính MSE/BCE!

## 5. Tự kiểm tra

**02.02A.** [2,1] trừ [2] có shape gì theo broadcasting?

**02.02B.** Ảnh HWC sang CHW cần permute hay chỉ reshape?

---

**Đáp án ngắn:**

- **02.02A:** Shape **`[2, 2]`** (vì `[2, 1]` và `[1, 2]` tự mở rộng thành `[2, 2]`).
- **02.02B:** Bắt buộc phải dùng **`permute(2, 0, 1)`** (hoặc `transpose`), **không** dùng `reshape`, vì `reshape` sẽ làm trộn lẫn dữ liệu giữa các kênh màu.

[Mục lục phần](../README.md) · [Bài trước](../../02-tensors-and-pytorch/lessons/01-shape-dtype-device.md) · [Bài tiếp](../../02-tensors-and-pytorch/lessons/03-matmul-and-linear.md)
