# Bài 01.05 — Đầu ra và loss phải khớp bài toán

## Ba giao ước khác nhau

Dự báo một số có thể trả tensor [batch,1] và so với target cùng shape bằng MSE. Phân loại nhị phân một logit thường dùng BCEWithLogitsLoss với target float cùng shape. Phân loại một trong C lớp dùng logits [batch,C] và target class-index [batch] kiểu long với CrossEntropyLoss.

Project có 10 chữ số loại trừ nhau: nhãn thật là số nguyên 0–9, không cần tự one-hot khi dùng giao ước class-index. Một ảnh chỉ có một nhãn trong dataset này; nhiều nhãn đồng thời là bài toán khác.

## Tự tính cross entropy nhỏ

Hai logits [0,ln(3)] có exp tương ứng [1,3], softmax=[0.25,0.75]. Nếu nhãn thật là lớp 1 thì loss=−ln(0.75)≈0.288; nếu lớp 0 thì loss=−ln(0.25)≈1.386. Model bị phạt nhiều hơn khi đặt ít xác suất vào lớp đúng.

Trong code, đưa nguyên logits vào CrossEntropyLoss. Thư viện kết hợp log-softmax theo cách ổn định số. Chỉ dùng softmax khi cần hiển thị điểm xác suất; argmax của logits và softmax giống nhau theo trục lớp.

## Loss không thay thế mọi metric

Loss là mục tiêu dùng để lấy gradient. Accuracy/F1 giúp trả lời câu hỏi khác về quyết định. Hai model có cùng số nhãn dự đoán đúng vẫn có cross entropy khác do mức score khác. Loss thấp trên train không bảo đảm loss thấp trên mẫu mới.

Khi gặp lỗi shape, in shape của prediction và target trước. Với MSE, [batch,1] và [batch] có thể broadcast thành phép so không mong muốn; code không lỗi chưa chắc toán đang đúng.

## Tự làm

**01.05A.** Logits [0,0] có softmax và CE khi nhãn là 1 bằng bao nhiêu?

**01.05B.** Project 10 lớp, batch 16 cần shape logits/target và dtype target thế nào?

[Lời giải theo mã 01.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Ghép đúng output, target, loss và metric theo loại bài toán.

[Mục lục phần](../README.md) · [Bài trước](../../01-neurons-and-networks/lessons/04-layers-and-parameter-counts.md) · [Bài tiếp](../../02-tensors-and-pytorch/lessons/01-shape-dtype-device.md)
