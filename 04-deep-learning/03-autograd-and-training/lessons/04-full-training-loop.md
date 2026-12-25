# Bài 03.04 — Ghép batch thành epoch và lịch sử học

## 1. Phân biệt rõ Step, Batch và Epoch

- **1 Batch** = một lô `batch_size` mẫu đi qua mạng một lượt.
- **1 Optimizer Step** = một lần cập nhật trọng số (thường ứng với 1 batch).
- **1 Epoch** = đi hết toàn bộ tập Train đúng một vòng.

Ví dụ từ chính project chữ số Chặng 4: tập Train có **`1,077` mẫu**, `batch_size = 64`, `drop_last = False`, train **`12` epoch**:
- Số batch mỗi epoch = $\lceil 1077 / 64 \rceil = 17$ batch (16 batch × 64 = 1,024 mẫu, cộng 1 batch cuối 53 mẫu).
- Tổng số step trong 12 epoch = $17 \times 12 = \mathbf{204}$ step!

## 2. Bẫy tính trung bình `Epoch Mean Loss` khi batch cuối nhỏ hơn!

Đây là lỗi âm thầm xuất hiện trong rất nhiều bài hướng dẫn trên mạng:

Giả sử 1 epoch chỉ có **2 batch**:
- Batch 1: **4 mẫu**, `mean_loss = 1.0` (tổng loss = $4 \times 1.0 = 4.0$)
- Batch 2: **1 mẫu**, `mean_loss = 5.0` (tổng loss = $1 \times 5.0 = 5.0$)

So sánh hai cách tính:
- **SAI (lấy trung bình cộng theo số batch):** $\frac{1.0 + 5.0}{2} = 3.0$ → phóng đại tầm quan trọng của batch cuối chỉ có 1 mẫu gấp 4 lần!
- **ĐÚNG (trung bình có trọng số theo số mẫu):**
  $$\text{Epoch Mean Loss} = \frac{4 \times 1.0 + 1 \times 5.0}{4 + 1} = \frac{9.0}{5} = \mathbf{1.8}$$

**Công thức chuẩn trong mọi vòng lặp PyTorch:**
- Cộng dồn `loss_sum += loss.item() * len(y)` và `n_samples += len(y)`,
- Cuối epoch chia `epoch_loss = loss_sum / n_samples`.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để thấy độ lệch rõ rệt giữa cách tính trung bình sai và đúng, đồng thời kiểm chứng con số `204` step của project:

```python
import math

# 1. So sánh tính Epoch Mean Loss (batch 4 mẫu loss=1, batch 1 mẫu loss=5)
batches = [(4, 1.0), (1, 5.0)]
wrong_mean = sum(loss for _, loss in batches) / len(batches)
weighted_mean = sum(n * loss for n, loss in batches) / sum(n for n, _ in batches)

print(f"Tính sai (trung bình theo số batch): {wrong_mean:.2f}")
print(f"Tính đúng (trọng số theo số mẫu):    {weighted_mean:.2f}")

# 2. Đếm tổng step của project: 1,077 mẫu, batch 64, 12 epoch
n_samples, batch_size, epochs = 1077, 64, 12
steps_per_epoch = math.ceil(n_samples / batch_size)
print(f"\nProject: {steps_per_epoch} batch/epoch × {epochs} epoch = {steps_per_epoch * epochs} optimizer steps")
```

## 4. Lưu lịch sử học (History) để đọc chẩn đoán

Cuối mỗi epoch, luôn ghi lại 1 bản ghi gọn gồm: `epoch`, `train_loss`, `val_loss`, `val_acc` (và `lr` nếu dùng scheduler). Bảng lịch sử này chính là "biểu đồ điện tâm đồ" giúp bạn biết ở Phần 04 khi nào nên dừng, khi nào overfit, và chọn checkpoint nào.

## 5. Lỗi hay gặp ngoài thực tế

- **Chỉ ghi `train_loss` của batch cuối cùng làm đại diện cho cả epoch:** Batch cuối có thể rất nhỏ hoặc nhiễu mạnh, làm đường cong train loss giật cục khó hiểu.

## 6. Tự kiểm tra

**03.04A.** Hai batch kích thước 4 và 1, mean loss 1 và 5 có epoch mean loss bao nhiêu?

**03.04B.** 1,077 mẫu, batch 64, 12 epoch có bao nhiêu step nếu step mỗi batch?

---

**Đáp án ngắn:**

- **03.04A:** $\frac{4 \times 1 + 1 \times 5}{4 + 1} = \frac{9}{5} = \mathbf{1.8}$ (không phải 3.0).
- **03.04B:** Mỗi epoch có $\lceil 1077 / 64 \rceil = 17$ batch, nên 12 epoch có $17 \times 12 = \mathbf{204}$ step.

[Mục lục phần](../README.md) · [Bài trước](../../03-autograd-and-training/lessons/03-optimizer-and-training-step.md) · [Bài tiếp](../../03-autograd-and-training/lessons/05-loss-shapes-and-stability.md)
