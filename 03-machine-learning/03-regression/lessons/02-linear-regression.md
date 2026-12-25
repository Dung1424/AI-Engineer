# Bài 03.02 — Hồi quy tuyến tính: hệ số được tìm như thế nào

> **Kéo thanh trượt `w`, `b` và bấm “Tự tìm w, b tối ưu” ở khung Mô phỏng phía trên** để nhìn các đoạn sai số màu cam (residual) co ngắn hết cỡ!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

**Hồi quy tuyến tính (Linear Regression)** đi tìm một đường thẳng $\hat{y} = wx + b$ sao cho **tổng bình phương sai số (MSE)** trên tập Train là nhỏ nhất (phương pháp bình phương tối thiểu **OLS**):

- **Ý nghĩa trực quan của hệ số:** Với $\hat{y} = 2x + 5$, khi $x$ tăng thêm **`1` đơn vị** (ví dụ từ `3` lên `4`), dự đoán tăng đúng **`+2` đơn vị** (từ `11` lên `13`).
- **Residual vs Error:**
  - `residual = y_thật - y_đoán`
  - `error = y_đoán - y_thật`
  - Hai đại lượng ngược dấu nhau (`-3` vs `+3`), nên khi bình phương lên `(-3)² = (+3)² = 9` → **cho cùng một giá trị MSE 100%!**

## 2. Hai cách máy tính tìm ra `(w, b)`

| Cách tìm | Khi nào dùng? | Trong `scikit-learn` |
| --- | --- | --- |
| **Nghiệm đóng (Closed-form OLS)** | Bảng vừa phải (hàng nghìn → trăm nghìn dòng, ít cột) — ra nghiệm chính xác ngay lập tức | `LinearRegression` |
| **Lặp từng bước (Gradient Descent / SGD)** | Dữ liệu rất lớn hàng triệu dòng hoặc mạng Neural không có công thức nghiệm đóng | `SGDRegressor` / PyTorch |

## 3. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.linear_model import LinearRegression

X = np.array([[1.0], [2.0], [3.0], [4.0]])
y = np.array([7.1, 8.9, 11.2, 12.8])

model = LinearRegression().fit(X, y)
pred = model.predict(X)
residual = y - pred
error = pred - y

print(f"w = {model.coef_[0]:.3f}, b = {model.intercept_:.3f}")
print("MSE từ residual:", round(float(np.mean(residual ** 2)), 4),
      "| MSE từ error:", round(float(np.mean(error ** 2)), 4))
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Bị 1 điểm ngoại lệ (Outlier) kéo nghiêng cả đường thẳng:** Hãy bấm **“+ Thêm điểm ngoại lệ”** rồi bấm **“Tự tìm w, b tối ưu”** ở khung Mô phỏng phía trên để thấy MSE bình phương lỗi lớn làm đường thẳng bị kéo lệch rõ rệt!

## Tự làm

**03.02A.** Với `w=2, b=5`, `x` tăng từ `3` lên `4` làm dự đoán thay đổi bao nhiêu?

**03.02B.** `Residual = thật − dự đoán` và `error = dự đoán − thật` có cho `MSE` khác nhau không?

> **Mẹo kiểm nhanh:** Câu A chỉ cần nhìn ngay độ dốc `w = 2`; câu B nhớ $(-e)^2 = e^2$.

[Lời giải: tìm mã 03.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải thích được ý nghĩa độ dốc `w`, mức nền `b`, residual và biết khi nào OLS bị ảnh hưởng bởi điểm ngoại lệ.

[Mục lục phần](../README.md) · [Bài trước](../../03-regression/lessons/01-baselines.md) · [Bài tiếp](../../03-regression/lessons/03-multiple-features-and-residuals.md)
