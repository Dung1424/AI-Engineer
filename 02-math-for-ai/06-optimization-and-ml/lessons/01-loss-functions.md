# Bài 06.01 — Loss: chọn cách đo sai sau khi đã hiểu hàm số

> **Mở tab “2. Softmax & Cross-Entropy” ở khung Mô phỏng tương tác phía trên** để kéo thử điểm logit của 3 cảm xúc (*Vui vẻ, Trung tính, Tức giận*) và nhiệt độ `T` xem xác suất cùng Loss `-log(p)` đổi tức thì!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một mô hình không thể tự học nếu không có **thước đo độ tệ** — đó chính là **Hàm mất mát (Loss Function)**:
- Loss càng nhỏ → dự đoán càng sát thực tế.
- Nếu chỉ cộng sai số có dấu `(-2) + (+2) = 0`, hai lỗi ngược dấu sẽ triệt tiêu nhau làm mô hình tưởng mình đang đoán hoàn hảo! Vì vậy ta phải dùng **trị tuyệt đối (MAE)**, **bình phương (MSE)** hoặc **log xác suất (Cross-Entropy)**.

## 2. So sánh 3 hàm Loss quan trọng nhất toàn ngành AI

| Hàm Loss | Công thức | Dùng cho bài toán nào? | Đặc tính cốt lõi |
| --- | --- | --- | --- |
| **MAE** | $\frac{1}{n}\sum \|\hat{y}_i - y_i\|$ | Hồi quy (dự đoán số) | Cùng đơn vị với `y`, ít bị số ngoại lệ kéo lệch (**Repo 09**) |
| **MSE** | $\frac{1}{n}\sum (\hat{y}_i - y_i)^2$ | Hồi quy cần phạt nặng lỗi lớn | Sai số `[0, 4]` bị phạt gấp đôi `[2, 2]` (`8` vs `4`); đạo hàm cực mượt |
| **Softmax + Cross-Entropy** | $p_k = \frac{e^{z_k}}{\sum_j e^{z_j}},\; L = -\ln(p_{\text{true}})$ | **Phân loại ảnh (Repo 04), 8 cảm xúc (Repo 12) & dự đoán token LLM (Chặng 5)** | Phạt cực nặng khi AI đoán sai mà lại tự tin (`p = 0.01 → Loss = 4.6`) |

## 3. Tính tay nhanh MAE & MSE

Với 3 ngày `x = [1, 2, 3]`, suất thật `y = [3, 5, 8]`:

| Quy tắc | Dự đoán `ŷ` | Sai số `ŷ - y` | `MAE` | `MSE` |
| --- | --- | --- | ---: | ---: |
| **A (`2x + 1`)** | `[3, 5, 7]` | `[0, 0, -1]` | `1/3 ≈ 0.333` | `1/3 ≈ 0.333` |
| **B (`x + 1`)** | `[2, 3, 4]` | `[-1, -2, -4]` | `7/3 ≈ 2.333` | `(1+4+16)/3 = 7.0` |

## 4. Softmax ổn định số học & Cross-Entropy (chạy thử Python)

Trong code AI thật (như `face_analyzer.py` ở Repo 12), luôn trừ `max(logits)` trước khi lấy `exp` để tránh tràn số `OverflowError`:

```python
import numpy as np

# 1. Hồi quy: MAE vs MSE
y_true = np.array([3.0, 5.0, 8.0])
y_pred = np.array([3.0, 5.0, 7.0])
errors = y_pred - y_true
print(f"MAE = {np.mean(np.abs(errors)):.4f} | MSE = {np.mean(errors ** 2):.4f}")

# 2. Phân loại / LLM: Softmax ổn định + Cross-Entropy Loss
logits = np.array([2.2, 0.6, -0.5])  # [Vui vẻ (đúng), Trung tính, Tức giận]
shifted = logits - np.max(logits)
probs = np.exp(shifted) / np.sum(np.exp(shifted))
ce_loss = -np.log(probs[0])
print("Xác suất Softmax:", np.round(probs, 3), "| Tổng =", round(float(probs.sum()), 3))
print(f"Cross-Entropy Loss (-ln p_đúng) = {ce_loss:.4f}")
```

## 5. Cạm bẫy hay gặp khi làm AI

- **So trực tiếp con số MAE với MSE:** Đơn vị của MAE là `suất`, còn đơn vị của MSE là `suất²` — không thể nói *"MAE 2.0 tốt hơn MSE 4.0"*.
- **Tính Loss khi chưa có nhãn thật `y`:** Lúc dự đoán cho khách mới (inference) chỉ có `ŷ`, không thể tính Loss ngay lập tức.

## Tự làm

**06.01A.** Với `y=[2,4]`, `prediction=[1,7]`, tính `MAE` và `MSE`.

**06.01B.** Model gán xác suất `0.8` và `0.2` cho nhãn đúng. Cái nào có `−ln(p)` thấp hơn? Tính gần đúng.

> **Mẹo kiểm nhanh:** Câu A: sai số `[-1, +3]` → trị tuyệt đối `[1, 3]` và bình phương `[1, 9]`; câu B nhớ `p` càng gần `1` thì `-ln(p)` càng gần `0`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt rõ khi nào chọn MAE, MSE hay Softmax + Cross-Entropy và tự viết được hàm tính cả 3 bằng NumPy.

[Mục lục phần](../README.md) · [Bài trước](../../05-calculus/lessons/05-numerical-gradient-checks.md) · [Bài tiếp](../../06-optimization-and-ml/lessons/02-gradient-descent-step.md)
