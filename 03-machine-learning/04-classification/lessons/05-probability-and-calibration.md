# Bài 04.05 — Điểm xác suất, hiệu chuẩn và nhiều lớp

## 1. Hiểu nhanh: Xếp hạng giỏi ≠ Xác suất trung thực (Calibration)

Nhiều người cứ thấy `predict_proba` trả `0.90` là tin ngay *"chắc chắn 90% đúng"*. Thực tế không hẳn vậy!

- **Xếp hạng tốt (AUC cao):** Model xếp mẫu rủi ro cao lên trên mẫu rủi ro thấp rất giỏi.
- **Hiệu chuẩn tốt (Well-Calibrated):** Trong nhóm 100 mẫu mà model cùng báo `score ≈ 0.90`, có **đúng khoảng 90 mẫu là dương thật** (nếu chỉ có 60 mẫu dương thật nghĩa là model đang **quá tự tin — poorly calibrated**, rất hay gặp ở Naive Bayes và mạng Neural sâu!).
- **Khi nào cần hiệu chuẩn (`CalibratedClassifierCV`)?** Khi bạn dùng xác suất nhân trực tiếp với **tiền rủi ro** (bảo hiểm, tín dụng, dự báo giá trị kỳ vọng) — còn nếu chỉ lấy Top-50 ticket ưu tiên mỗi ngày thì xếp hạng (AUC/AP) đã đủ.

## 2. Phân loại nhiều lớp (Multiclass) & Bảo toàn `classes_` lên API

Với bài toán 3 lớp (ví dụ `["low", "medium", "high"]`) hay 8 cảm xúc khuôn mặt ở **Repo 12**:
- Model xuất ra vector xác suất tổng bằng `1.0` (nhờ **Softmax** học ở Chặng 2!).
- Phải luôn lưu danh sách **`classes_`** đi kèm artifact để API ánh xạ chính xác vị trí `0, 1, 2` sang đúng tên nhãn tiếng Việt/Anh.

## 3. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.metrics import brier_score_loss
from sklearn.linear_model import LogisticRegression

# So sánh Brier Score (càng gần 0 xác suất càng trung thực)
y_true = np.array([1, 1, 1, 0, 0, 1, 0, 0])
well_cal = np.array([0.80, 0.75, 0.70, 0.25, 0.20, 0.85, 0.15, 0.10])
over_conf = np.array([0.99, 0.99, 0.98, 0.85, 0.02, 0.99, 0.01, 0.01])

print(f"Brier score (hiệu chuẩn tốt) : {brier_score_loss(y_true, well_cal):.4f}")
print(f"Brier score (quá tự tin)     : {brier_score_loss(y_true, over_conf):.4f}")

# Multiclass: luôn gắn kết quả với model.classes_
X = np.array([[1], [2], [5], [6], [9], [10]], dtype=float)
y = np.array(["low", "low", "medium", "medium", "high", "high"])
clf = LogisticRegression().fit(X, y)
probs = clf.predict_proba([[5.5]])[0]
print("Mapping an toàn lên API:", {cls: round(float(p), 3) for cls, p in zip(clf.classes_, probs)})
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Chỉ nhìn AUC cao rồi kết luận xác suất đã chuẩn:** AUC không đổi nếu bạn nhân đôi hoặc bóp méo toàn bộ xác suất theo chiều tăng dần — phải kiểm thêm **Calibration curve / Brier score**.
- **Gán cứng `0 = low, 1 = medium, 2 = high` ở API:** `sklearn` sắp theo bảng chữ cái thành `['high', 'low', 'medium']` — gán cứng sẽ trả ngược 100% nhãn!

## Tự làm

**04.05A.** Model có `AUC` cao nhưng các score `0.9` chỉ có khoảng `0.6` dương trong nhóm tương ứng. Có thể nói *ranking* và *calibration* đều tốt không?

**04.05B.** Một model ba lớp trả ba xác suất. Vì sao phải giữ ánh xạ `classes_` khi đưa vào API?

> **Mẹo kiểm nhanh:** Câu A: Ranking tốt (AUC cao) nhưng Calibration kém (quá tự tin `0.9` so với `0.6` thật); câu B đối chiếu output thứ tự chữ cái của khối Python trên (`['high', 'low', 'medium']`).

[Lời giải: tìm mã 04.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt rõ Ranking vs Calibration, biết dùng Brier score và luôn lưu/đọc đúng `classes_` khi phục vụ model nhiều lớp qua API.

[Mục lục phần](../README.md) · [Bài trước](../../04-classification/lessons/04-thresholds-and-ranking.md) · [Bài tiếp](../../05-model-families/lessons/01-decision-trees.md)
