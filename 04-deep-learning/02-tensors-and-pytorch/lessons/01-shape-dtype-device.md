# Bài 02.01 — Tensor: đọc shape, dtype và device

## Một tensor không chỉ là một danh sách số

Tensor là cấu trúc nhiều chiều kèm kiểu dữ liệu và thiết bị. [2,3] có shape [2]; [[2,3]] có shape [1,2]. Hai cấu trúc đều có hai giá trị nhưng ý nghĩa trục khác: hai phần tử so với một mẫu có hai đặc trưng.

Một batch 4 ảnh xám 32×32 trong project có shape [4,1,32,32]. Bốn trục là N mẫu, C kênh, H chiều cao, W chiều rộng. Nhãn là [4] long. Các pixel/weights thường float32, không dùng long chỉ vì ảnh gốc lưu bằng số nguyên.

## Tạo tensor có chủ đích

`torch.tensor([[1,2]], dtype=torch.float32)` tạo dữ liệu số thực. `torch.tensor([3], dtype=torch.long)` tạo target class-index. `requires_grad=True` chỉ cần ở tensor mà bạn muốn theo dõi gradient; không bật cho mọi nhãn hoặc mã mẫu.

`tensor.device` cho biết CPU/MPS/CUDA. Tạo model trên một thiết bị nhưng giữ batch ở thiết bị khác thường gây lỗi. `.to(device)` trả tensor phù hợp; với tensor, cần dùng giá trị trả về chứ không mặc định biến cũ đã đổi nơi lưu.

## Áp dụng

Mỗi lần qua một ranh giới như DataLoader→model hoặc ảnh→tensor, thử in shape, dtype và khoảng giá trị. Sai shape thường xuất phát từ hiểu sai dữ liệu, không phải thiếu một lệnh reshape bất kỳ.

Lab dùng CPU trước để dễ đối chiếu. MPS là tùy chọn trên máy Apple Silicon khi runtime báo sẵn sàng; không cần mua GPU để làm các ví dụ nhỏ.

## Tự làm

**02.01A.** Batch 8 ảnh RGB 64×64 theo NCHW có shape gì?

**02.01B.** Target class-index của CrossEntropyLoss nên là float32 hay long?

[Lời giải theo mã 02.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc được ý nghĩa từng trục, kiểu và thiết bị của tensor.

[Mục lục phần](../README.md) · [Bài trước](../../01-neurons-and-networks/lessons/05-outputs-and-loss.md) · [Bài tiếp](../../02-tensors-and-pytorch/lessons/02-indexing-reshape-broadcast.md)
