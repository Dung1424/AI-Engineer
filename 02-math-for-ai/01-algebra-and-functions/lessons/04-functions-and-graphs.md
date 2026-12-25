# Bài 01.04 — Hàm số và đồ thị: cùng một quy tắc ở hai cách nhìn

> **Thử kéo thanh trượt `w`, `b`, `x` ở khung Mô phỏng tương tác phía trên** để nhìn trực tiếp đường thẳng đổi độ dốc và dịch lên xuống trước khi đọc công thức!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một **hàm số** giống như một **cỗ máy biến đổi**: đưa một đầu vào hợp lệ `x`, máy luôn trả ra **đúng một** đầu ra `f(x)`:

- Ký hiệu `f(2) = 5` đọc là *"giá trị của hàm `f` tại `x = 2` bằng `5`"* (không phải `f × 2`).
- **Trong AI:** Mọi mô hình Machine Learning, từ hồi quy tuyến tính `y = wx + b` đến mạng Neural sâu 100 lớp, đều là **một hàm số** (hoặc chuỗi nhiều hàm nối tiếp nhau — gọi là **hàm hợp**).

## 2. Đọc ý nghĩa của `w` (độ dốc) và `b` (mức nền)

Xét quy tắc dự báo đường thẳng `y = wx + b`:

| Tham số | Vai trò hình học trên đồ thị | Ý nghĩa thực tế |
| --- | --- | --- |
| **`w` (độ dốc / weight)** | `x` tăng thêm `1` đơn vị thì `y` thay đổi bao nhiêu | `w > 0`: đi lên; `w < 0`: đi xuống; `|w|` càng lớn đường càng dốc |
| **`b` (mức nền / bias)** | Điểm đường thẳng cắt trục dọc tại `x = 0` | Giá trị nền mặc định khi đầu vào bằng `0` |

Công thức đo độ dốc từ 2 điểm `(x₁, y₁)` và `(x₂, y₂)`:

$$
w = \frac{y_2 - y_1}{x_2 - x_1}
$$

Ví dụ đi qua `(1, 3)` và `(3, 7)` thì độ dốc `w = (7 - 3) / (3 - 1) = 2`.

## 3. Hàm hợp — Cốt lõi của Mạng Neural nhiều lớp

Nối hai hàm `f(x) = 2x + 1` và `g(t) = t²` nghĩa là lấy **đầu ra hàm trước làm đầu vào hàm sau**:

```mermaid
flowchart LR
    X["x = 2"] -->|"f(x) = 2x + 1"| H["Đầu ra lớp 1: t = 5"]
    H -->|"g(t) = t²"| Y["Đầu ra lớp 2: 25"]
```

**Thứ tự cực kỳ quan trọng:**
- `g(f(2)) = (2×2 + 1)² = 5² = 25`
- `f(g(2)) = 2×(2²) + 1 = 2×4 + 1 = 9` (đổi thứ tự cho kết quả khác hẳn!).

## 4. Chạy thử ngay bằng Python

```python
def f(x: float) -> float:
    return 2 * x + 1

def g(t: float) -> float:
    return t ** 2

for x in [0, 1, 2, 3]:
    print(f"x={x} -> f(x)={f(x)} -> g(f(x))={g(f(x))}")

print("So sánh thứ tự tại x=2: g(f(2)) =", g(f(2)), "| f(g(2)) =", f(g(2)))
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Quên miền xác định:** `1 / x` cấm `x = 0`; `sqrt(x)` cấm `x < 0` trên số thực — đưa giá trị ngoài miền vào sẽ sinh `NaN` hoặc `inf` làm hỏng toàn bộ quá trình train.
- **Đánh đồng dự báo với sự thật:** `f(4) = 9` là dự báo của quy tắc hiện tại, chưa chắc khớp thực tế (phần 06 sẽ đo sai số bằng hàm Loss).

## Tự làm

**01.04A.** Với `f(x)=−x+4`, tính tại `x=0, 2, 5`; giải thích dấu của độ dốc.

**01.04B.** Với `f(x)=x+2`, `g(t)=3t`, tính `g(f(1))` và `f(g(1))`.

> **Mẹo kiểm nhanh:** Câu A có `w = -1 < 0` nên `x` càng tăng thì `f(x)` càng giảm; câu B tính từ **trong ngoặc ra ngoài**.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc được độ dốc `w`, mức nền `b` trên đồ thị và tính đúng thứ tự của một hàm hợp 2 lớp.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/03-solving-equations.md) · [Bài tiếp](../../01-algebra-and-functions/lessons/05-powers-roots-and-logarithms.md)
