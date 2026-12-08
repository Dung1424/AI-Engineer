# Bài 02.03 — Độ dài và khoảng cách: đo hai câu hỏi khác nhau

## Độ dài một mũi tên

Vector a=[3,4] đi ngang 3, dọc 4. Hai đoạn tạo tam giác vuông; Pythagoras cho độ dài bình phương bằng 3²+4²=25, nên độ dài là 5. Đây là norm L2, hay độ dài Euclidean.

Với nhiều tọa độ, dùng cùng cách cộng bình phương rồi lấy căn. [−3,−4] cũng dài 5 vì dấu không làm bình phương âm. Vector [0,0] dài 0.

$$
\|a\|_2=\sqrt{\sum_j a_j^2}.
$$

Norm trả về một số không âm. Nó chưa nói vector đang hướng về đâu.

## Khoảng cách hai đối tượng

Muốn đo từ a=[3,4] tới b=[1,2], lấy hiệu a−b=[2,2]. Độ dài hiệu là √(2²+2²)=√8≈2.828427. Norm(a)=5 và distance(a,b)=√8 không mâu thuẫn: một bên tính từ gốc, một bên tính giữa hai điểm.

Với c=[6,8], norm(c)=10, còn khoảng cách từ a tới c là norm([3,4])=5. Hai vector có thể cùng hướng nhưng vẫn cách nhau xa do độ lớn khác nhau.

## Chuẩn về độ dài 1

Với a khác 0, chia mỗi tọa độ cho norm: a/5=[0.6,0.8]. Norm mới bằng √(0.36+0.64)=1. Bạn giữ hướng và bỏ độ lớn tổng thể. Với vector 0 không thể làm phép chia này.

Việc chuẩn một **hàng vector** về norm=1 khác với chuẩn hóa một **cột đặc trưng qua nhiều mẫu** bằng mean/std. Bài thống kê sẽ làm việc thứ hai.

## Áp dụng và đơn vị

Khoảng cách được dùng để tìm điểm gần nhau, phân cụm hoặc phát hiện mẫu khác biệt. Nhưng nếu một tọa độ đo bằng tuổi, tọa độ khác đo bằng đồng, tọa độ tiền có thể lấn át khoảng cách. Đổi đồng sang triệu đồng sẽ đổi kết quả. Cần chọn thang đo dựa trên ý nghĩa bài toán trước khi xem khoảng cách là mức giống nhau.

## Tự làm

**02.03A.** Tính norm([5,12]) và khoảng cách từ [5,12] tới [5,0].

**02.03B.** Chuẩn [0,4] về độ dài 1. Có làm tương tự với [0,0] được không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt norm với khoảng cách, tính và diễn giải được việc chia vector khác 0 cho norm.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/02-dot-product.md) · [Bài tiếp](../../02-linear-algebra/lessons/04-cosine-similarity.md)
