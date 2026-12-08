# Phần 06 — Đánh giá, lựa chọn và phân tích lỗi

Cần baseline và metric phù hợp. Đây là phần lõi trước project, không bỏ qua để chạy API sớm.

## Các bài nhỏ theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 01 | [Underfit, overfit và khoảng cách train/validation](lessons/01-underfit-and-overfit.md) |
| 02 | [Cross-validation và pipeline trong từng fold](lessons/02-cross-validation.md) |
| 03 | [Grid search, metric lựa chọn và đọc kết quả](lessons/03-hyperparameter-search.md) |
| 04 | [Feature engineering và permutation importance](lessons/04-feature-inspection.md) |
| 05 | [Phân tích lỗi, lát cắt và cách cải thiện có bằng chứng](lessons/05-error-analysis.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần giải thích. Chỉ học một bài mỗi lượt nếu còn mới; không cần chạy hết các thuật toán cùng lúc.

## Lab đối chiếu và bài tự viết

Chạy từ thư mục chặng sau khi [cài môi trường](../00-setup/README.md):

```bash
python 06-validation-and-tuning/example.py
python check_exercises.py --module 06
```
Trong `exercises.py`, tự viết: `choose_threshold`. Đầu vào/đầu ra và trường hợp cần từ chối nằm trong docstring. `solutions.py` để đối chiếu sau khi thử; không phải đánh dấu hoàn thành chỉ vì đáp án chạy đúng.

## Mốc đủ để áp dụng

So cấu hình bằng CV đúng pipeline, giữ test riêng và đặt giả thuyết cải thiện từ lỗi.

Thử lại với bộ số khác và giải thích một trường hợp không phù hợp. Bộ kiểm tra code không chấm thay các câu hỏi lý thuyết hoặc việc chọn giả định.

[Bài luyện theo mã](../WORKBOOK.md) · [Đáp án riêng](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md)

[Phần tiếp](../07-unsupervised-learning/README.md)

[Mục lục chặng](../README.md)
