# Phần 05 — Ảnh và CNN

Đọc shape, viết loop và biết cách chọn checkpoint.

## Học theo các bài nhỏ

| Bài | Nội dung |
| --- | --- |
| 05.01 | [Ảnh trở thành tensor như thế nào](lessons/01-image-to-tensor.md) |
| 05.02 | [Convolution: một bộ lọc trượt dùng chung trọng số](lessons/02-convolution-by-hand.md) |
| 05.03 | [Padding, stride và pooling đổi shape ra sao](lessons/03-padding-stride-and-pooling.md) |
| 05.04 | [Ghép CNN hoàn chỉnh và đọc logits](lessons/04-build-a-small-cnn.md) |
| 05.05 | [Augmentation hợp lệ và cách chia dữ liệu ảnh](lessons/05-augmentation-and-image-splits.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần hiểu. Không cần chạy tất cả code trước khi đọc bài đầu.

## Lab và bài tự viết

Sau khi [cài môi trường](../00-setup/README.md), từ thư mục chặng chạy:

```bash
python 05-images-and-cnn/example.py
python check_exercises.py --module 05
```

`example.py` là lab chạy để đối chiếu. `exercises.py` chứa hàm cần tự viết theo docstring; `solutions.py` là đáp án riêng. Checker kiểm tra code, không chấm thay các câu giải thích.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
