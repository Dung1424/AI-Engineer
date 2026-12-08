# Phần 08 — API, kiểm chứng và bước tiếp

Đã đọc luồng project, checkpoint và preprocessing.

## Học theo các bài nhỏ

| Bài | Nội dung |
| --- | --- |
| 08.01 | [Từ upload ảnh tới kết quả API](lessons/01-upload-api-flow.md) |
| 08.02 | [Giao ước upload và các lỗi có thể thử](lessons/02-input-errors-and-limits.md) |
| 08.03 | [Test để biết các lớp nối đúng với nhau](lessons/03-tests-and-serving-consistency.md) |
| 08.04 | [Tự hoàn thành một vòng Deep Learning](lessons/04-completion-project.md) |
| 08.05 | [Các nhánh DL tiếp theo và đường sang LLM](lessons/05-architecture-map-and-next-stage.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần hiểu. Không cần chạy tất cả code trước khi đọc bài đầu.

## Lab và bài tự viết

Sau khi [cài môi trường](../00-setup/README.md), từ thư mục chặng chạy:

```bash
python 08-serving-and-next-steps/example.py
python check_exercises.py --module 08
```

`example.py` là lab chạy để đối chiếu. `exercises.py` chứa hàm cần tự viết theo docstring; `solutions.py` là đáp án riêng. Checker kiểm tra code, không chấm thay các câu giải thích.

Lệnh API, request và mã lỗi có trong [project/README.md](../project/README.md). Dừng server bằng Ctrl+C sau khi thử.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
