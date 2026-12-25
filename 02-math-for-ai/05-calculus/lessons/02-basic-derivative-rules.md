# Bài 05.02 — Các quy tắc đạo hàm cơ bản

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Bạn **không cần nhớ 50 công thức giải tích phức tạp** để làm AI Engineer — trong 95% bài toán Machine Learning & Deep Learning, bạn chỉ xoay quanh đúng **6 quy tắc gọn nhẹ** trong bảng dưới đây:

| Dạng hàm `f(x)` | Đạo hàm `f'(x)` | Ví dụ nhanh | Dùng ở đâu trong AI? |
| --- | --- | --- | --- |
| Hằng số `c` | `0` | `(5)' = 0` | Số hạng không phụ thuộc tham số biến mất |
| Bậc nhất `ax + b` | `a` | `(3x + 2)' = 3` | Lớp tuyến tính `wx + b` |
| Lũy thừa $x^n$ | $n x^{n-1}$ | $(x^3)' = 3x^2$ | Hàm mất mát **MSE** $(e)^2 \to 2e$ |
| Tổng & hệ số $a u + b v$ | $a u' + b v'$ | $(3x^2 + 2x)' = 6x + 2$ | Tổng loss trên nhiều mẫu |
| Tích $u \cdot v$ | $u'v + uv'$ | $(x \cdot x)' = 1\cdot x + x\cdot 1 = 2x$ | Các công thức kết hợp 2 hàm biến thiên |
| Mũ $e^x$ và Log $\ln(x)$ | $e^x$ và $\frac{1}{x}$ ($x>0$) | $(\ln x)' = 1/x$ | **Softmax** ($e^z$) và **Cross-Entropy** ($-\ln p$) |

## 2. Vì sao quy tắc tích là $u'v + uv'$ (không phải $u'v'$)?

Hãy thử kiểm tra nhanh với $f(x) = x \cdot x = x^2$ (với $u = x, v = x$):
- Nếu đoán sai là $u' \cdot v' = 1 \times 1 = 1$ → **sai ngay lập tức!** (vì ta biết $(x^2)' = 2x$).
- Dùng đúng $u'v + uv' = 1\cdot x + x\cdot 1 = \mathbf{2x}$ → khớp 100%!
- Trực giác: Khi $x$ tăng nhẹ, cả $u$ lẫn $v$ cùng đổi nên diện tích hình chữ nhật $u \times v$ tăng thêm **hai dải biên** $u\Delta v + v\Delta u$.

## 3. Chạy thử ngay bằng Python

```python
import math

def numerical_deriv(fn, x: float, h: float = 1e-5) -> float:
    return (fn(x + h) - fn(x - h)) / (2 * h)

f = lambda x: 3 * x**2 + 2 * x + 5
print("Đa thức tại x=2 | Công thức 6x+2 =", 6 * 2 + 2, "| Số học =", round(numerical_deriv(f, 2.0), 5))
print("exp(1.5)        | Công thức      =", round(math.exp(1.5), 5), "| Số học =", round(numerical_deriv(math.exp, 1.5), 5))
print("ln(4.0)         | Công thức 1/4  =", 0.25, "| Số học =", round(numerical_deriv(math.log, 4.0), 5))
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Quên miền xác định của $\ln(x)$:** Đạo hàm $1/x$ chỉ hợp lệ khi $x > 0$; khi $x \to 0^+$ độ dốc $1/x$ vọt ra vô cực — đó là lý do nếu xác suất $p \approx 0$ trong Cross-Entropy thì gradient sẽ bùng nổ (*Exploding Gradient*) nếu không kẹp biên.

## Tự làm

**05.02A.** Tính đạo hàm `f(x)=2x³−3x+4` tại `x=2`.

**05.02B.** Dùng quy tắc tích để tính đạo hàm `x(x+1)`, rồi kiểm tra bằng khai triển.

> **Mẹo kiểm nhanh:** Câu A lấy đạo hàm từng số hạng thành `6x² - 3` rồi thay `x = 2`; câu B đặt `u = x`, `v = x + 1` rồi áp `u'v + uv'`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nhớ gọn 6 quy tắc trong bảng, tính đúng đạo hàm đa thức/tích nhỏ và biết tự kiểm lại bằng sai phân Python.

[Mục lục phần](../README.md) · [Bài trước](../../05-calculus/lessons/01-rates-and-limits.md) · [Bài tiếp](../../05-calculus/lessons/03-chain-rule.md)
