# Bài 05.04 — Đạo hàm riêng và gradient: đang thay đổi cái gì

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một mô hình AI có **nhiều tham số cùng lúc** (ít nhất là 2 tham số `w, b`; còn LLM có hàng tỷ tham số!). Khi hàm Loss phụ thuộc nhiều biến, ta đặt từng câu hỏi riêng:

- **Đạo hàm riêng theo `w` ($\frac{\partial L}{\partial w}$):** Giữ chặt `b` đứng yên, chỉ nhích `w` → Loss đổi ra sao?
- **Đạo hàm riêng theo `b` ($\frac{\partial L}{\partial b}$):** Giữ chặt `w` đứng yên, chỉ nhích `b` → Loss đổi ra sao?
- **Vector Gradient ($\nabla L$):** Gom tất cả đạo hàm riêng thành 1 vector duy nhất $\nabla L = \left[\frac{\partial L}{\partial w}, \frac{\partial L}{\partial b}\right]$.

> **Nơi Đại số tuyến tính gặp Giải tích:** Khi chỉnh tham số một bước nhỏ $\Delta\theta$, mức thay đổi của Loss xấp xỉ đúng bằng **Dot Product** $\Delta L \approx \nabla L \cdot \Delta\theta$!

## 2. Tính tay đầy đủ cho 1 mẫu và nhiều mẫu (MSE)

**Trên 1 mẫu** (`x = 2, y = 5`, đang thử `w = 1, b = 0`):
- `prediction = 1×2 + 0 = 2` → `error = pred - y = 2 - 5 = -3` → `loss = (-3)² = 9`.
- $\frac{\partial L}{\partial w} = 2 \cdot \text{error} \cdot x = 2 \times (-3) \times 2 = \mathbf{-12}$.
- $\frac{\partial L}{\partial b} = 2 \cdot \text{error} = 2 \times (-3) = \mathbf{-6}$.
- Cả hai đều **âm** → muốn giảm Loss, ta cần **tăng** `w` và `b` lên (đúng với quy tắc trừ gradient ở bài 06.02!).

**Trên nhiều mẫu (MSE trung bình trên `n` mẫu):** Chỉ việc lấy trung bình đạo hàm các mẫu!

$$
\frac{\partial \text{MSE}}{\partial w} = \frac{2}{n}\sum_{i=1}^{n} \text{error}_i \cdot x_i, \qquad
\frac{\partial \text{MSE}}{\partial b} = \frac{2}{n}\sum_{i=1}^{n} \text{error}_i
$$

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

x = np.array([1.0, 2.0])
y = np.array([3.0, 5.0])
w, b = 1.0, 0.0

pred = w * x + b
errors = pred - y
mse = float(np.mean(errors ** 2))
grad_w = float(2 * np.mean(errors * x))
grad_b = float(2 * np.mean(errors))

print(f"pred={pred} | errors={errors} | MSE={mse:.2f}")
print(f"Gradient [grad_w, grad_b] = [{grad_w}, {grad_b}]")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Nhầm đạo hàm theo đầu vào `x` với đạo hàm theo trọng số `w`:** Lúc huấn luyện, dữ liệu `(x, y)` là **cố định**; thứ ta lấy đạo hàm theo để cập nhật là **tham số `(w, b)`**.
- **Nghĩ `gradient = 0` chắc chắn là đáy cực tiểu:** Cả $x^2$ (đáy cực tiểu) và $-x^2$ (đỉnh cực đại) và $x^3$ (điểm yên ngựa) đều có đạo hàm bằng `0` tại `x = 0`.
- **Cập nhật `w` trước rồi mới tính `grad_b`:** Sai! Mọi đạo hàm riêng trong 1 bước học phải tính trên **cùng một bộ tham số cũ `(w, b)`**.

## Tự làm

**05.04A.** Với `x=1, y=4, w=2, b=0`, tính `prediction`, `error`, `loss` và hai đạo hàm riêng.

**05.04B.** Vì sao hai gradient trong một bước gradient descent cần tính tại cùng bộ tham số cũ?

> **Mẹo kiểm nhanh:** Câu A: `pred = 2`, `error = 2 - 4 = -2`, `loss = 4`, sau đó áp `2 * error * x` và `2 * error`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính đúng vector gradient `[grad_w, grad_b]` trên 1 mẫu và batch nhiều mẫu, đồng thời hiểu rõ đại lượng nào đang giữ cố định.

[Mục lục phần](../README.md) · [Bài trước](../../05-calculus/lessons/03-chain-rule.md) · [Bài tiếp](../../05-calculus/lessons/05-numerical-gradient-checks.md)
