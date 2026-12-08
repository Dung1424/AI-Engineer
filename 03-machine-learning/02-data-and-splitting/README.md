# Phần 02 — Dữ liệu và cách chia

Cần phân biệt mẫu, đặc trưng và nhãn. Đây là nền bắt buộc trước khi tin score.

## Các bài nhỏ theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 01 | [Định nghĩa bài toán trước khi chọn thuật toán](lessons/01-task-contract.md) |
| 02 | [Khảo sát CSV và kiểm tra giao ước dữ liệu](lessons/02-exploring-and-validating.md) |
| 03 | [Điền thiếu, mã hóa nhóm và chuẩn hóa trong pipeline](lessons/03-missing-values-and-encoding.md) |
| 04 | [Chia train, validation, test và stratify](lessons/04-train-validation-test.md) |
| 05 | [Rò rỉ dữ liệu, thời gian và nhóm đối tượng](lessons/05-leakage-time-and-groups.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần giải thích. Chỉ học một bài mỗi lượt nếu còn mới; không cần chạy hết các thuật toán cùng lúc.

## Lab đối chiếu và bài tự viết

Chạy từ thư mục chặng sau khi [cài môi trường](../00-setup/README.md):

```bash
python 02-data-and-splitting/example.py
python check_exercises.py --module 02
```
Trong `exercises.py`, tự viết: `split_indices`. Đầu vào/đầu ra và trường hợp cần từ chối nằm trong docstring. `solutions.py` để đối chiếu sau khi thử; không phải đánh dấu hoàn thành chỉ vì đáp án chạy đúng.

## Mốc đủ để áp dụng

Kiểm tra CSV, chia đúng vai trò và đặt preprocessing trong đúng phạm vi train/fold.

Thử lại với bộ số khác và giải thích một trường hợp không phù hợp. Bộ kiểm tra code không chấm thay các câu hỏi lý thuyết hoặc việc chọn giả định.

[Bài luyện theo mã](../WORKBOOK.md) · [Đáp án riêng](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md)

[Phần tiếp](../03-regression/README.md)

[Mục lục chặng](../README.md)
