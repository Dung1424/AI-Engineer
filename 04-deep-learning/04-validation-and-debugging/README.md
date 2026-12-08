# Phần 04 — Đánh giá và debug

Theo được một step và một epoch, hiểu validation/test.

## Học theo các bài nhỏ

| Bài | Nội dung |
| --- | --- |
| 04.01 | [train, eval và no_grad là những công tắc khác nhau](lessons/01-train-eval-and-inference.md) |
| 04.02 | [Chọn checkpoint bằng validation, giữ test cho cuối](lessons/02-metrics-and-checkpoints.md) |
| 04.03 | [Debug bằng một batch rất nhỏ](lessons/03-debug-with-one-batch.md) |
| 04.04 | [Overfit, dropout, weight decay và learning rate](lessons/04-regularization-and-learning-rate.md) |
| 04.05 | [CPU, MPS, bộ nhớ và tái lập kết quả](lessons/05-device-memory-and-reproducibility.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần hiểu. Không cần chạy tất cả code trước khi đọc bài đầu.

## Lab và bài tự viết

Sau khi [cài môi trường](../00-setup/README.md), từ thư mục chặng chạy:

```bash
python 04-validation-and-debugging/example.py
python check_exercises.py --module 04
```

`example.py` là lab chạy để đối chiếu. `exercises.py` chứa hàm cần tự viết theo docstring; `solutions.py` là đáp án riêng. Checker kiểm tra code, không chấm thay các câu giải thích.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
