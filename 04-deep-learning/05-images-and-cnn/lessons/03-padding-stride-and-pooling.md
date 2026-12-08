# Bài 05.03 — Padding, stride và pooling đổi shape ra sao

## Tính một chiều không gian

Với dilation=1, kích thước output bằng floor((input+2*padding−kernel)/stride)+1. Ảnh rộng 32, kernel 3, padding 1, stride 1 cho 32. Cùng ảnh nhưng padding 0 cho 30. Phải tính cả chiều cao và rộng nếu chúng khác nhau.

Stride là bước trượt, không phải số filter. Tăng stride thường giảm kích thước không gian. Số output channels do số filter quyết định. Hai cơ chế này thay đổi các trục khác nhau.

## Pooling gom vùng theo quy tắc

MaxPool 2×2 stride 2 trên vùng [[1,4],[2,3]] cho 4. Average pooling vùng đó cho 2.5. Pooling thường không có weight/bias học được trong các lớp cơ bản này, nhưng vẫn thay đổi biểu diễn và có thể làm mất thông tin vị trí.

Trong project: [N,1,32,32]→conv/relu [N,8,32,32]→maxpool [N,8,16,16]→conv/relu [N,16,16,16]→maxpool [N,16,8,8]. Flatten giữ N và tạo 16*8*8=1,024 giá trị/mẫu.

## Áp dụng

Trước lớp Linear, kiểm tra số đặc trưng thực tế bằng một batch nhỏ. Nếu đổi ảnh 32 thành 64 mà vẫn giữ Linear(1024,32), mạng này không còn khớp shape sau pooling. Một số kiến trúc dùng adaptive pooling để xử lý kích thước linh hoạt hơn; project giữ cố định để dễ theo dõi.

Padding không phải “thêm dữ liệu thật” quanh ảnh; nó là quy tắc xử lý biên. Pooling cũng không tự chứng minh thông tin bị bỏ là không quan trọng với bài toán.

## Tự làm

**05.03A.** Input 7, kernel 3, stride 2, padding 0, dilation 1 có output bao nhiêu?

**05.03B.** Sau pooling project có [N,16,8,8]; Flatten từ trục 1 tạo shape gì?

[Lời giải theo mã 05.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính shape conv/pool và nối đúng sang Linear.

[Mục lục phần](../README.md) · [Bài trước](../../05-images-and-cnn/lessons/02-convolution-by-hand.md) · [Bài tiếp](../../05-images-and-cnn/lessons/04-build-a-small-cnn.md)
