# Bài 06.01 — Pretrained và transfer learning là gì

## 1. Đứng trên vai người khổng lồ thay vì dạy máy nhìn từ con số 0

Huấn luyện một mạng CNN lớn (như ResNet18 với ~11.2 triệu tham số) từ trọng số ngẫu nhiên đòi hỏi hàng trăm nghìn ảnh và nhiều giờ GPU. Nếu bạn chỉ có 500 ảnh sản phẩm lỗi của công ty mình, train từ đầu sẽ overfit ngay lập tức!

**Transfer Learning (Học chuyển giao)** giải quyết bằng cách tận dụng một **mô hình Pretrained** đã được huấn luyện sẵn trên hàng triệu ảnh (như ImageNet 1,000 lớp):

```mermaid
flowchart LR
    P["Backbone Pretrained<br/>(đã biết nhận diện cạnh, góc, hình khối, hoa văn)"] --> H["Thay Head cuối:<br/>Linear(512 → 1,000) ➜ Linear(512 → 10)"]
    H --> T["Train Head mới (khởi tạo ngẫu nhiên)<br/>trên dữ liệu bài toán của bạn"]
```

## 2. Hai hiểu nhầm cực kỳ hay gặp khi gọi `torchvision.models`

1. **`resnet18(weights=None)` KHÔNG hề dùng kiến thức Pretrained!**
   - `weights=None` chỉ khởi tạo **bộ khung kiến trúc rỗng với trọng số ngẫu nhiên** (train từ đầu — *from scratch*).
   - Muốn thực sự nạp tri thức đã học trên ImageNet, phải truyền rõ trọng số như `resnet18(weights=ResNet18_Weights.DEFAULT)`.
2. **Khi thay head 1,000 lớp thành head 10 lớp, BẮT BUỘC phải huấn luyện head mới:**
   - Lớp `model.fc = nn.Linear(512, 10)` mới tạo ra có **trọng số hoàn toàn ngẫu nhiên** và chưa hề biết nhãn `0..9` của bạn là gì. Nếu đem suy luận ngay mà không train, độ chính xác chỉ ngang đoán bừa (`~10%`)!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa sự khác biệt giữa nạp backbone có trọng số sẵn với lớp head mới khởi tạo ngẫu nhiên:

```python
import numpy as np

# Mô phỏng đặc trưng 512 chiều trích ra từ backbone pretrained
rng = np.random.default_rng(42)
features = rng.normal(size=(4, 512))  # batch 4 ảnh

# Head mới thay từ 1,000 lớp thành 10 lớp -> trọng số khởi tạo ngẫu nhiên
W_head = rng.normal(scale=0.05, size=(512, 10))
b_head = np.zeros(10)

logits_untrained = features @ W_head + b_head
print("Shape đặc trưng backbone:", features.shape)
print("Shape logits head mới (10 lớp):", logits_untrained.shape)
print("Nhãn đoán ngẫu nhiên trước khi train head:", logits_untrained.argmax(axis=1))
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 04 (`projects/04-image-classifier`) & Repo 12 (`projects/12-video-analytics`):** Toàn bộ mô hình thị giác thực chiến (YOLO11s-Pose, YuNet, HSEmotion) đều dùng trọng số pretrained hàng triệu ảnh — nhờ đó trên một chiếc laptop cá nhân bạn vẫn chạy phân tích video tốc độ thời gian thực mà không cần tự gom 10 triệu ảnh để train từ đầu.

## 5. Tự kiểm tra

**06.01A.** Gọi resnet18(weights=None) có nghĩa đã dùng kiến thức pretrained không?

**06.01B.** Thay head 1,000 lớp thành 10 lớp có cần học head mới không?

---

**Đáp án ngắn:**

- **06.01A:** **Không.** `weights=None` chỉ tạo khung kiến trúc ResNet18 với trọng số khởi tạo ngẫu nhiên; phải truyền bộ trọng số pretrained (như `ResNet18_Weights.DEFAULT`) mới dùng kiến thức đã học sẵn.
- **06.01B:** **Có, bắt buộc.** Lớp head 10 lớp mới thay vào được khởi tạo ngẫu nhiên và chưa biết gì về các nhãn của bài toán mới nên cần huấn luyện trên tập Train của bạn.

[Mục lục phần](../README.md) · [Bài trước](../../05-images-and-cnn/lessons/05-augmentation-and-image-splits.md) · [Bài tiếp](../../06-transfer-learning/lessons/02-freeze-backbone-train-head.md)
