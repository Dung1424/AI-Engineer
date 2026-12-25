# Bài 05.04 — Ghép CNN hoàn chỉnh và đọc logits

## 1. Giải phẫu trọn vẹn một mạng `TinyCNN` 10 lớp

Ghép tất cả các viên gạch của Phần 01–05 lại, ta có kiến trúc `TinyCNN` chuẩn gọn dùng cho bài toán phân loại 10 chữ số (0..9):

```mermaid
flowchart LR
    I["Input<br/>[N, 1, 8, 8]"] --> C1["Conv2d(1→16, k=3, p=1) + ReLU<br/>[N, 16, 8, 8]"]
    C1 --> P1["MaxPool2d(2, 2)<br/>[N, 16, 4, 4]"]
    P1 --> C2["Conv2d(16→32, k=3, p=1) + ReLU<br/>[N, 32, 4, 4]"]
    C2 --> FL["Flatten(start_dim=1)<br/>[N, 512]"]
    FL --> FC["Linear(512 → 10)<br/>Logits: [N, 10]"]
```

Với kiến trúc phân loại **10 lớp** này, khi đưa vào **batch `N = 7` ảnh**:
- Tensor đầu ra `logits` có shape **`[7, 10]`**,
- Nghĩa là có **10 logits cho mỗi ảnh**, tổng cộng $7 \times 10 = \mathbf{70}$ giá trị logits cho cả batch 7 ảnh.

## 2. Cảnh báo lớn nhất khi đọc xác suất Softmax: bẫy "Tự tin 99% vào ảnh rác!"

Giả sử mạng `TinyCNN` chỉ được huấn luyện trên 10 chữ số `0..9`. Bây giờ người dùng tải lên một **bức ảnh con mèo** hoặc một **ảnh nhiễu trắng** (dữ liệu ngoài miền — *Out-of-Distribution / OOD*):

- Vì Softmax **bắt buộc ép tổng 10 con số phải cộng lại bằng `1.0`**, nếu logit của chữ số `8` tình cờ lớn hơn các logit còn lại chỉ vài đơn vị (ví dụ `logit[8] = 6.0`, các số kia quanh `0.5`), Softmax hoàn toàn có thể trả về **`score(lớp 8) = 0.99` (99%!)**.
- **Kết luận sống còn:** **`Softmax score = 0.99` KHÔNG BAO GIỜ bảo đảm ảnh đó chắc chắn là một chữ số đúng (nhất là với ảnh ngoài miền)!** Softmax chỉ phản ánh *độ chênh tương đối giữa 10 lớp đóng có sẵn*, chứ không biết khái niệm *"không thuộc lớp nào cả"*.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng shape logits cho batch 7 và thấy cách một vector logits ngoài miền vẫn cho ra Softmax > 99%:

```python
import numpy as np

batch_size, num_classes = 7, 10
rng = np.random.default_rng(42)
logits_batch = rng.normal(size=(batch_size, num_classes))
print(f"Batch {batch_size} ảnh, {num_classes} lớp -> shape logits: {logits_batch.shape} (tổng {logits_batch.size} logits)")

# Minh họa ảnh ngoài miền (OOD) vẫn dễ dàng đạt Softmax > 0.99
ood_logits = np.array([0.2, -0.3, 0.5, 0.1, -0.1, 0.0, 0.4, -0.2, 6.8, 0.3])
shifted = ood_logits - ood_logits.max()
probs = np.exp(shifted) / np.exp(shifted).sum()
pred_class = int(probs.argmax())
print(f"Ảnh ngoài miền -> đoán nhãn '{pred_class}' với Softmax = {probs[pred_class]:.4f} (tổng={probs.sum():.4f})")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 04 (`projects/04-image-classifier`) & Repo 12 (`projects/12-video-analytics`):** Để tránh nhận diện nhầm vật lạ ngoài miền, hệ thống sản xuất thường kết hợp nhiều lớp bảo vệ: (1) một bộ phát hiện vùng quan tâm trước (ví dụ YuNet chỉ cắt đúng vùng có khuôn mặt rồi mới đưa sang bộ phân loại cảm xúc), (2) kiểm tra kích thước/độ mờ và ngưỡng tin cậy tối thiểu, (3) hiệu chỉnh nhiệt độ (*temperature scaling*) hoặc lớp `"other/background"` khi cần.

## 5. Tự kiểm tra

**05.04A.** Mạng trên có bao nhiêu logits cho batch 7?

**05.04B.** Softmax score lớn nhất 0.99 có bảo đảm ảnh ngoài miền là một chữ số đúng không?

---

**Đáp án ngắn:**

- **05.04A:** Shape đầu ra là `[7, 10]` — gồm **10 logits mỗi ảnh**, tổng cộng **`70` logits** cho cả batch 7 ảnh.
- **05.04B:** **Không.** Softmax ép phân phối trên tập đóng 10 lớp nên rất dễ tự tin ảo (0.99) ngay cả trên ảnh ngoài miền (như ảnh mèo hay ảnh nhiễu) mà không hề chứng minh ảnh đó là chữ số hợp lệ.

[Mục lục phần](../README.md) · [Bài trước](../../05-images-and-cnn/lessons/03-padding-stride-and-pooling.md) · [Bài tiếp](../../05-images-and-cnn/lessons/05-augmentation-and-image-splits.md)
