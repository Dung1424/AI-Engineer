# Phần 03 — Hồi quy

Cần phép tính trung bình, sai số và quy tắc tuyến tính của chặng toán.

## Các bài nhỏ theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 01 | [Baseline: điểm bắt đầu trước model phức tạp](lessons/01-baselines.md) |
| 02 | [Hồi quy tuyến tính: hệ số được tìm như thế nào](lessons/02-linear-regression.md) |
| 03 | [Nhiều đặc trưng, tương tác và phân tích residual](lessons/03-multiple-features-and-residuals.md) |
| 04 | [Regularization: hạn chế độ linh hoạt của model](lessons/04-regularization.md) |
| 05 | [MAE, RMSE, R² và đọc kết quả theo đơn vị](lessons/05-regression-metrics.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần giải thích. Chỉ học một bài mỗi lượt nếu còn mới; không cần chạy hết các thuật toán cùng lúc.

## Lab đối chiếu và bài tự viết

Chạy từ thư mục chặng sau khi [cài môi trường](../00-setup/README.md):

```bash
python 03-regression/example.py
python check_exercises.py --module 03
```
Trong `exercises.py`, tự viết: `constant_mean, regression_metrics`. Đầu vào/đầu ra và trường hợp cần từ chối nằm trong docstring. `solutions.py` để đối chiếu sau khi thử; không phải đánh dấu hoàn thành chỉ vì đáp án chạy đúng.

## Mốc đủ để áp dụng

Có baseline, model và cách đọc MAE/RMSE/R² cùng residual.

Thử lại với bộ số khác và giải thích một trường hợp không phù hợp. Bộ kiểm tra code không chấm thay các câu hỏi lý thuyết hoặc việc chọn giả định.

[Bài luyện theo mã](../WORKBOOK.md) · [Đáp án riêng](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md)

[Phần tiếp](../04-classification/README.md)

[Mục lục chặng](../README.md)
