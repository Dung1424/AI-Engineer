# Phần 07 — Project ảnh hoàn chỉnh

Học phần 01–05 trước; phần transfer là nhánh riêng để đối chiếu.

## Học theo các bài nhỏ

| Bài | Nội dung |
| --- | --- |
| 07.01 | [Project chữ số: định nghĩa đúng việc model làm](lessons/01-task-and-data-contract.md) |
| 07.02 | [Các module và hai luồng train/inference](lessons/02-project-layers.md) |
| 07.03 | [Chạy train rồi đọc đúng các lần cập nhật](lessons/03-run-training.md) |
| 07.04 | [Đọc loss, confusion matrix và từng ảnh sai](lessons/04-read-reports-and-errors.md) |
| 07.05 | [Checkpoint: giữ weights cùng ý nghĩa đầu vào/đầu ra](lessons/05-artifacts-and-reloading.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần hiểu. Không cần chạy tất cả code trước khi đọc bài đầu.

## Lab và bài tự viết

Sau khi [cài môi trường](../00-setup/README.md), từ thư mục chặng chạy:

```bash
python 07-image-project/example.py
python check_exercises.py --module 07
```

`example.py` là lab chạy để đối chiếu. `exercises.py` chứa hàm cần tự viết theo docstring; `solutions.py` là đáp án riêng. Checker kiểm tra code, không chấm thay các câu giải thích.

Xem [project/README.md](../project/README.md) để đọc trách nhiệm các module, train/report và giao ước artifact.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
