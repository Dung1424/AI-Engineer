# Phần 08 — Project từ CSV tới API

Học phần 01–04, cây/forest và quy trình ở 06 trước. Project là ví dụ hoàn chỉnh để theo luồng, không điền thay bài tự viết.

## Các bài nhỏ theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 01 | [Project tổng hợp: mỗi lớp chịu trách nhiệm gì](lessons/01-project-architecture.md) |
| 02 | [Chạy train và hiểu chính xác tập nào được dùng](lessons/02-training-command.md) |
| 03 | [Đọc report, lỗi và model card như một người kiểm chứng](lessons/03-reports-and-model-card.md) |
| 04 | [Lưu pipeline, ngưỡng và phiên bản cùng nhau](lessons/04-artifacts-and-reproducibility.md) |
| 05 | [API: từ JSON tới điểm số và nhãn](lessons/05-api-request-flow.md) |
| 06 | [Hoàn thành chặng: tự làm một vòng và giải thích được](lessons/06-completion-and-next-steps.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần giải thích. Chỉ học một bài mỗi lượt nếu còn mới; không cần chạy hết các thuật toán cùng lúc.

## Lab đối chiếu và bài tự viết

Chạy từ thư mục chặng sau khi [cài môi trường](../00-setup/README.md):

```bash
python 08-project-and-api/example.py
python check_exercises.py --module 08
```
Trong `exercises.py`, tự viết: `validate_prediction_response`. Đầu vào/đầu ra và trường hợp cần từ chối nằm trong docstring. `solutions.py` để đối chiếu sau khi thử; không phải đánh dấu hoàn thành chỉ vì đáp án chạy đúng.

## Mốc đủ để áp dụng

Train, đọc report, lưu/nạp pipeline, kiểm tra API và giải thích giới hạn dữ liệu.

Thử lại với bộ số khác và giải thích một trường hợp không phù hợp. Bộ kiểm tra code không chấm thay các câu hỏi lý thuyết hoặc việc chọn giả định.

[Bài luyện theo mã](../WORKBOOK.md) · [Đáp án riêng](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md)

Mở [hướng dẫn project](../project/README.md) để xem cấu trúc, lệnh train/API/test, giao ước dữ liệu và các file đầu ra.

[Chặng tiếp: Deep Learning](../../04-deep-learning/README.md)

[Mục lục chặng](../README.md)
