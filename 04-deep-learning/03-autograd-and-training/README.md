# Phần 03 — Autograd và vòng học

Đọc được tensor/Module; ôn đạo hàm và gradient ở chặng toán khi cần.

## Học theo các bài nhỏ

| Bài | Nội dung |
| --- | --- |
| 03.01 | [Backpropagation: theo đạo hàm qua từng phép tính](lessons/01-chain-rule-by-hand.md) |
| 03.02 | [Autograd: để PyTorch tính gradient](lessons/02-autograd-and-gradients.md) |
| 03.03 | [Một training step đúng thứ tự](lessons/03-optimizer-and-training-step.md) |
| 03.04 | [Ghép batch thành epoch và lịch sử học](lessons/04-full-training-loop.md) |
| 03.05 | [Loss, nhãn và ổn định số: những lỗi rất dễ gặp](lessons/05-loss-shapes-and-stability.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần hiểu. Không cần chạy tất cả code trước khi đọc bài đầu.

## Lab và bài tự viết

Sau khi [cài môi trường](../00-setup/README.md), từ thư mục chặng chạy:

```bash
python 03-autograd-and-training/example.py
python check_exercises.py --module 03
```

`example.py` là lab chạy để đối chiếu. `exercises.py` chứa hàm cần tự viết theo docstring; `solutions.py` là đáp án riêng. Checker kiểm tra code, không chấm thay các câu giải thích.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
