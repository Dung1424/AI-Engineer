# Bài 05.05 — Kiểm tra gradient bằng một phép tính khác

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Khi tự viết công thức đạo hàm (hoặc tự viết một custom layer/loss trong PyTorch), làm sao biết chắc bạn **không sai dấu trừ, không quên nhân `2`, không quên chia `n`**?

Câu trả lời chuẩn kỹ sư AI là **Numerical Gradient Check (Kiểm tra bằng sai phân trung tâm)** — nhích nhẹ tham số lên `+h` và xuống `-h`, rồi so độ dốc đo được với công thức giải tích:

$$
\frac{\partial L}{\partial w} \approx \frac{L(w + h,\, b) - L(w - h,\, b)}{2h}
$$

- **Trong thực tế:** `torch.autograd.gradcheck` trong PyTorch chạy chính phép kiểm tra sai phân này để kiểm định mọi phép toán mới trước khi đưa vào huấn luyện!

## 2. Quy tắc giữ nguyên các tham số còn lại

Muốn kiểm tra 2 đạo hàm riêng tại `(w, b)` với bước `h`:

| Cần kiểm tra | 2 lần gọi hàm Loss | Tham số giữ cố định |
| --- | --- | --- |
| `grad_w` | `L(w + h, b)` và `L(w - h, b)` | Giữ nguyên `b` |
| `grad_b` | `L(w, b + h)` và `L(w, b - h)` | Giữ nguyên `w` |

> **Tuyệt đối không đổi cả `w` và `b` cùng lúc** trong cùng 1 lần gọi `L(...)`, vì lúc đó bạn đo tốc độ thay đổi chéo chứ không phải đạo hàm riêng.

## 3. Vì sao không chọn `h` quá lớn cũng không quá nhỏ?

- **`h` quá lớn (`h = 0.5`):** Đường cong bị bẻ thẳng thành đoạn dài nên sai số xấp xỉ lớn.
- **`h` quá nhỏ (`h = 1e-14`):** Số thực `float64` bị mất chữ số có nghĩa khi trừ hai số gần hệt nhau (*catastrophic cancellation*).
- **Mức ngọt cho kiểm tra thực tế:** **`h = 1e-5`** (hoặc `1e-4`), đối chiếu sai số `< 1e-6` là đạt!

## 4. Chạy thử ngay bằng Python

```python
import numpy as np

x = np.array([1.0, 2.0, 3.0])
y = np.array([3.0, 5.0, 8.0])

def mse_loss(w: float, b: float) -> float:
    return float(np.mean((w * x + b - y) ** 2))

w, b, h = 2.0, 1.0, 1e-5
errors = w * x + b - y
# 1. Công thức giải tích
ana_gw = float(2 * np.mean(errors * x))
ana_gb = float(2 * np.mean(errors))
# 2. Sai phân trung tâm độc lập
num_gw = (mse_loss(w + h, b) - mse_loss(w - h, b)) / (2 * h)
num_gb = (mse_loss(w, b + h) - mse_loss(w, b - h)) / (2 * h)

print(f"grad_w | Công thức: {ana_gw:.6f} | Sai phân: {num_gw:.6f} | Lệch: {abs(ana_gw - num_gw):.2e}")
print(f"grad_b | Công thức: {ana_gb:.6f} | Sai phân: {num_gb:.6f} | Lệch: {abs(ana_gb - num_gb):.2e}")
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Dùng sai phân để train mạng hàng triệu tham số:** Sai phân cần gọi hàm Loss `2 × số_tham_số` lần cho mỗi bước (rất chậm!) — nó chỉ dùng để **kiểm định (debug/test)** trên bộ nhỏ, còn lúc train luôn dùng công thức / Autograd.

## Tự làm

**05.05A.** Viết bốn cặp tham số dùng kiểm tra hai gradient tại `w=2, b=1` với `h=0.001`.

**05.05B.** Nếu gradient công thức và sai phân khác nhau, có thể kết luận ngay công thức sai không? Nêu hai thứ cần kiểm tra.

> **Mẹo kiểm nhanh:** Câu A chỉ nhích riêng `w ± 0.001` (giữ `b=1`) và riêng `b ± 0.001` (giữ `w=2`); câu B nhớ rằng bản thân phép sai phân cũng có thể lỗi do chọn `h` không hợp lý hoặc nhầm tham số trong code kiểm tra!

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự viết được đoạn kiểm tra sai phân trung tâm cho bất kỳ hàm Loss nhỏ nào trước khi đưa vào vòng huấn luyện.

[Mục lục phần](../README.md) · [Bài trước](../../05-calculus/lessons/04-partial-derivatives-and-gradients.md) · [Bài tiếp](../../06-optimization-and-ml/lessons/01-loss-functions.md)
