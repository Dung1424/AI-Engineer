# Bài 04 NumPy và dữ liệu dạng mảng

**Mục tiêu:** tính trên cả bảng bằng NumPy, hiểu hướng tính (`axis`) và kích thước kết quả (`shape`). Chưa cần học hết đại số tuyến tính.

Nếu chưa cài thư viện, chạy `python -m pip install -r requirements.txt` từ thư mục chặng.

> **Bấm thử trực tiếp ở Phòng thí nghiệm Python & Dữ liệu bên trên:** chọn tab **NumPy Shape & Axis**, bấm chuyển đổi giữa **`mean(axis=0)`**, **`mean(axis=1)`** và **Chuẩn hóa Z-score** để nhìn ngay hàng/cột nào đang được gom lại!

## Shape và axis bằng một bảng nhỏ

`X = np.array([[1., 2.], [3., 4.]])` là bảng 2 hàng và 2 cột, nên `X.shape` là `(2, 2)`. Trong AI/ML luôn quy ước **hàng = mẫu dữ liệu (`samples`)**, **cột = đặc trưng (`features`)**. Vector trọng số `w = [2., 1.]` tương ứng hai cột.

| Thao tác | Ý nghĩa trong bảng này | Kết quả |
| --- | --- | --- |
| `X.mean(axis=0)` | Nén chiều các hàng → ra trung bình của **từng cột** (đặc trưng) | `[2., 3.]` |
| `X.mean(axis=1)` | Nén chiều các cột → ra trung bình của **từng hàng** (mẫu) | `[1.5, 3.5]` |
| `X @ w + 1` | Nhân ma trận + bias: tính tổng có trọng số cho từng hàng (`1×2 + 2×1 + 1 = 5`) | `[5., 11.]` |

Chú ý: `X * w` là nhân từng phần tử có broadcasting, **KHÔNG** phải phép nhân ma trận `X @ w`!

## Chuẩn hóa để làm gì

Chuẩn hóa **Z-score** lấy giá trị trừ trung bình rồi chia độ lệch chuẩn (`std` mặc định của NumPy với `ddof=0`):

- Với bảng mẫu `[[1, 2], [3, 4]]`, `mean = [2, 3]`, `std = [1, 1]` → bảng chuẩn hóa là `[[-1, -1], [1, 1]]`.
- **Tránh chia cho 0:** Nếu một cột có mọi giá trị giống hệt nhau nên `std == 0`, thay mẫu số đó bằng `1.0` (`np.where(std == 0, 1.0, std)`).
- **Kỷ luật nối thẳng sang Chặng 3 (ML):** Mẫu mới `[5, 6]` **PHẢI dùng `mean` và `std` đã học từ tập dữ liệu gốc** (`(5-2)/1 = 3, (6-3)/1 = 3`), tuyệt đối không tính lại `mean/std` trên từng mẫu mới!

## Thực hành chạy thử ngay trong bài

```python
import numpy as np

X = np.array([[1.0, 2.0], [3.0, 4.0]])
w = np.array([2.0, 1.0])

mean = X.mean(axis=0)
std = X.std(axis=0)
safe_std = np.where(std == 0, 1.0, std)
X_norm = (X - mean) / safe_std

print("Shape X:", X.shape)
print("mean(axis=0) theo cột: ", mean)
print("mean(axis=1) theo hàng:", X.mean(axis=1))
print("Dự đoán tuyến tính X @ w + 1:", X @ w + 1.0)
print("Bảng chuẩn hóa Z-score:\n", X_norm)
print("Chuẩn hóa mẫu mới [5, 6] bằng thống kê cũ:", (np.array([5.0, 6.0]) - mean) / safe_std)
```

## Thực hành

```bash
python 04-numpy/example.py
```

Trong `exercises.py`, viết `column_statistics(X)`, `standardize(X, mean, std)` và `predict(X, w, b)` theo docstring. Đầu vào của bài là các mảng float hữu hạn, không rỗng, shape tương thích. Không sửa trực tiếp các mảng nhận vào.

```bash
python check_exercises.py --lesson 04
```

Bạn đạt bài khi tính tay được một hàng, giải thích shape đầu ra và xử lý một cột không đổi. Sau khi thử, xem **đáp án** (mở tab *Thực hành & đáp án* ngay trong bài).

[Bài tiếp theo pandas](../05-pandas/README.md)
