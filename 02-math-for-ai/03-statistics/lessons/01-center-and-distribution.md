# Bài 03.01 — Mô tả dữ liệu: trung tâm và hình dạng phân bố

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Đừng bao giờ tin mù vào một con số trung bình duy nhất! Hai dãy `[4, 4, 4]` và `[0, 4, 8]` cùng có trung bình là `4`, nhưng dãy đầu ổn định tuyệt đối còn dãy sau biến động mạnh.

| Chỉ số | Cách tính | Ví dụ `[2, 4, 6, 100]` | Dùng ở đâu trong AI? |
| --- | --- | ---: | --- |
| **Mean (Trung bình)** | Tổng chia số phần tử | `(2+4+6+100)/4 = 28` | Đo độ trễ trung bình, tính **MSE/MAE Loss** |
| **Median (Trung vị)** | Số nằm giữa sau khi sắp xếp | `(4 + 6) / 2 = 5` | **Repo 12 (Đo tuổi khuôn mặt):** lấy trung vị tuổi qua nhiều khung hình để 1 khung nhiễu không kéo lệch tuổi! |
| **Percentile (P80, P95, P99)** | Mốc vị trí có `k%` mẫu nằm dưới | P80 của `[1,2,3,4,100]` là `4` | Theo dõi **độ trễ P95/P99** của API AI (Repo 11 Voice Agent) để biết 5% khách chậm nhất đợi bao lâu |

## 2. Vì sao một số ngoại lệ (`100`) kéo gãy Mean nhưng không lay nổi Median?

Với `[2, 4, 6, 100]`:
- **Mean = `28`** — không có một phần tử nào gần 28 cả! Con số `100` kéo mạnh trung bình lên gấp 5 lần.
- **Median = `5`** — giữ vững vùng trung tâm của đa số dữ liệu.
- **Lưu ý quan trọng:** Không tự ý xóa `100` chỉ vì nó lớn! Trong giám sát hệ thống (**Repo 09**), chính con số `100` đó có thể là **sự cố nghẽn server** cần báo động.

## 3. Đọc phân bố bằng Histogram

Histogram chia trục số thành các khoảng `[a, b)` (gồm `a`, không gồm `b`) rồi đếm số mẫu rơi vào mỗi khoảng:
- Với `[2, 4, 6, 100]`: khoảng `[0, 10)` có `3` mẫu, `[10, 100)` có `0` mẫu, `[100, 110)` có `1` mẫu.
- Nếu chia khoảng quá rộng (gộp cả `0–110` thành 1 cột), bạn sẽ mất sạch hình dạng phân bố.

## 4. Chạy thử ngay bằng Python

```python
import math
import numpy as np

data = np.array([2, 4, 6, 100])
print(f"Mean = {np.mean(data):.2f} | Median = {np.median(data):.2f}")

# So sánh P80 theo nearest-rank với np.percentile mặc định
sample = [1, 2, 3, 4, 100]
p80_nearest = sorted(sample)[math.ceil(0.8 * len(sample)) - 1]
print(f"P80 nearest-rank = {p80_nearest} | np.percentile = {np.percentile(sample, 80)}")
```

## 5. Cạm bẫy hay gặp khi làm AI

- **So sánh trực tiếp Percentile giữa hai thư viện khác quy ước nội suy:** `nearest-rank` và `linear` (`np.percentile`) có thể trả 2 số khác nhau trên tập nhỏ — luôn ghi rõ quy ước tính.

## Tự làm

**03.01A.** Tính mean và median của `[1,2,3,10]`. Vì sao chúng khác nhau?

**03.01B.** Dùng nearest-rank để lấy `P80` của `[2,3,5,7,20]`. Có nên so trực tiếp với một thư viện chưa biết phương pháp percentile không?

> **Mẹo kiểm nhanh:** Câu A: mean = `16/4`, median = trung bình 2 số giữa `2` và `3`; câu B: vị trí `ceil(0.8 × 5) = 4`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Biết khi nào cần đọc cả Mean lẫn Median, hiểu ý nghĩa của Histogram và P95/P99 khi theo dõi hệ thống AI.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/07-linear-transformations.md) · [Bài tiếp](../../03-statistics/lessons/02-variance-and-standard-deviation.md)
