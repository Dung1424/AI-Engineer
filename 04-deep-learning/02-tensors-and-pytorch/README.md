# Phần 02 — Tensor và PyTorch

Hiểu neuron, layer, input/output; cài môi trường trước khi chạy lab.

## Học theo các bài nhỏ

| Bài | Nội dung |
| --- | --- |
| 02.01 | [Tensor: đọc shape, dtype và device](lessons/01-shape-dtype-device.md) |
| 02.02 | [Indexing, reshape và broadcasting](lessons/02-indexing-reshape-broadcast.md) |
| 02.03 | [Nhân ma trận và nn.Linear](lessons/03-matmul-and-linear.md) |
| 02.04 | [nn.Module và forward của một mạng](lessons/04-module-and-batches.md) |
| 02.05 | [Dataset, DataLoader và mini-batch](lessons/05-dataset-and-dataloader.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần hiểu. Không cần chạy tất cả code trước khi đọc bài đầu.

## Lab và bài tự viết

Sau khi [cài môi trường](../00-setup/README.md), từ thư mục chặng chạy:

```bash
python 02-tensors-and-pytorch/example.py
python check_exercises.py --module 02
```

`example.py` là lab chạy để đối chiếu. `exercises.py` chứa hàm cần tự viết theo docstring; `solutions.py` là đáp án riêng. Checker kiểm tra code, không chấm thay các câu giải thích.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
