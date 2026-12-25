# Bài 04.03 — Debug bằng một batch rất nhỏ

## 1. Bí quyết tiết kiệm hàng giờ chờ GPU của kỹ sư Deep Learning

Đừng bao giờ viết xong code mạng mới rồi chạy ngay 50 epoch trên toàn bộ 100,000 ảnh! Trước khi train thật, hãy luôn chạy bài kiểm tra **"Sanity Check 2 phút"**:

```mermaid
flowchart LR
    C1["Bước 1: Kiểm tra Loss lúc khởi tạo<br/>10 lớp đều nhau → Loss ≈ ln(10) ≈ 2.303"] --> C2["Bước 2: Tắt Dropout/Augment,<br/>lấy ĐÚNG 1 batch nhỏ (8 mẫu)"]
    C2 --> C3["Bước 3: Train 50–100 bước<br/>Loss có tụt sát về 0.00 không?"]
    C3 -->|"KHÔNG tụt"| BUG["Chắc chắn có BUG trong code!<br/>(quên zero_grad, sai loss, sai nhãn, LR quá nhỏ/lớn)"]
    C3 -->|"Tụt sát 0"| OK["Đường ống học hoạt động đúng!<br/>Bắt đầu train trên toàn bộ Train + chấm Val"]
```

## 2. Hiểu đúng ý nghĩa của hai kiểm tra này

1. **Mốc Loss khởi tạo (`ln(K)`):**
   - Với bài toán phân loại 10 lớp, khi trọng số khởi tạo nhỏ và các logits gần bằng nhau, xác suất mỗi lớp là $1/10 = 0.1$.
   - Cross-Entropy của một nhãn đúng bằng:
     $$\text{CE} = -\ln\left(\frac{1}{10}\right) = \ln(10) \approx \mathbf{2.3026}$$
   - Nếu mới bước 0 mà loss là `0.01` (rò rỉ nhãn?) hoặc `25.0` (đầu vào chưa chuẩn hóa hoặc trọng số khởi tạo quá lớn?), bạn phát hiện lỗi ngay trong 1 giây!
2. **Overfit được 8 mẫu Train nói lên điều gì — và KHÔNG nói lên điều gì?**
   - Nó **CHỈ chứng minh** đường ống forward → loss → backward → optimizer đang nối đúng và mô hình đủ sức biểu diễn để ghi nhớ dữ liệu.
   - Nó **TUYỆT ĐỐI KHÔNG chứng minh** mô hình sẽ hoạt động tốt hay tổng quát hóa được trên dữ liệu mới! Để đánh giá tổng quát hóa, ta vẫn cần tập Validation và Test độc lập.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng mốc khởi tạo $\ln(10) \approx 2.3026$ và chạy nhanh một bài kiểm tra overfit 8 mẫu:

```python
import numpy as np

# 1. Mốc Cross-Entropy khởi tạo cho K = 10 lớp đều nhau
k = 10
expected_init_ce = np.log(k)
print(f"Mốc khởi tạo CE cho {k} lớp đều nhau: ln({k}) = {expected_init_ce:.4f}")

# 2. Sanity check: overfit 8 mẫu bằng 1 lớp tuyến tính + softmax
rng = np.random.default_rng(42)
X = rng.normal(size=(8, 6))
y = np.array([0, 1, 2, 3, 4, 5, 6, 7])  # 8 mẫu thuộc 8 lớp khác nhau
W = np.zeros((6, 10))
b = np.zeros(10)

for step in [0, 10, 40, 100]:
    logits = X @ W + b
    shifted = logits - logits.max(axis=1, keepdims=True)
    probs = np.exp(shifted) / np.exp(shifted).sum(axis=1, keepdims=True)
    ce = -np.mean(np.log(probs[np.arange(8), y] + 1e-12))
    acc = (logits.argmax(axis=1) == y).mean()
    print(f"Step {step:3d}: loss={ce:.4f} | train_acc_8_mau={acc:.0%}")
    # Chạy thêm các bước cập nhật giữa các mốc in
    for _ in range(30):
        logits = X @ W + b
        shifted = logits - logits.max(axis=1, keepdims=True)
        probs = np.exp(shifted) / np.exp(shifted).sum(axis=1, keepdims=True)
        dlogits = probs.copy()
        dlogits[np.arange(8), y] -= 1.0
        dlogits /= 8.0
        W -= 0.5 * (X.T @ dlogits)
        b -= 0.5 * dlogits.sum(axis=0)
```

## 4. Lỗi hay gặp ngoài thực tế

- **Quên tắt `DataLoader(shuffle=True)` khi định overfit 1 batch:** Nếu mỗi vòng lặp bạn lại lấy một batch ngẫu nhiên khác nhau, đó không còn là test overfit 1 batch cố định nữa; hãy lấy đúng 1 lần `xb, yb = next(iter(train_loader))` rồi lặp trên đúng cặp `(xb, yb)` đó.

## 5. Tự kiểm tra

**04.03A.** Overfit được 8 mẫu train có chứng minh model tốt trên dữ liệu mới không?

**04.03B.** Với logits 10 lớp đều bằng nhau, CE của một nhãn đúng xấp xỉ bao nhiêu?

---

**Đáp án ngắn:**

- **04.03A:** **Không.** Overfit thành công 8 mẫu chỉ là sanity check chứng minh code training loop không bị lỗi kỹ thuật và mô hình đủ sức học; nó không hề chứng minh khả năng tổng quát hóa trên dữ liệu mới.
- **04.03B:** Xấp xỉ **$\ln(10) \approx 2.303$** (chính xác hơn là `2.3026`).

[Mục lục phần](../README.md) · [Bài trước](../../04-validation-and-debugging/lessons/02-metrics-and-checkpoints.md) · [Bài tiếp](../../04-validation-and-debugging/lessons/04-regularization-and-learning-rate.md)
