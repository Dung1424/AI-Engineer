# Bài 03.04 — Tương quan: đo xu hướng tuyến tính, không chứng minh nguyên nhân

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Công thức **Tương quan Pearson ($r$)** nhìn có vẻ dài, nhưng thực ra bạn **đã học rồi ở Phần 02** — nó chính là **Cosine Similarity của 2 vector sau khi đã trừ đi trung bình**!

$$
r = \frac{\sum_i (x_i - \bar{x})(y_i - \bar{y})}{\sqrt{\sum_i (x_i - \bar{x})^2}\sqrt{\sum_i (y_i - \bar{y})^2}}
= \operatorname{cosine}(x - \bar{x},\; y - \bar{y})
$$

| Giá trị `r` | Ý nghĩa hình học | Ví dụ |
| --- | --- | --- |
| **`r ≈ +1`** | Hai biến cùng tăng theo **đường thẳng** | `x = [1, 2, 3]`, `y = [2, 4, 6]` → `r = +1.0` |
| **`r ≈ -1`** | Biến này tăng thì biến kia giảm theo **đường thẳng** | `x = [1, 2, 3]`, `y = [6, 4, 2]` → `r = -1.0` |
| **`r = 0`** | **Không có xu hướng đường thẳng** *(nhưng vẫn có thể có đường cong!)* | `x = [-1, 0, 1]`, `y = x² = [1, 0, 1]` → `r = 0.0`! |

- **Trong AI:** Dùng trong bước khảo sát dữ liệu (EDA) để tìm đặc trưng nào đi cùng target, phát hiện 2 cột trùng thông tin (như trong **Repo 08 & Repo 09**).

## 2. Hai hiểu lầm kinh điển nhất về Tương quan

1. **Tương quan cao ≠ Nhân quả (Correlation ≠ Causation):** Doanh số bán kem và số người đi bơi tăng mạnh cùng nhau (`r ≈ +0.9`), nhưng ăn kem không làm người ta đi bơi — **biến ẩn "nhiệt độ mùa hè"** mới tác động lên cả hai!
2. **`r = 0` ≠ Độc lập:** Với `x = [-1, 0, 1]` và `y = x² = [1, 0, 1]`, `y` phụ thuộc hoàn toàn 100% vào `x` theo đường parabol nhưng vì đối xứng trái-phải nên Pearson trả đúng **`r = 0`**!

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

x = np.array([1.0, 2.0, 3.0])
y_up = np.array([2.0, 4.0, 6.0])
y_down = np.array([6.0, 4.0, 2.0])

# Chứng minh Pearson == Cosine sau khi trừ trung bình
dx, dy = x - x.mean(), y_up - y_up.mean()
r_manual = (dx @ dy) / (np.linalg.norm(dx) * np.linalg.norm(dy))
print(f"Tuyến tính tăng: r = {r_manual:.3f} | Giảm: r = {np.corrcoef(x, y_down)[0, 1]:.3f}")

# Phản ví dụ parabol: phụ thuộc hoàn toàn nhưng r = 0!
xp = np.array([-1.0, 0.0, 1.0])
yp = xp ** 2
print("Parabol y = x^2 -> Pearson r =", round(float(np.corrcoef(xp, yp)[0, 1]), 3))
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Dãy hằng (`[2, 2, 2]`):** Độ lệch sau khi trừ trung bình toàn là `0`, mẫu số bằng `0` nên NumPy/pandas trả `NaN` — nghĩa là không xác định, không phải tương quan bằng `0`.
- **Trộn thứ tự riêng 1 cột:** Phải luôn giữ nguyên cặp `(x_i, y_i)` cùng hàng.

## Tự làm

**03.04A.** Tính dấu và giá trị `r` của `x=[1,2,3]`, `y=[10,20,30]`.

**03.04B.** Vì sao không tính Pearson cho `x=[2,2,2]`? Một thư viện trả `nan` nên được hiểu thế nào?

> **Mẹo kiểm nhanh:** Câu A trừ trung bình `dx = [-1, 0, 1]`, `dy = [-10, 0, 10]` (cùng hướng hoàn toàn!); câu B kiểm tra mẫu số sau khi trừ trung bình.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được Pearson từ độ lệch, nhớ mẹo `Pearson = Cosine sau khi trừ mean` và không bao giờ nhầm tương quan với quan hệ nhân quả.

[Mục lục phần](../README.md) · [Bài trước](../../03-statistics/lessons/03-sampling-and-estimation.md) · [Bài tiếp](../../03-statistics/lessons/05-standardization.md)
