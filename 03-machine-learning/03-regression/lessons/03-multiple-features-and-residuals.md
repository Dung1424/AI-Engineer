# Bài 03.03 — Nhiều đặc trưng, tương tác và phân tích residual

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Ngoài đời thực, kết quả hiếm khi chỉ phụ thuộc vào 1 yếu tố. **Hồi quy đa biến** ghép nhiều đặc trưng bằng chính phép **Dot Product** bạn học ở Chặng 2:

$$
\hat{y} = w_1 x_1 + w_2 x_2 + \dots + w_d x_d + b = X \cdot w + b
$$

- **Ý nghĩa hệ số $w_j$:** Khi giữ nguyên các cột khác, tăng $x_j$ thêm `1` đơn vị làm dự đoán đổi $w_j$.
- **Soi Residual để biết cần cải thiện gì tiếp theo:** Thay vì chỉ nhìn mỗi 1 con số MSE, hãy vẽ/đọc các mẫu có `|residual|` lớn nhất!
  - Nếu residual **dương ở hai đầu, âm ở giữa** → quan hệ thật là **đường cong** (cần thêm đặc trưng bậc 2 $x^2$ hoặc chuyển sang mô hình cây).
  - Nếu residual toàn bị sai lớn vào cuối tuần → còn thiếu đặc trưng **`is_weekend`**!

## 2. Tính tay từng bước

Với `X = [3, 2]`, `weights = [2, 4]`, `bias = 1`, giá trị thật `y = 17`:
- Dự đoán: `ŷ = 3×2 + 2×4 + 1 = 6 + 8 + 1 = 15`.
- Residual (`thật - đoán`): `17 - 15 = +2` (mô hình dự báo thiếu `2` đơn vị).

## 3. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.linear_model import LinearRegression

# 2 đặc trưng: [số_bàn, số_đơn_giao]
X_train = np.array([[1, 0], [2, 1], [3, 2], [4, 1], [5, 3]], dtype=float)
y_train = np.array([3.0, 9.0, 15.0, 13.0, 23.0])

model = LinearRegression().fit(X_train, y_train)
pred = model.predict(np.array([[3.0, 2.0]]))[0]
print("Trọng số học được:", np.round(model.coef_, 2), "| bias:", round(float(model.intercept_), 2))
print(f"Với X=[3,2], y=17 -> dự đoán={pred:.2f} | residual={17 - pred:+.2f}")
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Cứ thêm cột thấy lỗi Train giảm là giữ lại:** Thêm bất kỳ cột nhiễu ngẫu nhiên nào cũng gần như luôn làm lỗi **Train giảm nhẹ**, nhưng nếu **lỗi Validation tăng lên** thì cột đó đang gây **Overfit** — phải loại bỏ ngay!
- **Đa cộng tuyến làm đổi dấu hệ số:** Khi 2 cột đặc trưng tương quan quá mạnh với nhau, hệ số từng cột có thể nhảy dấu lung tung dù dự đoán tổng vẫn ổn.

## Tự làm

**03.03A.** Với `X=[3,2]`, `weights=[2,4]`, `bias=1`, dự đoán và residual khi `y=17` bằng bao nhiêu?

**03.03B.** Model thêm một cột giảm lỗi train nhưng tăng lỗi validation. Có đủ cơ sở giữ cột vì train tốt hơn không?

> **Mẹo kiểm nhanh:** Câu A đã tính chi tiết từng phép nhân ở Mục 2; câu B luôn quyết định dựa trên **Validation**, tuyệt đối không dựa trên Train.

[Lời giải: tìm mã 03.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính nhanh dự đoán nhiều biến, dùng phân tích residual để tìm tín hiệu còn thiếu và chỉ giữ đặc trưng mới khi nó cải thiện Validation.

[Mục lục phần](../README.md) · [Bài trước](../../03-regression/lessons/02-linear-regression.md) · [Bài tiếp](../../03-regression/lessons/04-regularization.md)
