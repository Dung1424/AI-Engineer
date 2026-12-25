# Bài 03.01 — Baseline hồi quy: mốc tối thiểu phải vượt qua

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một con số lỗi đứng một mình (ví dụ *"MAE = 4.8 đơn/giờ"*) **chưa nói lên model giỏi hay dở**! Bạn bắt buộc phải đặt nó cạnh một **Baseline ngây thơ (Dummy Model)** — một quy tắc siêu đơn giản không cần học máy:

| Loại Baseline hồi quy | Quy tắc đoán | Phù hợp với metric nào? | Ví dụ thực tế |
| --- | --- | --- | --- |
| **Mean Baseline** | Mọi mẫu mới đều đoán bằng **trung bình `y_train`** | Tối ưu MSE (lỗi bình phương) | `DummyRegressor(strategy="mean")` |
| **Median Baseline** | Mọi mẫu mới đều đoán bằng **trung vị `y_train`** | Tối ưu MAE (ít bị số ngoại lệ kéo) | `DummyRegressor(strategy="median")` |
| **Seasonal Naive** | Lấy chính **giá trị giờ/ngày liền trước** làm dự báo | Chuỗi thời gian có chu kỳ (**Repo 09**!) | Mốc đối thủ thực sự khó vượt trên tải hệ thống |

> **Luật sắt của kỹ sư ML:** Nếu một mô hình phức tạp (XGBoost, Neural Net) còn không vượt nổi Baseline đơn giản trên Validation → **dừng ngay và xem lại dữ liệu**, không cần tinh chỉnh siêu tham số vô ích!

## 2. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error

X_train = np.array([[1], [2], [3]])
y_train = np.array([2.0, 4.0, 9.0])
X_val = np.array([[4], [5]])
y_val = np.array([6.0, 8.0])

for strategy in ("mean", "median"):
    base = DummyRegressor(strategy=strategy).fit(X_train, y_train)
    pred = base.predict(X_val)
    print(f"Baseline {strategy:6}: đoán = {np.round(pred, 2)} | MAE val = {mean_absolute_error(y_val, pred):.3f}")
```

## 3. Cạm bẫy hay gặp ngoài thực tế

- **Dùng `mean(y_test)` làm baseline chấm trên tập Test:** Sai nghiêm trọng! Baseline cũng là một mô hình phải **fit trên `y_train`**, rồi mới mang giá trị trung bình của `y_train` đi dự đoán cho `X_test`. Dùng `mean(y_test)` là gian lận nhìn đáp án Test.

## Tự làm

**03.01A.** Train `y=[2,4,9]`, tính dự đoán baseline `mean` và `median`.

**03.01B.** Có nên dùng `mean y_test` làm baseline test không?

> **Mẹo kiểm nhanh:** Câu A: `(2+4+9)/3 = 5`, số nằm giữa là `4`; câu B nhớ baseline chỉ được biết `y_train`.

[Lời giải: tìm mã 03.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Luôn chạy `DummyRegressor` (hoặc Seasonal Naive) làm mốc so sánh đầu tiên và fit baseline hoàn toàn trên `y_train`.

[Mục lục phần](../README.md) · [Bài trước](../../02-data-and-splitting/lessons/05-leakage-time-and-groups.md) · [Bài tiếp](../../03-regression/lessons/02-linear-regression.md)
