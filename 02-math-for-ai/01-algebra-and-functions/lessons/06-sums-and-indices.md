# Bài 01.06 — Chỉ số và tổng: mở công thức thành từng dòng

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Nhiều người sợ toán AI chỉ vì nhìn thấy chữ $\Sigma$ (Sigma) dày đặc trong tài liệu. Thực ra $\Sigma$ **không có gì huyền bí — nó chính là vòng lặp `for` + phép cộng `sum(...)` trong Python!**

$$
\sum_{i=1}^{n} x_i = x_1 + x_2 + \dots + x_n
$$

- **Trong AI:** Mọi công thức quan trọng bạn sắp gặp ở Phần 02–06 đều dùng $\Sigma$:
  - **Dot product:** $\sum x_j w_j$
  - **Trung bình & Phương sai:** $\frac{1}{n}\sum x_i$ và $\frac{1}{n}\sum (x_i - \bar{x})^2$
  - **MSE Loss:** $\frac{1}{n}\sum (\hat{y}_i - y_i)^2$

## 2. Quy tắc vàng: Đọc từ trong ngoặc ra ngoài

Với dãy `x = [2, 4, 6]` ($n = 3$), nhìn bảng sau để thấy **đổi thứ tự bình phương và cộng ra kết quả khác hẳn**:

| Công thức | Ý nghĩa | Mở ra từng số hạng | Kết quả |
| --- | --- | --- | ---: |
| $\sum_{i=1}^{3} x_i$ | Cộng từng phần tử | `2 + 4 + 6` | **12** |
| $\sum_{i=1}^{3} x_i^2$ | **Bình phương từng số trước**, rồi mới cộng | `2² + 4² + 6² = 4 + 16 + 36` | **56** |
| $\left(\sum_{i=1}^{3} x_i\right)^2$ | **Cộng hết trước**, rồi mới bình phương | `(2 + 4 + 6)² = 12²` | **144** |

## 3. Ghép cặp hai dãy theo cùng chỉ số `i`

Khi có hai dãy cùng độ dài `a = [1, 2, 3]` và `b = [4, 5, 6]`, chỉ số chung `i` ghép đúng phần tử cùng vị trí (đây chính là tiền thân của **Dot Product** ở bài 02.02):

| Vị trí `i` (toán / Python) | `a_i` | `b_i` | Tích `a_i × b_i` |
| --- | ---: | ---: | ---: |
| `1` (Python `[0]`) | 1 | 4 | `4` |
| `2` (Python `[1]`) | 2 | 5 | `10` |
| `3` (Python `[2]`) | 3 | 6 | `18` |
| **Tổng $\sum a_i b_i$** | | | **32** |

## 4. Chạy thử ngay bằng Python

```python
values = [2, 4, 6]
sum_vals = sum(values)
sum_sq = sum(v ** 2 for v in values)
sq_of_sum = sum_vals ** 2
print(f"Tổng={sum_vals} | Tổng bình phương={sum_sq} | Bình phương tổng={sq_of_sum}")

a, b = [1, 2, 3], [4, 5, 6]
paired_sum = sum(x * y for x, y in zip(a, b, strict=True))
print("Tổng ghép cặp a_i * b_i =", paired_sum)
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Lệch chỉ số 1 vs 0:** Công thức toán thường viết $i = 1 \dots n$, còn Python đánh chỉ số `0 ... n-1`.
- **Ghép 2 mảng khác độ dài mà không báo lỗi:** `zip(a, b)` mặc định âm thầm cắt bỏ phần dư! Luôn dùng `zip(a, b, strict=True)` hoặc kiểm tra `len(a) == len(b)` để bắt lỗi sớm.

## Tự làm

**01.06A.** Với `x=[1,3]`, tính tổng `x_i²` và `(tổng x_i)²`.

**01.06B.** Với `a=[2,−1]`, `b=[3,4]`, mở và tính tổng `a_i*b_i`; viết ý nghĩa của chỉ số chung.

> **Mẹo kiểm nhanh:** Câu A tính `1² + 3²` vs `(1 + 3)²`; câu B tính `2×3 + (-1)×4` (để ý dấu âm).

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Khi gặp bất kỳ công thức $\Sigma$ nào, tự mở ra được với $n = 2, 3$ rồi chuyển thẳng sang `sum(...)` trong Python.

[Mục lục phần](../README.md) · [Bài trước](../../01-algebra-and-functions/lessons/05-powers-roots-and-logarithms.md) · [Bài tiếp](../../02-linear-algebra/lessons/01-vectors-and-combinations.md)
