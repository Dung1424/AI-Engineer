# Bài 05.02 — Convolution: một bộ lọc trượt dùng chung trọng số

## Tự tính một ô trước

Ảnh 3×3 có các hàng [1,2,3], [4,5,6], [7,8,9]. Kernel 2×2 có hàng [1,0], [0,−1], bias=0, stride=1 và không padding. Ở ô trên trái, tổng bằng 1*1+2*0+4*0+5*(−1)=−4. Trượt qua phải cho 2−6=−4; hai ô hàng sau cũng −4. Output shape 2×2.

![Vùng hai nhân hai được chọn, kernel và bốn kết quả của phép trượt](../../figures/convolution-by-hand.png)

Khung cam đánh dấu vùng dùng để tính ô đầu tiên. Bốn ô bằng nhau là đặc điểm của bộ số này; không phải mọi kernel đều tạo feature map hằng.

Trong Conv2d của PyTorch, phép tính thông dụng là cross-correlation, không lật kernel theo định nghĩa convolution toán học thuần. Khi tự đối chiếu số, giữ đúng quy ước này.

## Chia sẻ trọng số nghĩa là gì

Cùng kernel được dùng tại mọi vị trí, nên nó có thể phản ứng với một kiểu vùng cục bộ ở nhiều nơi. Một kernel không cần một bộ weights riêng cho mỗi pixel. Với nhiều kênh đầu vào, filter có trọng số theo tất cả kênh và tổng đóng góp để tạo một kênh đầu ra.

Conv2d(1,8,kernel_size=3,bias=True) có 8*(1*3*3+1)=80 tham số. Tám filter tạo tám kênh feature map, chưa phải tám nhãn nghiệp vụ. Kernel được học qua loss cuối, không mặc định mọi filter là một loại cạnh rõ nghĩa.

## Áp dụng

Convolution phù hợp khai thác cấu trúc lân cận ảnh. Chia sẻ tham số giúp giảm số weights so với nối dày ở mọi vị trí, nhưng không tự bảo đảm bất biến với mọi dịch chuyển/góc quay. Cần dữ liệu, pooling/kiến trúc và đánh giá phù hợp.

Lab dùng đúng ảnh/kernel số nhỏ này trước khi xem CNN hoàn chỉnh.

## Tự làm

**05.02A.** Vùng [[2,3],[5,6]] nhân kernel [[1,0],[0,−1]] rồi cộng cho giá trị nào?

**05.02B.** Conv2d(3,8,3) có bias có bao nhiêu tham số?

[Lời giải theo mã 05.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được một phép trượt và giải thích chia sẻ trọng số/kênh.

[Mục lục phần](../README.md) · [Bài trước](../../05-images-and-cnn/lessons/01-image-to-tensor.md) · [Bài tiếp](../../05-images-and-cnn/lessons/03-padding-stride-and-pooling.md)
