# Bài 03.05 — MAE, RMSE, R² và đọc kết quả theo đơn vị

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Mỗi bài toán hồi quy (dự báo tải hệ thống **Repo 09**, ước lượng tốc độ/tuổi **Repo 12**) cần đọc **cùng lúc 3 thước đo** vì mỗi thước đo kể một phần khác nhau của câu chuyện:

![Nửa phải là ba giá trị thật và dự đoán dùng để tính sai số](../../figures/regression-and-errors.png)

| Thước đo | Công thức | Đơn vị | Đọc nhanh thế nào? |
| --- | --- | --- | --- |
| **MAE** | $\frac{1}{n}\sum \|y_i - \hat{y}_i\|$ | **Cùng đơn vị `y`** (suất, giờ, VND) | Sai trung bình mỗi mẫu là bao nhiêu — dễ báo cáo nhất cho quản lý |
| **RMSE** | $\sqrt{\frac{1}{n}\sum (y_i - \hat{y}_i)^2}$ | **Cùng đơn vị `y`** | Phạt nặng các ca đoán lệch rất lớn; `RMSE >> MAE` nghĩa là có nhiều ngoại lệ nặng! |
| **$R^2$** | $1 - \frac{\sum (y_i - \hat{y}_i)^2}{\sum (y_i - \bar{y})^2}$ | Không đơn vị | `1.0` là hoàn hảo; `0.0` là ngang đoán trung bình $\bar{y}$; **`< 0` là tệ hơn cả đoán trung bình!** |

## 2. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score

y_true = np.array([2.0, 4.0])
y_pred = np.array([2.0, 6.0])

mae = mean_absolute_error(y_true, y_pred)
mse = float(np.mean((y_true - y_pred) ** 2))
rmse = root_mean_squared_error(y_true, y_pred)
r2 = r2_score(y_true, y_pred)
print(f"MAE = {mae:.3f} | MSE = {mse:.3f} | RMSE = {rmse:.3f} | R² = {r2:.3f}")

# Ví dụ R² âm hoàn toàn hợp lệ (như mẫu shifted-load bị drift ở Repo 09!)
y_bad_pred = np.array([10.0, 10.0])
print("Khi dự đoán tệ hơn trung bình -> R² =", round(float(r2_score(y_true, y_bad_pred)), 3))
```

## 3. Cạm bẫy hay gặp ngoài thực tế

- **Tưởng `$R^2 < 0$` chắc chắn là lỗi bug code:** Sai! Khi dữ liệu Test bị **Data Drift** mạnh (như mẫu `shifted-load` trong **Repo 09** có $R^2 = -52.9$), model cũ đoán còn lệch hơn cả việc lấy trung bình của tập Test nên $R^2$ âm là **tín hiệu cảnh báo thật** chứ không phải lỗi code!
- **Báo MAE mà không ghi đơn vị:** *"MAE = 5"* trên dữ liệu giá nhà (5 tỷ đồng) khác một trời một vực với 5 suất ăn.

## Tự làm

**03.05A.** Với thật `[2,4]`, dự đoán `[2,6]`, tính `MAE`, `MSE`, `RMSE`.

**03.05B.** `R²` âm có nhất thiết là lỗi code không?

> **Mẹo kiểm nhanh:** Câu A có sai số `[0, -2]`, trung bình trị tuyệt đối là `1`, trung bình bình phương là `2`, căn của `2` là `√2 ≈ 1.414` (xem luôn kết quả chạy thử Python phía trên!).

[Lời giải: tìm mã 03.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc thành thạo MAE, RMSE, $R^2$ kèm đơn vị gốc và giải thích ngay ý nghĩa khi `RMSE >> MAE` hoặc $R^2 < 0$.

[Mục lục phần](../README.md) · [Bài trước](../../03-regression/lessons/04-regularization.md) · [Bài tiếp](../../04-classification/lessons/01-logistic-regression.md)
