# Bài 04.03 — Mất cân bằng lớp và baseline phân loại

## 1. Hiểu nhanh: Cái bẫy "Accuracy 98% nhưng vô dụng 100%"

Giả sử trong `1.000` giao dịch chỉ có **`20` gian lận (`2%`)** và `980` giao dịch bình thường (`98%`).

Một model "lười biếng" (**Majority Baseline**) không cần học gì cả — **lúc nào cũng đoán `0` (bình thường)**:
- **Accuracy:** `980 / 1000 =` **`98.0%`** (nghe cực ấn tượng nếu chỉ báo Accuracy!).
- **Recall lớp gian lận (`1`):** `0 / 20 =` **`0.0%`** — **bỏ lọt 100% kẻ gian!**

> **Bài học cốt lõi:** Trên dữ liệu lệch lớp (gian lận, sự cố server **Repo 09**, té ngã **Repo 12**), **Accuracy gần như vô nghĩa** — phải luôn so sánh model bằng **Precision, Recall, F1 và PR-AUC (Average Precision)** cùng `DummyClassifier`!

## 2. Các kỹ thuật xử lý lệch lớp đúng chuẩn (không rò rỉ!)

| Kỹ thuật | Cách hoạt động | Lưu ý sống còn |
| --- | --- | --- |
| **`class_weight="balanced"`** | Tăng trọng số phạt khi đoán sai lớp hiếm ngay trong hàm Loss | Rất sạch, dễ dùng trong `LogisticRegression`, `RandomForest`, `SVM` |
| **Chỉnh ngưỡng `Threshold`** | Giữ nguyên model, hạ ngưỡng trên **Validation** (bài 04.04) | Linh hoạt theo ngân sách xử lý từng ngày |
| **Oversampling / SMOTE** | Nhân bản hoặc sinh thêm mẫu lớp hiếm | **CHỈ được làm bên trong Train / từng Fold CV** — làm trước khi chia Train/Test sẽ làm bản sao lọt sang Test! |

## 3. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, recall_score, f1_score

y_true = np.array([1] * 20 + [0] * 980)
X_dummy = np.zeros((1000, 2))

base = DummyClassifier(strategy="most_frequent").fit(X_dummy, y_true)
y_pred = base.predict(X_dummy)

print(f"Majority Baseline -> Accuracy = {accuracy_score(y_true, y_pred):.1%}")
print(f"Majority Baseline -> Recall(1)= {recall_score(y_true, y_pred):.1%} | F1(1) = {f1_score(y_true, y_pred):.3f}")
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Chạy SMOTE / nhân bản lớp hiếm trên toàn bộ tập trước `train_test_split`:** Cùng 1 mẫu gian lận (hoặc điểm nội suy sát cạnh) xuất hiện ở cả Train lẫn Test → điểm Test vọt lên 99% giả tạo!

## Tự làm

**04.03A.** Có `1,000` mẫu, `20` dương. Luôn đoán âm có `accuracy` và `recall` dương bao nhiêu?

**04.03B.** Vì sao nhân bản lớp hiếm trước khi chia `train/test` có thể làm score lạc quan?

> **Mẹo kiểm nhanh:** Câu A nhìn ngay output khối Python trên (`98.0%` và `0.0%`); câu B nhắc tới việc bản sao của mẫu lớp hiếm bị chia vào cả hai phía Train & Test.

[Lời giải: tìm mã 04.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nhận diện ngay bẫy Accuracy trên dữ liệu lệch lớp, luôn dựng `DummyClassifier` trước và chỉ áp xử lý lệch lớp bên trong Train/CV.

[Mục lục phần](../README.md) · [Bài trước](../../04-classification/lessons/02-confusion-matrix.md) · [Bài tiếp](../../04-classification/lessons/04-thresholds-and-ranking.md)
