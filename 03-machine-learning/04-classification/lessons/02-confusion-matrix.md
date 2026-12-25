# Bài 04.02 — Confusion matrix, precision, recall và F1

> **Quan sát 4 ô TP / FP / FN / TN ở khung Mô phỏng phía trên** khi bạn trượt `Threshold` — chỉ mất 10 giây là nhớ vĩnh viễn vị trí từng ô và công thức Precision / Recall / F1!

## 1. Hiểu nhanh: Bảng 4 ô tiêu chuẩn của `scikit-learn`

Với quy ước chuẩn của `sklearn.metrics.confusion_matrix(y_true, y_pred, labels=[0, 1])` (**Hàng = Nhãn thật**, **Cột = Dự đoán**):

| | Dự đoán `0` (Âm) | Dự đoán `1` (Dương) |
| --- | :---: | :---: |
| **Thật `0` (Âm)** | **TN** *(Đúng âm)* | **FP** *(Báo nhầm / False Alarm)* |
| **Thật `1` (Dương)** | **FN** *(Bỏ sót / Miss)* | **TP** *(Bắt đúng dương)* |

Từ 4 ô này, mọi chỉ số phân loại đều suy ra trong 1 dòng:

| Chỉ số | Công thức | Câu hỏi thực tế nó trả lời |
| --- | --- | --- |
| **Accuracy** | $\frac{TP + TN}{TP + TN + FP + FN}$ | Tổng thể đoán đúng bao nhiêu % *(dễ lừa khi lớp hiếm!)* |
| **Precision** | $\frac{TP}{TP + FP}$ | Trong các ca AI **báo chuông**, có bao nhiêu % là **thật**? |
| **Recall** | $\frac{TP}{TP + FN}$ | Trong các ca **thật**, AI **bắt được** bao nhiêu % (không bỏ sót)? |
| **F1-score** | $\frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$ | Trung bình điều hòa — chỉ cao khi **cả Precision lẫn Recall đều cao** |

## 2. Chạy thử ngay bằng Python

```python
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score, accuracy_score

# Tạo đúng bộ mẫu có TP=8, FP=2, FN=4, TN=6
y_true = [1]*8 + [0]*2 + [1]*4 + [0]*6
y_pred = [1]*8 + [1]*2 + [0]*4 + [0]*6

cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
print("Confusion Matrix (hàng=thật [0,1], cột=đoán [0,1]):\n", cm)
print(f"Accuracy  = {accuracy_score(y_true, y_pred):.3f}")
print(f"Precision = {precision_score(y_true, y_pred):.3f}")
print(f"Recall    = {recall_score(y_true, y_pred):.3f}")
print(f"F1-score  = {f1_score(y_true, y_pred):.3f}")
```

## 3. Cạm bẫy hay gặp ngoài thực tế

- **Đọc ngược hàng và cột của Confusion Matrix:** Nhiều bài báo dùng hàng = Dự đoán, còn `scikit-learn` dùng **hàng = Thật, cột = Dự đoán**. Với `[[6, 2], [4, 8]]` theo thứ tự `[0, 1]`, **`FN = 4`** nằm ở **hàng dưới, cột trái** (hàng `1` thật, cột `0` đoán).
- **Không chọn ưu tiên theo chi phí nghiệp vụ:** Phát hiện **té ngã người già (Repo 12)** hay **ung thư** sợ nhất **FN (bỏ sót)** → ưu tiên **Recall**; lọc **khóa tài khoản khách VIP** sợ nhất **FP (khóa nhầm)** → ưu tiên **Precision**.

## Tự làm

**04.02A.** `TP=8, FP=2, FN=4, TN=6`. Tính `precision`, `recall` và `accuracy`.

**04.02B.** Matrix `[[6,2],[4,8]]` theo giao ước hàng thật / cột đoán, thứ tự `[0,1]`, có `FN` ở đâu?

> **Mẹo kiểm nhanh:** Câu A: `Precision = 8/10`, `Recall = 8/12`, `Accuracy = 14/20` (bấm **Chạy thử** khối Python phía trên để đối chiếu ngay!).

[Lời giải: tìm mã 04.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc đúng ngay 4 ô của `confusion_matrix`, tự tính được Precision / Recall / F1 và chọn đúng metric ưu tiên theo chi phí FP vs FN.

[Mục lục phần](../README.md) · [Bài trước](../../04-classification/lessons/01-logistic-regression.md) · [Bài tiếp](../../04-classification/lessons/03-imbalance-and-baselines.md)
