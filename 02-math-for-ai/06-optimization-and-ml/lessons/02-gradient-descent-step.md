# Bài 06.02 — Một bước học: vì sao trừ gradient

> **Thử bấm nút “+ 1 bước học” ở khung Mô phỏng Gradient Descent phía trên** với 3 mức `η = 0.15`, `η = 1.00`, và `η = 1.10` để nhìn tận mắt quả bóng lăn mượt xuống đáy hay văng ra khỏi parabol!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Ở Phần 05, bạn biết **Gradient ($\nabla L$) luôn chỉ hướng làm Loss TĂNG nhanh nhất**. Vậy muốn làm Loss **GIẢM xuống**, ta chỉ cần đi **NGƯỢC hướng Gradient**:

$$
\theta_{\text{new}} = \theta_{\text{old}} - \eta \cdot \nabla L(\theta_{\text{old}})
$$

Trong đó $\eta$ (**Learning Rate** — tốc độ học) quyết định mỗi bước ta sải chân dài hay ngắn:
- Tại $L(w) = (w - 3)^2$, $w = 0$: gradient = $2(0 - 3) = \mathbf{-6}$ (âm → dốc xuống bên phải).
- Trừ đi số âm tức là **cộng thêm**: với $\eta = 0.15$, $w_{\text{new}} = 0 - 0.15 \times (-6) = \mathbf{0.9}$ → Loss tụt ngay từ `9.0` xuống `4.41`!

## 2. Vì sao Learning Rate ($\eta$) là siêu tham số sống còn?

| Mức Learning Rate $\eta$ trên $L(w)=(w-3)^2$ | Hiện tượng xảy ra | Nhận xét |
| --- | --- | --- |
| **Quá nhỏ (`η = 0.01`)** | Nhích từng chút xíu | An toàn nhưng tốn rất nhiều bước để tới đáy |
| **Vừa phải (`η = 0.15`)** | Tụt đều mượt về `w = 3` | Hội tụ nhanh và ổn định |
| **Chạm ngưỡng (`η = 1.00`)** | Nhảy qua lại mãi `0 ↔ 6` | Không bao giờ giảm Loss |
| **Quá lớn (`η = 1.10`)** | Văng ngày càng xa (`0 → 6.6 → -0.92 → ...`) | **Phân kỳ (Diverge) → bùng nổ thành `NaN`!** |

![Các bước với một tham số](../../figures/gradient_descent.png)

## 3. Một bước cập nhật 2 tham số (`w, b`) cùng lúc

Với 3 ngày `x = [1, 2, 3]`, `y = [3, 5, 8]`, bắt đầu ở `w = 2, b = 1` (`MSE = 1/3 ≈ 0.333`):
1. `errors = [0, 0, -1]` → `grad_w = -2`, `grad_b = -2/3`.
2. Cập nhật **đồng thời** với `η = 0.1`: `w_new = 2 - 0.1×(-2) = 2.2`, `b_new = 1 - 0.1×(-2/3) ≈ 1.067`.
3. `MSE` mới giảm mạnh từ `0.333` xuống **`0.133`**!

## 4. Chạy thử ngay bằng Python

```python
import numpy as np

x = np.array([1.0, 2.0, 3.0])
y = np.array([3.0, 5.0, 8.0])

for lr in [0.1, 1.0]:
    w, b = 2.0, 1.0
    errors = (w * x + b) - y
    old_mse = float(np.mean(errors ** 2))
    grad_w = float(2 * np.mean(errors * x))
    grad_b = float(2 * np.mean(errors))
    w -= lr * grad_w
    b -= lr * grad_b
    new_mse = float(np.mean((w * x + b - y) ** 2))
    print(f"lr={lr:<3} -> w={w:.3f}, b={b:.3f} | MSE: {old_mse:.4f} -> {new_mse:.4f}")
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Dùng dấu `+` thay vì `-` khi cập nhật:** Sẽ đi leo đỉnh (Gradient Ascent) làm Loss tăng vọt thay vì giảm!
- **Quên rằng công thức chỉ đảm bảo giảm Loss cục bộ:** Khi $\eta$ quá lớn, bước nhảy vượt qua đáy thung lũng sang bờ bên kia cao hơn.

## Tự làm

**06.02A.** Với `L(w)=(w−3)²`, `w=0`, `η=0.1`, tính `w` mới và `loss` mới.

**06.02B.** Nếu gradient theo `w` bằng `−8` và `η=0.05`, `w` thay đổi bao nhiêu? Nếu gradient bằng `0` thì đã chắc cực tiểu chưa?

> **Mẹo kiểm nhanh:** Câu A tính `w_mới = 0 - 0.1 × (-6) = 0.6`, rồi `Loss = (0.6 - 3)²`; câu B chú ý dấu trừ `-η × (-8) = +0.4`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự thực hiện 1 bước cập nhật Gradient Descent cho 1 và 2 tham số, và giải thích được vì sao chọn `η` quá lớn làm Loss tăng vọt.

[Mục lục phần](../README.md) · [Bài trước](../../06-optimization-and-ml/lessons/01-loss-functions.md) · [Bài tiếp](../../06-optimization-and-ml/lessons/03-training-loop.md)
