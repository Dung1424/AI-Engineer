# Bài 05.05 — SVM: ranh giới và khoảng cách biên

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Nếu có nhiều đường thẳng cùng phân tách được 2 nhóm điểm, **Support Vector Machine (SVM)** chọn đường thẳng nằm **giữa khoảng trống rộng nhất có thể** (**Maximum Margin**) — nhờ biên an toàn rộng nên điểm mới hơi nhiễu cũng ít bị đẩy sang nhầm phía!

- **Support Vectors (Vector tựa):** Chính là vài điểm nằm sát đường biên nhất quyết định vị trí vách ngăn.
- **Kernel Trick (`kernel="rbf"`):** Khi 2 nhóm xoắn vào nhau không cắt được bằng đường thẳng, kernel RBF tự uốn ranh giới thành đường cong bao bọc nhóm điểm một cách mượt mà.
- **Khi nào dùng SVM?** Rất mạnh trên tập dữ liệu cỡ nhỏ đến trung bình có **nhiều chiều đặc trưng** (như TF-IDF văn bản, vector đặc trưng ảnh/âm thanh).

## 2. Quyết định Score (`decision_function`) ≠ Xác suất (`probability`)

Một điểm cực dễ nhầm ở SVM:
- `decision_function(X)` trả về **khoảng cách có dấu tới vách ngăn** (`-∞ .. +∞`, ví dụ `-2.0` hoặc `+3.5`), **KHÔNG phải xác suất `[0, 1]`**!
- Muốn có xác suất trên API phải bật hiệu chuẩn (`CalibratedClassifierCV` hoặc `SVC(probability=True)`), tuyệt đối không nhét thẳng số `-2` vào trường `predicted_probability`!

## 3. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

X = np.array([[1, 2], [2, 1], [1.5, 1.5], [7, 8], [8, 7], [7.5, 7.5]], dtype=float)
y = np.array([0, 0, 0, 1, 1, 1])

# Bắt buộc đặt StandardScaler trong Pipeline vì SVM tính khoảng cách biên!
svm = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.0)).fit(X, y)
print("Decision score (KHÔNG phải xác suất!):", np.round(svm.decision_function([[2.0, 2.0], [7.0, 7.0]]), 3))
print("Nhãn dự đoán:", svm.predict([[2.0, 2.0], [7.0, 7.0]]).tolist())
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Fit `StandardScaler` ngoài Pipeline rồi mới CV SVM:** Gây rò rỉ dữ liệu giữa các fold; vì biên SVM phụ thuộc trực tiếp vào thang đo nên luôn gói `StandardScaler` chung một `Pipeline`.
- **Dùng `SVC(kernel="rbf")` cho hàng trăm nghìn dòng:** Độ phức tạp tăng nhanh theo số mẫu; với bảng rất lớn hãy chuyển sang `LinearSVC`, `LogisticRegression` hoặc `HistGradientBoosting`.

## Tự làm

**05.05A.** SVM trả `decision score = −2`. Có nên trả trực tiếp nó trong trường `predicted_probability` không?

**05.05B.** Vì sao cần đặt `scaler` bên trong pipeline khi CV SVM?

> **Mẹo kiểm nhanh:** Câu A: xác suất bắt buộc nằm trong `[0, 1]` nên `-2` là không hợp lệ; câu B: ngăn rò rỉ `mean/std` của fold validation vào fold train.

[Lời giải: tìm mã 05.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Hiểu trực giác tối đa hóa biên (Margin) của SVM, phân biệt rõ `decision_function` với xác suất và luôn đi kèm `StandardScaler` trong Pipeline.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/04-nearest-neighbors.md) · [Bài tiếp](../../05-model-families/lessons/06-naive-bayes.md)
