# Bài 05.03 — Chain rule: truyền độ nhạy qua các bước

> **Nhìn chuỗi 3 ô `x → h → f` ở khung Mô phỏng phía trên** khi bạn kéo `x`: bạn đang thấy tận mắt cơ chế **Forward (tính xuôi) & Backward (nhân ngược độ nhạy)** — chính là trái tim của `Backpropagation` trong Deep Learning!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Nếu **đạp ga thêm `1mm`** làm **vòng tua máy tăng gấp `2`**, và vòng tua tăng `1` đơn vị làm **tốc độ xe tăng gấp `6`**, thì tổng độ nhạy từ chân ga tới tốc độ xe là **`6 × 2 = 12`**!

Đó chính xác là toàn bộ **Chain Rule (quy tắc dây chuyền)** cho hàm hợp $f(x) = g(h(x))$:

$$
\frac{df}{dx} = \frac{df}{dh} \cdot \frac{dh}{dx} = g'(h(x)) \cdot h'(x)
$$

```mermaid
flowchart LR
    X["x = 1"] -->|"h = 2x + 1 (nhạy ×2)"| H["h = 3"]
    H -->|"f = h² (nhạy ×2h = ×6)"| F["f = 9"]
    F -.->|"Truyền ngược: df/dx = 6 × 2 = 12"| X
```

## 2. Áp thẳng vào 1 bước học của AI (sai số 1 mẫu)

Xét một mô hình dự đoán đi qua 3 mắt xích nối tiếp để tính Loss theo trọng số `w`:

```mermaid
flowchart LR
    W["Trọng số w"] -->|"pred = w·x + b (nhạy: x)"| P["pred"]
    P -->|"error = pred - y (nhạy: 1)"| E["error"]
    E -->|"L = error² (nhạy: 2·error)"| L["Loss L"]
```

Nhân dọc 3 độ nhạy từ cuối về đầu:

$$
\frac{\partial L}{\partial w} = (2 \cdot \text{error}) \times 1 \times x = 2 \cdot \text{error} \cdot x
$$

> **Đây chính là cách PyTorch `loss.backward()` hoạt động!** Khi chạy xuôi (`forward`), mạng lưu lại các giá trị trung gian (`pred`, `error`, `h`); khi gọi `backward()`, nó nhân ngược các độ nhạy cục bộ qua từng lớp theo đúng Chain Rule.

## 3. Chạy thử ngay bằng Python

```python
# Kiểm chứng Chain Rule cho f(x) = (2x + 1)^2 tại x = 1
x = 1.0
h = 2 * x + 1           # Forward bước 1 -> h = 3
f = h ** 2              # Forward bước 2 -> f = 9

df_dh = 2 * h           # Backward bước 2 -> 6
dh_dx = 2.0             # Backward bước 1 -> 2
df_dx = df_dh * dh_dx   # Chain Rule      -> 12

# Đối chiếu với khai triển (2x+1)^2 = 4x^2 + 4x + 1 -> đạo hàm 8x + 4
print(f"Forward: h={h}, f={f} | Chain Rule df/dx = {df_dx} | Khai triển 8x+4 = {8*x + 4}")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Quên nhân độ nhạy hàm trong (`h'(x)`):** Rất hay gặp khi tính đạo hàm `(3x + 2)²` hay `exp(2x)` — quên nhân hệ số `3` hoặc `2` bên trong!
- **Quên đánh giá hàm ngoài tại giá trị trung gian `h(x)`:** Không viết $2x \cdot 2$ mà phải là $2 \cdot h(x) \cdot 2 = 2(2x+1)\cdot 2$.

## Tự làm

**05.03A.** Tính đạo hàm `(3x+2)²` tại `x=0` bằng chain rule.

**05.03B.** Tính đạo hàm `exp(2x)` theo quy tắc hàm hợp. Vì sao không chỉ là `exp(2x)`?

> **Mẹo kiểm nhanh:** Câu A đặt `h = 3x + 2` (tại `x=0` thì `h=2`), rồi nhân `(2h) × 3`; câu B đặt `h = 2x` nên có thêm thừa số `h'(x) = 2`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Vẽ được sơ đồ mắt xích xuôi/ngược cho hàm hợp 2–3 bước và suy ra gọn công thức $2\cdot\text{error}\cdot x$ bằng Chain Rule.

[Mục lục phần](../README.md) · [Bài trước](../../05-calculus/lessons/02-basic-derivative-rules.md) · [Bài tiếp](../../05-calculus/lessons/04-partial-derivatives-and-gradients.md)
