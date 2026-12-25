# Bài 05.03 — Boosting: các model sau sửa phần model trước còn thiếu

## 1. Hiểu nhanh: Random Forest (Song song) vs Gradient Boosting (Nối tiếp)

Nếu Random Forest là 100 cây **đứng song song rồi lấy trung bình**, thì **Gradient Boosting** (như `HistGradientBoosting`, `XGBoost`, `LightGBM`) xây các cây **nối tiếp từng bước — mỗi cây mới học đúng phần sai sót (residual/gradient) mà các cây trước còn bỏ lại!**

```mermaid
flowchart LR
    F0["Dự đoán gốc: mean = [5, 5] (MSE=4)"] --> R1["Residual = thật [3,7] − đoán [5,5] = [-2, +2]"]
    R1 --> T1["Cây 1 học residual → cộng η × [-2, +2]"]
    T1 --> F1["Với η=0.5 → đoán mới [4, 6] (MSE tụt còn 1.0!)"]
```

- **Ông vua của dữ liệu bảng (Tabular ML):** Trong **Repo 09**, `HistGradientBoostingRegressor` thường thắng thuyết phục trên dữ liệu bảng có quan hệ phi tuyến phức tạp.

## 2. Tính tay 1 bước Boosting hồi quy

Cho mục tiêu thật `y = [3, 7]`, dự đoán gốc bằng trung bình `[5, 5]` (`MSE = 4.0`), residual = `[-2, +2]`:
- Với `learning_rate = 0.5`: dự đoán mới = `[5, 5] + 0.5 × [-2, +2] = [4, 6]` → `MSE` tụt từ `4.0` xuống **`1.0`**.
- Với `learning_rate = 1.0` (nếu cây học khít residual): dự đoán mới = `[5, 5] + 1.0 × [-2, +2] = [3, 7]` → `MSE = 0.0` (trên Train — nhưng ngoài đời đặt `lr = 1.0` rất dễ overfit nhiễu!).

## 3. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error

rng = np.random.default_rng(42)
X = rng.uniform(0, 6, size=(200, 1))
y = np.sin(X[:, 0]) * 5 + 10 + rng.normal(0, 0.3, size=200)  # Dữ liệu cong phi tuyến!

model = HistGradientBoostingRegressor(max_iter=80, learning_rate=0.1, max_depth=4, random_state=42)
model.fit(X[:150], y[:150])
pred = model.predict(X[150:])
print("HistGradientBoosting MAE trên đường cong sin(x):", round(float(mean_absolute_error(y[150:], pred)), 3))
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Tưởng Boosting phân loại cộng thẳng residual vào xác suất `p`:** Sai! Nếu cộng thẳng vào xác suất rất dễ vượt ra ngoài `[0, 1]`. Trong phân loại, Gradient Boosting cộng cập nhật vào **không gian log-odds (logit `z`)** rồi mới đưa qua hàm **Sigmoid/Softmax** để giữ xác suất luôn hợp lệ trong `(0, 1)`.
- **Đặt `learning_rate` quá cao kèm quá nhiều cây (`max_iter` lớn):** Dễ học vẹt nhiễu Train — thực tế thường dùng `learning_rate` nhỏ (`0.03–0.1`) kết hợp **Early Stopping** theo Validation.

## Tự làm

**05.03A.** Trong ví dụ residual trên, `learning_rate=1` cho dự đoán và `MSE` bao nhiêu nếu cây học đúng residual?

**05.03B.** Vì sao không nói mọi bước boosting classification chỉ cộng trực tiếp residual vào `probability`?

> **Mẹo kiểm nhanh:** Câu A nhìn ngay gạch đầu dòng thứ 2 ở Mục 2 (`[3, 7]` và `MSE = 0`); câu B nhắc tới không gian **logit (log-odds)** + Sigmoid để không tràn khỏi `[0, 1]`.

[Lời giải: tìm mã 05.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt rạch ròi Bagging (Random Forest) vs Boosting (HistGradientBoosting/XGBoost/LightGBM) và hiểu vai trò của `learning_rate` + `max_iter`.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/02-random-forests.md) · [Bài tiếp](../../05-model-families/lessons/04-nearest-neighbors.md)
