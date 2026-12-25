# Bài 01.02 — Biến và biểu thức: đọc công thức thành thao tác

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một mô hình AI đơn giản nhất thực chất chỉ là một **biểu thức có đầu vào và tham số**:

$$
c = 4x + 10
$$

- **`x` (Biến đầu vào / Feature):** Thay đổi theo từng khách hàng hoặc từng mẫu dữ liệu (ví dụ: số giờ sử dụng, số lượng sản phẩm).
- **`4` và `10` (Tham số / Parameters):** Cố định trong quy tắc hiện tại. Khi huấn luyện AI (Chặng 3–4), máy tính sẽ **tự tìm bộ tham số `w, b` tốt nhất** từ dữ liệu.

| Ký hiệu toán | Cách đọc thành thao tác | Code Python tương ứng |
| --- | --- | --- |
| `4x + 10` | Lấy `x` nhân `4`, rồi cộng `10` | `4 * x + 10` |
| `3(x + 2)` | Cộng `x + 2` trước, rồi nhân `3` | `3 * (x + 2)` |
| `x = 3` (toán) vs Python | Toán là đẳng thức; Python `=` là gán, `==` là so sánh | `x = 3` và `x == 3` |

## 2. Biến đổi biểu thức là giữ nguyên giá trị

Hai quy tắc vàng bạn dùng suốt trong giải tích và tối ưu:

1. **Nhân phân phối:** `3(x + 2) = 3x + 6`. Thử `x = 4`: vế trái `3 × 6 = 18`, vế phải `12 + 6 = 18`.
2. **Chỉ gộp các số hạng cùng bậc:**
   - `2x + 3x = 5x` (cùng bậc `x` → gộp được).
   - `x + x²` **không** gộp thành `2x²` (thử `x = 3`: `3 + 9 = 12`, còn `2 × 9 = 18`).

## 3. Giữ đồng nhất đơn vị (Lỗi chết người khi đưa dữ liệu vào AI)

Giả sử phí dùng theo giờ là `4 đơn vị/giờ` và phí nền `10`:
- Nếu `x` tính bằng **giờ**: `c = 4 * x + 10` (2 giờ → `18`).
- Nếu ai đó truyền `x` bằng **phút** (`120` phút) mà quên đổi hệ số: `4 * 120 + 10 = 490` — **sai gấp 60 lần phần biến đổi!** Phải đổi hệ số thành `4 / 60` hoặc quy `x` về giờ trước.

## 4. Chạy thử ngay bằng Python

```python
def compute_fee(duration_hours: float, hourly_rate: float = 4.0, base_fee: float = 10.0) -> float:
    return hourly_rate * duration_hours + base_fee

for hours in [0, 1.5, 3]:
    print(f"x = {hours} giờ -> phí = {compute_fee(hours)}")

# Kiểm chứng tính phân phối với x = 4
x = 4
print("3(x+2) == 3x+6 ?", 3 * (x + 2) == 3 * x + 6)
print("x + x^2 =", x + x**2, "| 2*x^2 =", 2 * x**2)
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Lẫn lộn đơn vị đầu vào:** Trong Repo 12 (đo tốc độ xe), chỉ cần trộn `pixel/frame` với `mét/giây` là tốc độ `km/h` lập tức sai hoàn toàn.
- **Tưởng viết công thức bằng Python là đã "train AI":** Khi tham số `4, 10` do người tự gõ, đó mới là **quy tắc cứng (rule-based)**; AI chỉ bắt đầu khi hệ số được học từ dữ liệu.

## Tự làm

**01.02A.** Rút gọn `2(x+3)+x` và tính tại `x=4`.

**01.02B.** Quy tắc `y=5x+2` đang nhận `x` theo giờ. Nếu đầu vào là phút, hệ số nhân với số phút phải là bao nhiêu?

> **Mẹo kiểm nhanh:** Câu A nhân mở ngoặc `2x + 6 + x` trước rồi mới thay `x = 4`; câu B chia hệ số theo giờ cho `60`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Thay số, rút gọn biểu thức đúng bậc và kiểm soát chặt đơn vị đầu vào trước khi đưa vào công thức.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/01-numbers-and-ratios.md) · [Bài tiếp](../../01-algebra-and-functions/lessons/03-solving-equations.md)
