# Phần 04 — Phân loại và quyết định

Cần xác suất cơ bản; ôn lại bảng đếm nếu chưa chắc mẫu số của precision/recall.

## Các bài nhỏ theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 01 | [Logistic regression: từ điểm số tới lớp](lessons/01-logistic-regression.md) |
| 02 | [Confusion matrix, precision, recall và F1](lessons/02-confusion-matrix.md) |
| 03 | [Mất cân bằng lớp và baseline phân loại](lessons/03-imbalance-and-baselines.md) |
| 04 | [Ngưỡng quyết định khác với chất lượng xếp hạng](lessons/04-thresholds-and-ranking.md) |
| 05 | [Điểm xác suất, hiệu chuẩn và nhiều lớp](lessons/05-probability-and-calibration.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần giải thích. Chỉ học một bài mỗi lượt nếu còn mới; không cần chạy hết các thuật toán cùng lúc.

## Lab đối chiếu và bài tự viết

Chạy từ thư mục chặng sau khi [cài môi trường](../00-setup/README.md):

```bash
python 04-classification/example.py
python check_exercises.py --module 04
```
Trong `exercises.py`, tự viết: `confusion_counts, binary_metrics, apply_threshold`. Đầu vào/đầu ra và trường hợp cần từ chối nằm trong docstring. `solutions.py` để đối chiếu sau khi thử; không phải đánh dấu hoàn thành chỉ vì đáp án chạy đúng.

## Mốc đủ để áp dụng

Tính confusion matrix, chọn/kiểm tra threshold đúng tập và phân biệt ranking/calibration.

Thử lại với bộ số khác và giải thích một trường hợp không phù hợp. Bộ kiểm tra code không chấm thay các câu hỏi lý thuyết hoặc việc chọn giả định.

[Bài luyện theo mã](../WORKBOOK.md) · [Đáp án riêng](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md)

[Phần tiếp](../05-model-families/README.md)

[Mục lục chặng](../README.md)
