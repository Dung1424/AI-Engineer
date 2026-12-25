# Bài 07.01 — Project chữ số: định nghĩa đúng việc model làm

## 1. Hợp đồng bài toán (Task Contract): nói rõ việc LÀM và việc KHÔNG LÀM

Trước khi viết một dòng code PyTorch nào cho project cuối Chặng 4 (`digit-dl`), hãy ghi rõ phạm vi hợp đồng dữ liệu:

| Hạng mục | Project `digit_dl` LÀM | Project `digit_dl` KHÔNG LÀM |
| --- | --- | --- |
| **Đầu vào** | **Đúng 1 ảnh chữ số viết tay đã được cắt gọn** (10 lớp `0..9`, chuẩn hóa về lưới xám 8×8 theo `sklearn.datasets.load_digits`) | Không tự tìm vị trí nhiều chữ số trên một tờ hóa đơn / trang giấy (**Object Detection / OCR**) |
| **Đầu ra** | Xác suất cho 10 lớp `0..9` và nhãn có điểm cao nhất | Không phân tách từng pixel nền/chữ (**Segmentation**) |
| **Phạm vi dữ liệu** | 1,797 ảnh chữ số viết tay thu gọn sạch, căn giữa | **KHÔNG bảo đảm** đạt cùng độ chính xác trên mọi ảnh chụp điện thoại (đổ bóng, nghiêng, nền caro, nét bút màu) |

## 2. Tại sao phải định nghĩa giới hạn ngay từ đầu?

Khi sản phẩm thật gặp sự cố, phần lớn lỗi không phải do mô hình "ngu", mà do người dùng gửi đầu vào nằm ngoài phạm vi huấn luyện (*Domain Shift*):

- Dataset `sklearn digits` là ảnh thật viết tay nhưng đã qua xử lý căn giữa, độ phân giải thấp `8×8` và nền đồng nhất.
- Khi chụp một tờ giấy bằng camera điện thoại, ánh sáng chói, bóng tay, độ tương phản ngược (chữ đen nền trắng vs chữ sáng nền đen) làm phân phối pixel lệch hẳn. Vì vậy, **test score trên bộ `digits` chỉ đo chất lượng trong đúng miền dữ liệu đó**, tuyệt đối không phải cam kết cho mọi ảnh chụp điện thoại!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây tải nhanh bộ `sklearn.datasets.load_digits` để bạn kiểm tra ngay kích thước, miền giá trị pixel và độ cân bằng của 10 lớp:

```python
import numpy as np
from sklearn.datasets import load_digits

digits = load_digits()
X_imgs = digits.images  # shape (1797, 8, 8), giá trị 0..16
y = digits.target

unique, counts = np.unique(y, return_counts=True)
print(f"Tổng số ảnh: {len(X_imgs)} | Shape 1 ảnh: {X_imgs[0].shape}")
print(f"Miền pixel gốc: min={X_imgs.min():.1f}, max={X_imgs.max():.1f}")
print("Phân bố 10 lớp (0..9):", dict(zip(unique.tolist(), counts.tolist())))
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** Nếu muốn đọc nhiều chữ số trên biển số xe hay cảm xúc nhiều người trong một khung hình rộng, bạn phải tách thành **2 giai đoạn (2-stage pipeline)**: (1) Detector tìm khung bao từng đối tượng (YOLO / YuNet), rồi (2) Classifier mới phân loại từng vùng đã cắt gọn — giống hệt lý do `digit_dl` chỉ đảm nhận bước phân loại một chữ số đã cắt.

## 5. Tự kiểm tra

**07.01A.** Project này có tự tìm nhiều chữ số trong một tờ giấy không?

**07.01B.** Dataset này là ảnh thật nhưng nhỏ; có thể coi test score là bảo đảm cho mọi ảnh chụp điện thoại không?

---

**Đáp án ngắn:**

- **07.01A:** **Không.** Project chỉ thực hiện **phân loại một ảnh chữ số đơn đã được cắt gọn**; việc tìm nhiều chữ số trên cả trang giấy thuộc bài toán phát hiện đối tượng / OCR.
- **07.01B:** **Không.** Test score chỉ phản ánh hiệu năng trên cùng miền ảnh sạch 8×8 đã căn giữa; ảnh chụp điện thoại có góc nghiêng, ánh sáng, nền và độ phân giải khác hẳn (*domain shift*) nên cần đánh giá và điều chỉnh riêng.

[Mục lục phần](../README.md) · [Bài trước](../../06-transfer-learning/lessons/05-design-a-transfer-experiment.md) · [Bài tiếp](../../07-image-project/lessons/02-project-layers.md)
