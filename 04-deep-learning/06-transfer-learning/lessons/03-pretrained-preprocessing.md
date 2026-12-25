# Bài 06.03 — Preprocessing của pretrained cũng là giao ước

## 1. Tại sao dùng Pretrained phải theo ĐÚNG `transforms` của nó?

Mỗi mô hình pretrained (như `ResNet18_Weights.DEFAULT` trên ImageNet) đã học bộ lọc trên ảnh có **định dạng màu, kích thước và phân bố pixel rất cụ thể**:

- 3 kênh màu **`RGB`** (không phải ảnh xám 1 kênh, không phải `BGR` của OpenCV!),
- Đưa về `[0, 1]` bằng `ToTensor()`,
- Chuẩn hóa theo thống kê ImageNet:
  - `mean = [0.485, 0.456, 0.406]`
  - `std  = [0.229, 0.224, 0.225]`

Nếu bạn đưa thẳng pixel `[0..255]` chưa chia `255` hoặc quên `Normalize` vào ResNet18 pretrained, toàn bộ các lớp đầu sẽ nhận tín hiệu lệch thang đo hàng trăm lần và chất lượng sụt giảm nghiêm trọng!

## 2. Tự kiểm tra hai tình huống thực tế

### a) Ảnh xám 1 kênh muốn đưa vào ResNet 3 kênh (`RGB`)

Ta thường lặp lại kênh xám thành 3 kênh giống nhau (`[1, H, W] → [3, H, W]` bằng `Grayscale(num_output_channels=3)`).

- Việc này giúp **khớp giao ước hình dạng đầu vào 3 kênh** của `conv1(in_channels=3)`.
- **Nhưng nó KHÔNG hề bổ sung thêm thông tin màu sắc thật nào!** Cả 3 kênh R, G, B đều chứa đúng một cường độ xám giống hệt nhau.

### b) Tự tính tay chuẩn hóa ImageNet cho kênh Đỏ (`R`)

Giả sử một pixel ở kênh Đỏ sau `ToTensor()` có giá trị `0.485`, và ta áp dụng chuẩn hóa ImageNet `mean = 0.485, std = 0.229`:

$$x_{\text{norm}} = \frac{0.485 - 0.485}{0.229} = \frac{0}{0.229} = \mathbf{0.0}$$

Nghĩa là bất kỳ pixel nào đúng bằng giá trị trung bình của tập ImageNet sẽ được đưa về đúng tâm **`0.0`**!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng phép chuẩn hóa ImageNet và cách lặp kênh từ ảnh xám sang 3 kênh RGB:

```python
import numpy as np

# 1. Tính tay chuẩn hóa kênh Đỏ với pixel=0.485, mean=0.485, std=0.229
r_pixel = 0.485
r_norm = (r_pixel - 0.485) / 0.229
print(f"Kênh Đỏ: ({r_pixel} - 0.485) / 0.229 = {r_norm:.4f}")

# 2. Lặp ảnh xám [1, 2, 2] thành giả RGB [3, 2, 2]
gray = np.array([[[0.2, 0.5], [0.8, 0.485]]], dtype=np.float32)
rgb_fake = np.repeat(gray, 3, axis=0)

mean = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(3, 1, 1)
std = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(3, 1, 1)
norm_img = (rgb_fake - mean) / std

print("Shape sau lặp kênh:", rgb_fake.shape)
print("Giá trị kênh Đỏ góc dưới phải (pixel=0.485) sau Normalize:", round(float(norm_img[0, 1, 1]), 6))
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** Mô hình cảm xúc HSEmotion (EfficientNet-B0 pretrained ImageNet) yêu cầu đúng `RGB` + `mean=[0.485, 0.456, 0.406]` + `std=[0.229, 0.224, 0.225]`, trong khi mô hình tuổi/giới tính GoogleNet/Caffe lại yêu cầu `BGR` và trừ `mean=[78.426, 87.769, 114.896]` trên thang `0..255`! Mỗi mô hình pretrained có **giao ước preprocessing riêng** — lệch một bước là dự đoán sai ngay!

## 5. Tự kiểm tra

**06.03A.** Chuyển ảnh xám sang RGB bằng lặp kênh có bổ sung thông tin màu thật không?

**06.03B.** Pixel kênh đỏ sau ToTensor=0.485, normalize mean=0.485,std=0.229 cho bao nhiêu?

---

**Đáp án ngắn:**

- **06.03A:** **Không.** Lặp kênh chỉ sao chép cùng một cường độ sáng ra 3 kênh để khớp kích thước đầu vào 3 kênh của mạng, không tạo ra thông tin màu sắc thật nào.
- **06.03B:** $\frac{0.485 - 0.485}{0.229} = \mathbf{0.0}$.

[Mục lục phần](../README.md) · [Bài trước](../../06-transfer-learning/lessons/02-freeze-backbone-train-head.md) · [Bài tiếp](../../06-transfer-learning/lessons/04-fine-tuning-and-unfreezing.md)
