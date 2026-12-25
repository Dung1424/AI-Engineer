# Bài 01.03 — Phương trình: tìm đầu vào chưa biết

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Ở bài trước, bạn biết đầu vào `x` và tính đầu ra `y`. Phương trình làm **chiều ngược lại**: bạn đã biết mục tiêu `y` (hoặc ngưỡng cảnh báo `t`) và muốn tìm ngược ra giá trị `x` làm điều kiện xảy ra.

```mermaid
flowchart LR
    X["Đầu vào x chưa biết"] -->|"× 4 rồi + 10"| Y["Mục tiêu y = 30"]
    Y -->|"Bước 1: trừ 10 hai vế → 20"| M["4x = 20"]
    M -->|"Bước 2: chia 4 hai vế → 5"| ANS["Nghiệm x = 5"]
```

- **Trong AI:** Sau này khi tìm điểm **đạo hàm bằng 0** (`2w - 6 = 0` → `w = 3`) để tìm đáy hàm Loss, hay tìm **ngưỡng quyết định (decision boundary)** nơi xác suất đúng bằng `0.5`, bạn đều đang giải phương trình.

## 2. Giải từng bước (giữ cân bằng hai vế)

| Phương trình | Bước 1 (gỡ cộng/trừ) | Bước 2 (gỡ nhân/chia) | Thử lại (bắt buộc!) |
| --- | --- | --- | --- |
| `4x + 10 = 30` | `4x = 20` | `x = 20 / 4 = 5` | `4×5 + 10 = 30` ✓ |
| `-2x + 3 = 11` | `-2x = 8` | `x = 8 / (-2) = -4` | `-2×(-4) + 3 = 11` ✓ |
| `x / 3 + 2 = 6` | `x / 3 = 4` | `x = 4 × 3 = 12` | `12 / 3 + 2 = 6` ✓ |

Tổng quát với `ax + b = t` (khi `a ≠ 0`):

$$
x = \frac{t - b}{a}
$$

## 3. Khi nào không có nghiệm duy nhất?

Nếu hệ số **`a = 0`**, phương trình biến thành `b = t` và rơi vào 2 trường hợp đặc biệt:
- `0x + 3 = 5` → **Vô nghiệm** (không giá trị `x` nào thỏa).
- `0x + 3 = 3` → **Vô số nghiệm** (mọi `x` đều thỏa).

Cả hai trường hợp đều **không được phép chia cho `a = 0`**.

## 4. Chạy thử ngay bằng Python

```python
def solve_linear(a: float, b: float, target: float) -> float:
    if a == 0:
        raise ValueError("Không có nghiệm duy nhất vì a = 0")
    return (target - b) / a

for a, b, t in [(4, 10, 30), (-2, 3, 11), (1 / 3, 2, 6)]:
    x = solve_linear(a, b, t)
    print(f"{a:.2f}x + {b} = {t}  =>  x = {x:.2f} (kiểm lại: {a * x + b:.2f})")
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Nghiệm đúng về toán nhưng vô nghĩa ngoài đời:** Giải ra `x = -4` bàn ăn hay `-2.5` người dùng là hợp lệ về đại số nhưng không hợp lệ trong miền nghiệp vụ.
- **Bỏ quên dấu âm của hệ số:** Với `-2x = 8`, chia cho `-2` ra `-4`, không phải `+4`.

## Tự làm

**01.03A.** Giải `3x−4=11` rồi kiểm tra bằng thế ngược.

**01.03B.** Phân biệt số nghiệm của `0x+7=7` và `0x+7=9`. Vì sao hàm tìm nghiệm duy nhất nên từ chối cả hai?

> **Mẹo kiểm nhanh:** Câu A cộng `4` hai vế trước rồi chia `3`; câu B kiểm tra xem có duy nhất 1 giá trị `x` hay không.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải được phương trình bậc nhất có hệ số âm/phân số, biết thử ngược nghiệm và chặn đúng trường hợp `a = 0`.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/02-variables-and-expressions.md) · [Bài tiếp](../../01-algebra-and-functions/lessons/04-functions-and-graphs.md)
