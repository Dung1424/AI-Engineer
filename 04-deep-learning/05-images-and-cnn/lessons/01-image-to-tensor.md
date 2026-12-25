# Bài 05.01 — Ảnh trở thành tensor như thế nào

## 1. Dưới mắt máy tính, một bức ảnh là một mảng số

Mắt người nhìn thấy số `8` hay khuôn mặt cười; còn mạng nơ-ron chỉ nhìn thấy một bảng số cường độ sáng (**pixel**):

- Ảnh xám (`Grayscale`): mảng 2 chiều `[H, W]` (khi thêm trục kênh vào PyTorch thành `[1, H, W]`).
- Ảnh màu (`RGB`): 3 mặt phẳng Đỏ – Lục – Lam xếp chồng thành `[3, H, W]`.

![Mỗi nhãn một ảnh trong tập train, hiển thị pixel gốc](../../figures/digit-samples.png)

## 2. Hai bước chuyển đổi bắt buộc trước khi đưa ảnh vào mạng

1. **`ToTensor()` (đưa về `[0, 1]`):** Ảnh 8-bit thường lưu số nguyên `0..255` (`uint8`). Chia cho `255.0` để đưa về `float32` trong `[0.0, 1.0]` và đổi thứ tự trục từ `HWC` sang `CHW`.
2. **`Normalize(mean, std)` (đưa về quanh `0`):**
   $$x_{\text{norm}} = \frac{x - \text{mean}}{\text{std}}$$
   Ví dụ: với `mean = 0.5, std = 0.5`, một pixel sau `ToTensor` bằng `0.25` sẽ biến thành:
   $$x_{\text{norm}} = \frac{0.25 - 0.5}{0.5} = \frac{-0.25}{0.5} = \mathbf{-0.5}$$

## 3. Hiểu đúng về `Resize`: phóng to KHÔNG tạo thêm chi tiết thật!

Nhiều người mới nghĩ phóng ảnh chữ số `8×8` lên `32×32` hoặc `224×224` sẽ làm ảnh "nét hơn để mạng học tốt hơn".

**Sự thật:** Phóng to (`Resize` / nội suy bilinear, bicubic) chỉ **đoán giá trị trung gian từ các pixel 8×8 có sẵn** — nó **KHÔNG hề tạo thêm thông tin hay chi tiết quan sát thật nào!** Lý do duy nhất đôi khi ta phải resize là để **khớp kích thước đầu vào bắt buộc của kiến trúc mạng** (ví dụ khi đưa vào pretrained ResNet đòi kích thước tối thiểu), chứ không phải để biến ảnh mờ thành ảnh HD.

## 4. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng công thức `Normalize` và quan sát bảng số 4×4 trước và sau chuẩn hóa:

```python
import numpy as np

# 1. Kiểm chứng Normalize(mean=0.5, std=0.5) với pixel = 0.25
pixel = 0.25
norm_pixel = (pixel - 0.5) / 0.5
print(f"Pixel 0.25 sau Normalize(0.5, 0.5) = {norm_pixel:.2f}")

# 2. Một ảnh xám 4x4 giả lập (0..255) -> ToTensor -> Normalize
img_uint8 = np.array([
    [0, 64, 128, 255],
    [0, 192, 255, 64],
    [0, 128, 192, 0],
    [0, 0, 64, 0],
], dtype=np.uint8)

img_float = img_uint8.astype(np.float32) / 255.0
img_norm = (img_float - 0.5) / 0.5
print("\nSau ToTensor [0..1]:\n", np.round(img_float, 2))
print("Sau Normalize [-1..1]:\n", np.round(img_norm, 2))
```

## 5. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** Khuôn mặt ở xa camera chỉ có độ phân giải thật khoảng `28×28` pixel. Dù ta resize lên `224×224` để vừa đầu vào HSEmotion, thông tin thật vẫn mờ — đó là lý do Repo 12 cần lọc ngưỡng kích thước mặt tối thiểu và giữ góc cắt sát (`pad_ratio = 0.04`) thay vì trông chờ phép resize!

## 6. Tự kiểm tra

**05.01A.** Với normalize mean=0.5,std=0.5, pixel ToTensor=0.25 thành bao nhiêu?

**05.01B.** Resize 8×8 lên 32×32 có tạo thêm chi tiết quan sát thật không?

---

**Đáp án ngắn:**

- **05.01A:** $\frac{0.25 - 0.5}{0.5} = \mathbf{-0.5}$.
- **05.01B:** **Không.** Phép resize chỉ nội suy từ 64 pixel sẵn có nên không sinh thêm bất kỳ thông tin hay chi tiết quan sát thật nào.

[Mục lục phần](../README.md) · [Bài trước](../../04-validation-and-debugging/lessons/05-device-memory-and-reproducibility.md) · [Bài tiếp](../../05-images-and-cnn/lessons/02-convolution-by-hand.md)
