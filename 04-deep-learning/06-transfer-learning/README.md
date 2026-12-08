# Phần 06 — Transfer learning và fine-tuning

Hiểu CNN, mode train/eval và parameter/buffer.

## Học theo các bài nhỏ

| Bài | Nội dung |
| --- | --- |
| 06.01 | [Pretrained và transfer learning là gì](lessons/01-pretrained-and-transfer.md) |
| 06.02 | [Đóng băng backbone, chỉ học head](lessons/02-freeze-backbone-train-head.md) |
| 06.03 | [Preprocessing của pretrained cũng là giao ước](lessons/03-pretrained-preprocessing.md) |
| 06.04 | [Fine-tuning: mở học thêm các lớp có chủ đích](lessons/04-fine-tuning-and-unfreezing.md) |
| 06.05 | [Thiết kế một thí nghiệm transfer có thể tin được](lessons/05-design-a-transfer-experiment.md) |

Mỗi bài có ví dụ cụ thể, hai câu tự làm và mốc cần hiểu. Không cần chạy tất cả code trước khi đọc bài đầu.

## Lab và bài tự viết

Sau khi [cài môi trường](../00-setup/README.md), từ thư mục chặng chạy:

```bash
python 06-transfer-learning/example.py
python check_exercises.py --module 06
```

`example.py` là lab chạy để đối chiếu. `exercises.py` chứa hàm cần tự viết theo docstring; `solutions.py` là đáp án riêng. Checker kiểm tra code, không chấm thay các câu giải thích.

Lab mặc định kiểm tra cơ chế bằng weights ngẫu nhiên và không tải mạng. Muốn dùng trọng số pretrained thật, chạy `python 06-transfer-learning/example.py --pretrained`; lần đầu cần mạng và tải khoảng 45 MB. Đây là bước kiểm tra freeze/head, chưa là báo cáo chất lượng transfer trên tập giữ riêng.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
