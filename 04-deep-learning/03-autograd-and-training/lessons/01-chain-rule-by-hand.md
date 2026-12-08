# Bài 03.01 — Backpropagation: theo đạo hàm qua từng phép tính

## Bắt đầu từ một đồ thị rất nhỏ

Một mẫu x=2,y=5, tham số w=1,b=0. Forward: z=w*x+b=2; error=z−y=−3; loss=error²=9. Ta muốn biết nếu đổi w hoặc b một chút thì loss đổi theo hướng nào.

Theo chain rule: dL/dz=2*(z−y)=−6; dz/dw=x=2; dz/db=1. Vì vậy dL/dw=−12 và dL/db=−6. Đạo hàm âm ở đây nghĩa là tăng tham số một chút theo chiều dương sẽ làm loss giảm cục bộ, với các yếu tố khác giữ nguyên.

## Backprop làm gì

Backprop truyền đóng góp đạo hàm ngược từ loss qua các phép tính để tính gradient cho tham số. Nếu một biến được dùng ở nhiều nhánh, đóng góp các nhánh được cộng lại. Nó không tự quyết định learning rate và không tự cập nhật weights; đó là việc của optimizer.

Nếu thêm ReLU giữa z và loss, gradient còn nhân đạo hàm ReLU ở giá trị z hiện tại. Khi z<0, nhánh qua ReLU có gradient 0 trong ví dụ thông thường này. Vì vậy phải hiểu đúng forward trước khi lấy đạo hàm.

## Một bước cập nhật

Với learning rate 0.05, cập nhật đồng thời từ tham số cũ: w=1−0.05*(−12)=1.6; b=0−0.05*(−6)=0.3. Forward mới cho 3.5 và loss=2.25. Loss giảm trên mẫu này; chưa nói gì về test.

Đây là loss một mẫu, không có hệ số 1/2. Nếu định nghĩa loss hoặc reduction khác, hệ số gradient cũng thay đổi. Ôn phần đạo hàm/tối ưu chặng toán khi còn khó đọc các ký hiệu.

## Tự làm

**03.01A.** Với x=1,y=3,w=1,b=0 và L=(w*x+b−y)^2, tính gradient w và b.

**03.01B.** loss.backward có tự thực hiện bước trừ learning_rate*gradient không?

[Lời giải theo mã 03.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính gradient của một đồ thị nhỏ và tách backward khỏi update.

[Mục lục phần](../README.md) · [Bài trước](../../02-tensors-and-pytorch/lessons/05-dataset-and-dataloader.md) · [Bài tiếp](../../03-autograd-and-training/lessons/02-autograd-and-gradients.md)
