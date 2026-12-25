# Bài 01.05 — Model đầu tiên với scikit-learn: đọc từng dòng

## 1. Hiểu nhanh: 6 dòng code của mô hình ML đầu tiên

Đây là bộ khung tối giản nhất của một mô hình `scikit-learn` — mọi dự án lớn sau này (kể cả **Repo 09**) đều mở rộng từ đúng 4 bước này:

```mermaid
flowchart LR
    A["1. Chuẩn bị X (2D) & y (1D)"] --> B["2. Khởi tạo estimator"]
    B --> C["3. model.fit(X, y)"]
    C --> D["4. model.predict(X_new)"]
```

![Ba điểm dùng để fit, dự đoán mới và một ví dụ đo lỗi](../../figures/regression-and-errors.png)

## 2. Chạy thử ngay và đọc ý nghĩa từng dòng

Bấm **Chạy thử** để thấy 3 điểm `[(1,3), (2,5), (3,7)]` được `LinearRegression` tự tìm ra đúng `coef_ = 2.0`, `intercept_ = 1.0`:

```python
import numpy as np
from sklearn.linear_model import LinearRegression

# X bắt buộc là mảng 2 chiều (số_mẫu, số_đặc_trưng) -> (3, 1)
X_train = np.array([[1.0], [2.0], [3.0]])
y_train = np.array([3.0, 5.0, 7.0])

model = LinearRegression()
model.fit(X_train, y_train)

pred = model.predict(np.array([[4.0], [5.0]]))
print(f"Đã học: w = {model.coef_[0]:.2f}, b = {model.intercept_:.2f}")
print("Dự đoán cho x=4 và x=5:", np.round(pred, 2))
```

## 3. Vì sao `fit` khớp 100% trên 3 điểm CHƯA đủ đưa ra sản phẩm?

Khớp hoàn hảo trên 3 điểm train chỉ mới chứng minh **code chạy không lỗi**, hoàn toàn chưa chứng minh model dùng được ngoài đời thật vì bạn còn thiếu ít nhất 4 bước:
1. **Chia tập đánh giá độc lập** (Validation & Test) xem model đoán dữ liệu *chưa từng nhìn thấy* ra sao.
2. **So với Baseline đơn giản** (ví dụ đoán trung bình hoặc giờ liền trước).
3. **Kiểm tra dữ liệu thiếu, ngoại lệ và đơn vị đầu vào** qua `Pipeline`.
4. **Đóng gói artifact + kiểm thử API** đảm bảo đầu vào thực tế không làm sập dịch vụ.

## 4. Cạm bẫy hay gặp khi mới dùng `scikit-learn`

- **Truyền `X = [1, 2, 3]` (1D) vào `model.fit`:** `scikit-learn` sẽ báo ngay `ValueError: Expected 2D array, got 1D array instead`. Phải viết `[[1], [2], [3]]` hoặc `x.reshape(-1, 1)`.

## Tự làm

**01.05A.** Vì sao `[[1],[2],[3]]` phù hợp `X` một đặc trưng hơn `[1,2,3]` trong ví dụ estimator này?

**01.05B.** Nếu train khớp cả ba mẫu, đã đủ đưa dự báo vào sản phẩm chưa? Cần làm gì tiếp?

> **Mẹo kiểm nhanh:** Câu A nhắc tới quy ước 2D `(số_mẫu, số_đặc_trưng)` của `scikit-learn`; câu B kể ra ít nhất 3 bước kiểm chứng ở Mục 3.

[Lời giải: tìm mã 01.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc hiểu từng dòng `fit`/`predict`, nhớ quy ước shape 2D của `X` và không bao giờ nhầm "train lỗi bằng 0" với "sẵn sàng lên production".

[Mục lục phần](../README.md) · [Bài trước](../../01-foundations/lessons/04-fit-predict-and-parameters.md) · [Bài tiếp](../../02-data-and-splitting/lessons/01-task-contract.md)
