# Bài 04.04 — Ngưỡng quyết định khác với chất lượng xếp hạng

> **Kéo thanh trượt `Threshold` ở khung Mô phỏng phía trên** từ `0.10` đến `0.90`: bạn sẽ thấy **model không hề train lại**, nhưng `TP/FP/FN/TN` và `F1` thay đổi liên tục!

## 1. Hiểu nhanh: Tách điểm xếp hạng (Score) khỏi Ngưỡng hành động (Threshold)

Xét cùng 1 model đã trả ra 4 điểm số `scores = [0.9, 0.7, 0.4, 0.2]` cho 4 mẫu có nhãn thật `y_true = [1, 0, 1, 0]`:

![Giữ nguyên bốn score, thay ngưỡng để thấy quyết định và F1 đổi](../../figures/threshold-decisions.png)

| Ngưỡng (`threshold`) | Nhãn dự đoán (`score ≥ t`) | `TP / FP / FN / TN` | Precision | Recall | F1 |
| :---: | --- | :---: | ---: | ---: | ---: |
| **`0.5`** | `[1, 1, 0, 0]` | `1 / 1 / 1 / 1` | `0.500` | `0.500` | `0.500` |
| **`0.3`** | `[1, 1, 1, 0]` | `2 / 1 / 0 / 1` | `0.667` | **`1.000`** | **`0.800`** |
| **`0.1`** | `[1, 1, 1, 1]` | `2 / 2 / 0 / 0` | `0.500` | `1.000` | `0.667` |

## 2. Chỉ số xếp hạng (Không phụ thuộc 1 ngưỡng duy nhất)

Trước khi chốt 1 ngưỡng cụ thể, ta đánh giá **khả năng xếp mẫu dương lên trên mẫu âm** của model bằng 2 thước đo:
- **ROC-AUC:** Xác suất một mẫu dương ngẫu nhiên có score cao hơn một mẫu âm ngẫu nhiên (`0.5` = đoán mò, `1.0` = xếp hoàn hảo). Trong ví dụ trên có 4 cặp dương–âm, dương thắng 3 cặp → **`AUC = 0.75`**.
- **Average Precision (PR-AUC):** Phù hợp hơn ROC-AUC khi **lớp dương rất hiếm**, vì tập trung thẳng vào Precision và Recall của lớp dương (`AP = 5/6 ≈ 0.833` ở ví dụ trên).

## 3. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, average_precision_score

y_true = np.array([1, 0, 1, 0])
scores = np.array([0.9, 0.7, 0.4, 0.2])

print(f"Ranking metrics -> ROC-AUC = {roc_auc_score(y_true, scores):.3f} | AP = {average_precision_score(y_true, scores):.4f}")
for t in [0.5, 0.3, 0.1]:
    pred = (scores >= t).astype(int)
    print(f"t={t} -> pred={pred.tolist()} | P={precision_score(y_true, pred):.3f}, R={recall_score(y_true, pred):.3f}, F1={f1_score(y_true, pred):.3f}")
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Thử 100 ngưỡng trên tập Test rồi báo F1 cao nhất trên chính Test:** Đó là **rò rỉ lựa chọn**! Ngưỡng bắt buộc phải chọn trên **Validation**, rồi giữ cứng ngưỡng đó khi chấm trên **Test**.
- **Nhầm lẫn "hạ ngưỡng thì Precision luôn giảm":** Recall chắc chắn không giảm khi hạ ngưỡng, nhưng Precision có thể tăng lên nếu mẫu mới vượt ngưỡng là mẫu dương thật (nhìn dòng `0.5 → 0.3` ở bảng trên: Precision tăng từ `0.500` lên `0.667`!).

## Tự làm

**04.04A.** Với ví dụ trên, `threshold=0.1` cho `precision/recall/F1` bao nhiêu?

**04.04B.** Có nên thử `100` threshold trên test rồi báo threshold tốt nhất trên chính test không?

> **Mẹo kiểm nhanh:** Câu A đối chiếu dòng cuối bảng Mục 1 (hoặc bấm **Chạy thử** khối Python); câu B nhớ tập Test chỉ dùng 1 lần sau khi đã chốt ngưỡng trên Validation.

[Lời giải: tìm mã 04.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Biết tách chất lượng xếp hạng (ROC-AUC / PR-AUC) khỏi quyết định ở một ngưỡng, và luôn tối ưu ngưỡng trên Validation.

[Mục lục phần](../README.md) · [Bài trước](../../04-classification/lessons/03-imbalance-and-baselines.md) · [Bài tiếp](../../04-classification/lessons/05-probability-and-calibration.md)
