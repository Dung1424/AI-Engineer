# Bài 03.03 — Một training step đúng thứ tự

## Năm việc cần tách rõ

Đưa batch vào đúng device. Xóa gradient cũ, tính logits/loss bằng forward, backward để có gradient, rồi optimizer.step để cập nhật. Với loop đơn giản, mỗi batch có một lượt như vậy. Thứ tự trong project là zero_grad → forward/loss → backward → step.

Ví dụ w=1, gradient=−12 và SGD learning_rate=0.05 thì w mới là 1.6. Optimizer đọc gradient của tham số được quản lý, không đọc trực tiếp nhãn để “đoán” hướng. Nếu quên step, loss có thể tính và grad có thể tồn tại nhưng weights không đổi.

```python
import torch

weight = torch.tensor(1.0, requires_grad=True)
bias = torch.tensor(0.0, requires_grad=True)
optimizer = torch.optim.SGD([weight, bias], lr=0.05)

optimizer.zero_grad(set_to_none=True)
prediction = weight * 2 + bias
loss = (prediction - 5) ** 2
loss.backward()
optimizer.step()
print("Trọng số và bias mới:", weight.item(), bias.item())
```

Đối chiếu bài 03.01: loss trước step là 9, gradient w/b là −12/−6, tham số sau step gần 1.6/0.3. Tính forward mới sau step mới cho loss mới 2.25; biến `loss` đang giữ giá trị của forward cũ.

## SGD và Adam khác gì ở mức cần dùng

SGD cơ bản đi theo gradient và learning rate; cấu hình có momentum thêm trạng thái. Adam duy trì các ước lượng moment để điều chỉnh bước theo từng tham số. Vì vậy không nên tự tính một bước Adam bằng đúng công thức SGD rồi kết luận thư viện sai.

Learning rate quá nhỏ có thể học chậm, quá lớn có thể dao động hoặc NaN. Không có giá trị tốt nhất cho mọi mạng. Project dùng Adam với lr cố định 0.001 làm cấu hình minh họa, không tune bằng test.

## Gradient không nên trở thành một graph phụ ngoài ý muốn

Optimizer xử lý cập nhật phù hợp cho tham số. Khi tự viết SGD để học số học, cập nhật trong `torch.no_grad()` rồi xóa gradient cho vòng sau. Không chỉnh `.data` như một cách né autograd trong code học bình thường.

Để debug, clone một tham số trước step, so sau step và xem loss ở forward kế tiếp. Loss được ghi của batch trước step không tự đổi giá trị chỉ vì weights vừa cập nhật.

## Tự làm

**03.03A.** w=2, grad=3, SGD lr=0.1 cho w mới bao nhiêu?

**03.03B.** Quên optimizer.step nhưng vẫn gọi backward thì model có chắc được cập nhật không?

[Lời giải theo mã 03.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Viết được một step đúng và phân biệt SGD cơ bản với optimizer có trạng thái.

[Mục lục phần](../README.md) · [Bài trước](../../03-autograd-and-training/lessons/02-autograd-and-gradients.md) · [Bài tiếp](../../03-autograd-and-training/lessons/04-full-training-loop.md)
