# Bài 05.01 — Ảnh trở thành tensor như thế nào

## Pixel là dữ liệu đầu vào

Ảnh xám 8×8 có 64 giá trị, ảnh RGB 32×32 có 3*32*32=3,072 giá trị. Màu không tự là nhãn. Pixel cho biết cường độ theo kênh; để dự đoán chữ số cần học mối quan hệ giữa các vùng ảnh và nhãn từ ví dụ.

![Mỗi nhãn một ảnh trong tập train, hiển thị pixel gốc](../../figures/digit-samples.png)

Mỗi ô nhỏ là một ảnh riêng; tiêu đề là nhãn thật. Model nhận các pixel, không nhận tiêu đề làm đầu vào.

sklearn digits của project có pixel 0–16. Code đổi sang ảnh uint8 0–255, resize bilinear lên 32×32, ToTensor thành [1,32,32] float [0,1], rồi normalize (value−0.5)/0.5 về khoảng [−1,1]. Pixel nền 0 thành −1, trắng 1 thành 1. Resize không tạo thêm thông tin thật từ ảnh 8×8.

## Một giao ước dùng ở mọi nơi

Dataset và API gọi cùng prepare_image. API còn giải mã PNG/JPEG, xử lý hướng EXIF, ảnh trong suốt theo nền đen rồi mới đổi xám. Chỉ đổi đuôi tên file không biến nội dung bất kỳ thành ảnh.

Chữ trong bộ dữ liệu sáng trên nền tối. Ảnh giấy trắng với chữ đen có phân bố khác; model không tự đảo màu hoặc cắt chữ từ trang. Muốn hỗ trợ tình huống đó phải thiết kế dữ liệu/preprocessing rồi đánh giá lại.

## Áp dụng

Vẽ vài ảnh sau giải mã và sau biến đổi, kiểm tra shape/range. Nếu train và API dùng interpolation/normalization khác nhau, cùng ảnh có thể thành tensor khác và làm kết quả lệch. Preprocessing là một phần của model contract, phải được lưu cùng phiên bản.

## Tự làm

**05.01A.** Với normalize mean=0.5,std=0.5, pixel ToTensor=0.25 thành bao nhiêu?

**05.01B.** Resize 8×8 lên 32×32 có tạo thêm chi tiết quan sát thật không?

[Lời giải theo mã 05.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được ảnh qua các bước tới tensor và nêu đúng miền đầu vào.

[Mục lục phần](../README.md) · [Bài trước](../../04-validation-and-debugging/lessons/05-device-memory-and-reproducibility.md) · [Bài tiếp](../../05-images-and-cnn/lessons/02-convolution-by-hand.md)
