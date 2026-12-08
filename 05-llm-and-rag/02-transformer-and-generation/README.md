# Phần 02 — Transformer và sinh token

Đọc tensor, dot product và softmax; nhánh tiny LM dùng torch tùy chọn.

## Các bài theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 02.01 | [Attention: tự tính Q, K, V](lessons/01-attention-by-hand.md) |
| 02.02 | [Causal mask và Transformer block](lessons/02-causal-mask-and-transformer.md) |
| 02.03 | [Huấn luyện một language model cực nhỏ](lessons/03-next-token-training.md) |
| 02.04 | [Sinh token, sampling và bộ nhớ](lessons/04-decoding-and-memory.md) |

## Lab và bài tự viết

Sau [setup](../00-setup/README.md), từ thư mục chặng:

```bash
python 02-transformer-and-generation/example.py
python check_exercises.py --module 02
```

Đọc bài, tự dự đoán đầu ra rồi mới chạy lab. Viết hàm trong `exercises.py` theo docstring; `solutions.py` là đáp án riêng để đối chiếu sau khi thử. Checker không chấm thay các câu giải thích.

Lab attention dùng NumPy. Nhánh neural tùy chọn: cài `python -m pip install -e "./project[neural]"`, chạy `python 02-transformer-and-generation/tiny_lm.py`. Đây là LM ký tự cực nhỏ trên dữ liệu lặp, không phải chatbot pretrained.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
