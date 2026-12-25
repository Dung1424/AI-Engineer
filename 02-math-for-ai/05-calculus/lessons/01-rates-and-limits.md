# Bài 05.01 — Đạo hàm bắt đầu từ tốc độ thay đổi

> **Kéo thanh trượt `x` ở khung Mô phỏng phía trên** để nhìn đường tiếp tuyến màu cam nghiêng lên xuống theo độ dốc $f'(x)$ và nằm ngang đúng tại đáy cực tiểu!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Đạo hàm không phải công thức học thuộc lòng — nó chỉ trả lời đúng **1 câu hỏi thực tế**:
> *"Nếu tôi nhích đầu vào `x` thêm một chút xíu, đầu ra `f(x)` sẽ tăng hay giảm, và mạnh gấp mấy lần?"*

- **Đạo hàm dương (`f'(x) > 0`):** Đường cong đang đi lên (tăng `x` → `f(x)` tăng).
- **Đạo hàm âm (`f'(x) < 0`):** Đường cong đang đi xuống (tăng `x` → `f(x)` giảm).
- **Đạo hàm bằng `0` (`f'(x) = 0`):** Tiếp tuyến nằm ngang — dấu hiệu ta có thể đang đứng ngay **đáy hàm Loss**!
- **Trong AI:** Mọi thuật toán học bằng Gradient Descent (từ hồi quy tuyến tính tới PyTorch `loss.backward()` huấn luyện LLM) đều dùng đạo hàm để biết **nên chỉnh trọng số tăng lên hay giảm xuống**.

## 2. Từ tốc độ trung bình thu nhỏ bước `h → 0`

Xét $f(x) = x^2$ tại điểm $x = 3$ ($f(3) = 9$). Thu nhỏ bước nhảy `h`:

| Bước nhảy `h` | Mức tăng `f(3 + h) - f(3)` | Tốc độ trung bình `(f(3+h) - f(3)) / h` |
| ---: | ---: | ---: |
| `1` | `16 - 9 = 7` | `7.000` |
| `0.1` | `9.61 - 9 = 0.61` | `6.100` |
| `0.01` | `9.0601 - 9 = 0.0601` | `6.010` |
| `0.001` | `9.006001 - 9 = 0.006001` | **`6.001 → tiến về 6`** |

Khai triển tổng quát cho mọi $x$:

$$
\frac{(x + h)^2 - x^2}{h} = \frac{2xh + h^2}{h} = 2x + h \xrightarrow{h \to 0} 2x
$$

Vậy $f'(x) = 2x$. Tại $x = 3$: $f'(3) = 6$; tại $x = -3$: $f'(-3) = -6$ (dù cùng có $f(x) = 9$, một bên đang đi xuống còn một bên đang đi lên!).

![Độ dốc đoạn và tại điểm](../../figures/derivative.png)

## 3. Dùng đạo hàm để dự đoán nhanh thay đổi nhỏ

Với thay đổi $\delta$ rất nhỏ: $f(x + \delta) \approx f(x) + f'(x)\cdot\delta$.
Tại $x = 3$, tăng $\delta = 0.01$: dự đoán tăng $6 \times 0.01 = 0.06$, mức tăng thật là `0.0601` (gần như khít!).

## 4. Chạy thử ngay bằng Python

```python
f = lambda x: x ** 2
x = 3.0
for h in [1.0, 0.1, 0.01, 0.001, 1e-5]:
    slope = (f(x + h) - f(x)) / h
    print(f"h = {h:<7} -> độ dốc xấp xỉ = {slope:.6f}")

print("Xấp xỉ tuyến tính tại 3.01:", f(3.0) + (2 * 3.0) * 0.01, "| Thật:", f(3.01))
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Thay thẳng `h = 0` vào công thức:** Không bao giờ chia cho `0`; đạo hàm là **giới hạn khi `h` tiến sát `0`** chứ không phải phép chia `0 / 0`.
- **Nhầm giá trị hàm `f(x)` với độ dốc `f'(x)`:** `f(3) = 9` cho biết *đang đứng cao bao nhiêu*, còn `f'(3) = 6` cho biết *mặt đất dưới chân đang dốc cỡ nào*.

## Tự làm

**05.01A.** Tại `x=2`, `f(x)=x²` có đạo hàm bao nhiêu? Dự báo mức tăng khi `x` tăng `0.01` và tính mức tăng thật.

**05.01B.** `f(3)=9` và `f'(3)=6` có mâu thuẫn không? Nêu ý nghĩa mỗi số.

> **Mẹo kiểm nhanh:** Câu A: $f'(2) = 2\times 2 = 4$, dự báo tăng $4 \times 0.01 = 0.04$, đối chiếu với $2.01^2 - 2^2$.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc được đạo hàm như độ dốc tiếp tuyến cục bộ, tự khai triển ra $f'(x) = 2x$ và phân biệt rõ `f(x)` với `f'(x)`.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/06-expectation-and-variance.md) · [Bài tiếp](../../05-calculus/lessons/02-basic-derivative-rules.md)
