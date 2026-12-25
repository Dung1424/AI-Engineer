# Bài 01.04 — fit, predict, tham số và siêu tham số

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Hầu hết thư viện ML (`scikit-learn`, `XGBoost`, `LightGBM`) đều dùng chung đúng **3 động từ vàng**:

| Phương thức | Làm gì? | Dùng trên tập nào? |
| --- | --- | --- |
| **`.fit(X, y)`** | **Học** các tham số / thống kê (`coef_`, `mean_`, `scale_`) từ dữ liệu | **CHỈ dùng trên Train** (hoặc từng fold train trong CV) |
| **`.transform(X)`** | **Áp dụng lại** thống kê đã học để biến đổi dữ liệu (điền khuyết, chuẩn hóa, mã hóa) | Train, Validation, Test và Request mới |
| **`.predict(X)`** | Dùng tham số đã học để **dự đoán** đầu ra (không sửa model) | Validation, Test và Production API |

## 2. Phân biệt rạch ròi: Tham số vs Siêu tham số

Đây là câu hỏi phỏng vấn AI Engineer xuất hiện gần như 100%:

| Loại | Ai chọn? | Khi nào có giá trị? | Ví dụ cụ thể trong `scikit-learn` |
| --- | --- | --- | --- |
| **Siêu tham số (Hyperparameter)** | **Kỹ sư AI** truyền vào lúc khởi tạo (chọn bằng Validation/CV) | **Trước** khi gọi `.fit()` | `max_depth=5`, `n_estimators=100`, `alpha=0.1`, `C=1.0`, `n_neighbors=5` |
| **Tham số đã học (Learned Parameter)** | **Thuật toán** tự học từ dữ liệu (thường kết thúc bằng dấu `_`) | **Sau** khi gọi `.fit()` | `model.coef_`, `model.intercept_`, `scaler.mean_`, `scaler.scale_` |

## 3. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge

X_train = np.array([[10.0], [20.0], [30.0]])
y_train = np.array([21.0, 41.0, 61.0])
X_test = np.array([[40.0]])

# alpha=0.1 là SIÊU THAM SỐ (ta chọn trước khi fit)
scaler = StandardScaler().fit(X_train)
model = Ridge(alpha=0.1).fit(scaler.transform(X_train), y_train)

# mean_, coef_, intercept_ là THAM SỐ ĐÃ HỌC (có dấu gạch dưới _)
print("Scaler đã học từ train: mean_ =", scaler.mean_, "| scale_ =", np.round(scaler.scale_, 2))
print("Ridge đã học: coef_ =", np.round(model.coef_, 2), "| intercept_ =", round(float(model.intercept_), 2))
print("Dự đoán trên X_test (CHỈ transform, không fit lại!):", round(float(model.predict(scaler.transform(X_test))[0]), 2))
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Gọi `.fit_transform(X_test)` trên tập Test:** Lỗi kinh điển làm **rò rỉ dữ liệu** và phá vỡ hoàn toàn thang đo đã học từ Train! Trên Validation/Test/Production **CHỈ được gọi `.transform()`**.

## Tự làm

**01.04A.** `coef_` của hồi quy và `max_depth` của cây thuộc hai nhóm nào?

**01.04B.** `StandardScaler.transform` trên test có được tính lại `mean` từ test không?

> **Mẹo kiểm nhanh:** Câu A nhìn dấu `_` cuối tên (`coef_` học sau `.fit()`, `max_depth` truyền trước `.fit()`); câu B nhớ `transform` luôn dùng lại `mean_` đã lưu từ Train.

[Lời giải: tìm mã 01.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt tức thì siêu tham số với tham số đã học và không bao giờ gọi nhầm `.fit_transform()` lên tập Test.

[Mục lục phần](../README.md) · [Bài trước](../../01-foundations/lessons/03-types-of-learning.md) · [Bài tiếp](../../01-foundations/lessons/05-first-model.md)
