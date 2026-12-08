# Bài 02.02 — Indexing, reshape và broadcasting

## Lấy đúng dữ liệu cần dùng

Với bảng [[1,2,3],[4,5,6]], `features[0]` lấy hàng đầu shape [3], `features[:,0]` lấy cột đầu [1,4] shape [2]. `features[:,0:1]` cũng lấy cột đầu nhưng giữ trục cột, shape [2,1]. Một dấu slice có thể quyết định việc phép toán sau broadcast thế nào.

`unsqueeze(0)` thêm trục batch cho một ảnh [1,32,32] thành [1,1,32,32]. `squeeze()` không chỉ định trục có thể xóa luôn batch khi batch=1. Khi phục vụ một ảnh, lỗi mất trục này rất thường gặp; chỉ xóa đúng trục mình hiểu.

## Broadcast có thể giúp hoặc làm sai âm thầm

Tensor [2,3] cộng bias [3] sẽ cộng cùng vector vào từng hàng. Nhưng prediction [2,1] trừ target [2] cho kết quả [2,2], không phải hai lỗi theo cặp. Ví dụ prediction [[1],[2]], target [1,2] tạo [[0,-1],[1,0]]; MSE trên bốn ô khác hẳn MSE bằng 0 mong muốn.

Quy tắc broadcast xét các chiều từ phải sang: hai chiều tương thích khi bằng nhau hoặc một chiều bằng 1. Đừng cho rằng cùng tổng số phần tử thì phép toán hiểu cùng mẫu.

## Reshape không đổi ý nghĩa tự động

Reshape đổi cách xếp các giá trị theo trục khi tương thích số phần tử. Đổi ảnh HWC sang CHW cần `permute`, không chỉ reshape. `flatten(start_dim=1)` giữ trục batch và gom các trục phía sau, thường dùng trước lớp Linear.

Chạy lab và in cả giá trị lẫn shape trên một ví dụ nhỏ để nhận ra phép toán thực sự được làm.

## Tự làm

**02.02A.** [2,1] trừ [2] có shape gì theo broadcasting?

**02.02B.** Ảnh HWC sang CHW cần permute hay chỉ reshape?

[Lời giải theo mã 02.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phát hiện được broadcast sai và giữ trục batch khi xử lý một mẫu.

[Mục lục phần](../README.md) · [Bài trước](../../02-tensors-and-pytorch/lessons/01-shape-dtype-device.md) · [Bài tiếp](../../02-tensors-and-pytorch/lessons/03-matmul-and-linear.md)
