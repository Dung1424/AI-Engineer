# Bài 02.02 — Dot product: cộng các đóng góp có trọng số

> **Thử kéo hai vector ở khung Mô phỏng tương tác phía trên** và bấm nút **“Dài gấp đôi”** để thấy ngay Dot Product tăng gấp đôi khi vector dài ra!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

**Dot Product (tích vô hướng)** là phép toán xuất hiện nhiều nhất trong toàn bộ ngành AI — thực chất chỉ là **"nhân từng cặp rồi cộng hết lại"**:

$$
x \cdot w = \sum_{j=1}^{d} x_j w_j = x_1 w_1 + x_2 w_2 + \dots + x_d w_d
$$

- **Vào:** 2 vector cùng độ dài. **Ra:** đúng **1 con số duy nhất**.
- **Dùng ở đâu trong AI?**
  - **1 Nơ-ron trong Mạng Neural:** lấy đặc trưng `x` dot với trọng số `w` rồi cộng `bias` → `y = x · w + b`.
  - **Self-Attention trong LLM (Transformer):** lấy vector Query `Q` dot với vector Key `K` để chấm xem 2 từ trong câu liên quan đến nhau mạnh cỡ nào!

## 2. Tính tay từng bước bằng bảng

Giả sử một ngày có đặc trưng `x = [3, 1]` (*3 bàn, 1 đơn giao*) và bộ trọng số `w = [2, 1]` (*mỗi bàn 2 suất, mỗi đơn 1 suất*), mức nền `b = 1`:

| Đặc trưng | Giá trị `x_j` | Trọng số `w_j` | Đóng góp `x_j × w_j` |
| --- | ---: | ---: | ---: |
| Số bàn | `3` | `2` | `6` |
| Số đơn giao | `1` | `1` | `1` |
| **Dot product `x · w`** | | | **`6 + 1 = 7`** |
| **Dự báo `x · w + b`** | | `b = 1` | **`7 + 1 = 8` suất** |

## 3. Dấu và độ lớn nói lên điều gì?

- **Triệt tiêu dấu:** Với `a = [1, -2, 3]` và `b = [4, 0, -1]`, các đóng góp là `4`, `0`, `-3` → tổng `a · b = 1`. Dot nhỏ có thể do các số trái dấu bù nhau chứ không phải các tọa độ đều nhỏ.
- **Nhạy với độ dài:** Với `a = [3, 4]`, `b = [1, 2]` → `dot = 11`. Kéo dài `2a = [6, 8]` → `dot = 22`. Vì Dot thưởng cho vector dài, khi muốn so **hướng thuần túy** ta sẽ dùng **Cosine** ở bài 02.04.

## 4. Chạy thử ngay bằng Python

```python
import numpy as np

x = np.array([3, 1])
w = np.array([2, 1])
b = 1
dot_val = x @ w  # tương đương np.dot(x, w)
print(f"Đóng góp từng phần: {x * w} -> dot = {dot_val} -> dự báo = {dot_val + b}")

a = np.array([1, -2, 3])
c = np.array([4, 0, -1])
print("Ví dụ trái dấu a @ c =", a @ c)
```

## 5. Cạm bẫy hay gặp khi làm AI

- **Lệch thứ tự đặc trưng:** Nếu đảo `x` thành `[1, 3]` mà giữ nguyên `w = [2, 1]`, Python vẫn chạy ra số `5` không báo lỗi nhưng **sai hoàn toàn ý nghĩa nghiệp vụ**!
- **Nhầm `x * w` với `x @ w`:** `x * w` nhân từng phần tử trả về một **mảng** `[6, 1]`, còn `x @ w` cộng tổng lại trả về **1 con số** `7`.

## Tự làm

**02.02A.** Tính dot của `[2,3]` và `[−1,4]`, ghi từng đóng góp.

**02.02B.** Với `weights=[2,1]`, `bias=1`, dự báo cho `[0,3]`. Đổi thứ tự đặc trưng có còn cùng ý nghĩa không?

> **Mẹo kiểm nhanh:** Câu A tính `2×(-1) + 3×4`; câu B tính `0×2 + 3×1 + 1`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính được dot nhiều chiều, phân biệt rõ `x * w` với `x @ w` và biết vì sao dot chịu ảnh hưởng bởi độ dài vector.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/01-vectors-and-combinations.md) · [Bài tiếp](../../02-linear-algebra/lessons/03-length-and-distance.md)
