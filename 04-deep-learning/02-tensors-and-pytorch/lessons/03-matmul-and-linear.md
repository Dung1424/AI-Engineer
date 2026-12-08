# Bài 02.03 — Nhân ma trận và nn.Linear

## Nhân theo đúng trục

features shape [2,3] là hai mẫu, ba đặc trưng. Weight của Linear(3,2) shape [2,3]; kết quả bằng features @ weight.T + bias, có shape [2,2]. Chiều trong 3 phải khớp. `*` thường là nhân từng phần tử, không thay cho phép nhân ma trận `@`.

Ví dụ một mẫu [1,2], hai hàng weight [1,0] và [0,2], bias [0.5,-1]. Kết quả là [1.5,3]. Nếu batch có hai mẫu, mỗi hàng đi qua cùng phép tính. Không cần viết một vòng Python qua từng neuron để có đúng ý nghĩa này.

## Đọc lớp thay vì đoán

`nn.Linear(2,3)` tự đăng ký weight và bias là Parameter để optimizer tìm được. Lớp mới có tham số khởi tạo; tạo đối tượng không có nghĩa đã train. `model.parameters()` cho phép đếm/tạo optimizer, còn `state_dict()` chứa tham số và các buffer được đăng ký.

Khi kiểm tra số học, bạn có thể chép một weight đã biết trong `torch.no_grad()` để so với tính tay. Đây là kiểm chứng phép forward, không phải ví dụ thuật toán đã tự học được weight đó.

## Áp dụng

Trước khi sửa lỗi “mat1 and mat2 shapes cannot be multiplied”, xác định shape đầu ra lớp trước và in_features của lớp sau. Với ảnh đã Flatten, số đầu vào phải bằng tích số kênh*chiều cao*chiều rộng hiện tại, không phải kích thước ảnh gốc một cách máy móc.

## Tự làm

**02.03A.** Linear(3,2) với batch 5 nhận/trả shape nào?

**02.03B.** Nhân từng phần tử và nhân ma trận có luôn cho cùng kết quả không?

[Lời giải theo mã 02.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được Linear nhỏ và giải thích lỗi chiều nhân ma trận.

[Mục lục phần](../README.md) · [Bài trước](../../02-tensors-and-pytorch/lessons/02-indexing-reshape-broadcast.md) · [Bài tiếp](../../02-tensors-and-pytorch/lessons/04-module-and-batches.md)
