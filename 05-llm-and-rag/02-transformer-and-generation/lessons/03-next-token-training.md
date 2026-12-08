# Bài 02.03 — Huấn luyện một language model cực nhỏ

## Dịch chuỗi để tạo target

Chuỗi IDs [2,5,1,3] tạo input [2,5,1], target [5,1,3]. Logits [batch,length,vocabulary], target [batch,length]. Gom batch/length để dùng CrossEntropyLoss trên [batch*length,vocabulary]. Padding, nếu có, cần chính sách bỏ qua khi chấm; tiny LM dùng các đoạn liên tục cùng dài.

Đây vẫn là loop chặng 4: zero_grad, forward, loss, backward, step. Điểm mới là dự đoán ở nhiều vị trí và không nhìn tương lai.

```python
import torch
from torch import nn

token_ids = torch.tensor([[2, 5, 1, 3]], dtype=torch.long)
features = token_ids[:, :-1]
targets = token_ids[:, 1:]
print("Input và target:", features.tolist(), targets.tolist())

# Logits tự đặt chỉ để kiểm tra shape và loss, không phải một model đã học.
logits = torch.zeros(1, 3, 6)
loss = nn.CrossEntropyLoss()(logits.reshape(-1, 6), targets.reshape(-1))
print("Loss khi sáu token đều có xác suất như nhau:", loss.item())
```

Ba vị trí có cùng loss ln(6)≈1.7918 khi logits bằng nhau. Trong mạng thật, logits là output của model còn gradient sẽ đi qua graph về tham số.

## Lab học thật, phạm vi rất nhỏ

`tiny_lm.py` có tokenizer ký tự, embedding token/vị trí, một block Transformer causal và output vocabulary. Nó học văn bản giả lập lặp rồi sinh thêm ký tự theo kiểu autoregressive. Chạy `python 02-transformer-and-generation/tiny_lm.py` sau khi cài extra neural.

Giảm loss trên văn bản lặp không chứng minh hiểu tiếng Việt/reasoning. Validation cùng mẫu câu chỉ để xem đường học, không là benchmark so với LLM pretrained. Văn bản sinh có thể sai và lặp.

## Áp dụng

Đọc source để xác định tham số học, shape, mask và nơi sinh token. Project RAG chính không cần torch; lab này là phần tùy chọn để bạn nối nền model với ứng dụng dùng model.

## Tự làm

**02.03A.** Target next-token của input [2,5,1] từ chuỗi [2,5,1,3] là gì?

**02.03B.** Loss giảm trên văn bản lặp có chứng minh chatbot tốt không?

[Lời giải theo mã 02.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được shifted targets, logits và loop của tiny causal LM.

[Mục lục phần](../README.md) · [Bài trước](../../02-transformer-and-generation/lessons/02-causal-mask-and-transformer.md) · [Bài tiếp](../../02-transformer-and-generation/lessons/04-decoding-and-memory.md)
