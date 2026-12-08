# Bài 01.02 — Một neuron: nhân, cộng rồi kích hoạt

## Một phép tính nhìn được từng số

Giả sử một mẫu có hai đặc trưng `features=[2,3]`, `weights=[0.5,-1]`, `bias=1`. Neuron tính `z=2*0.5+3*(-1)+1=-1`. Nếu activation là ReLU thì đầu ra `a=max(0,z)=0`.

Đầu vào là dữ liệu của mẫu; weights và bias là tham số dùng chung cho nhiều mẫu. Khi gặp mẫu mới, bạn đổi features chứ không tạo một bộ trọng số tùy ý mới. Sau khi học, những trọng số này thể hiện một phép biến đổi phù hợp mục tiêu train trong phạm vi dữ liệu đã đánh giá.

## Thay một yếu tố để hiểu vai trò

Giữ weights/bias nhưng đổi mẫu thành [4,1]: z=4*0.5−1+1=2, ReLU cho 2. Cùng neuron có đầu ra khác vì dữ liệu khác. Nếu đổi bias từ 1 thành 2 trên mẫu đầu, z đi từ −1 tới 0; bias dịch mức nền của phép tính trước activation.

Hai đầu vào và một đầu ra có 2 trọng số + 1 bias = 3 tham số. Không có một “ô nhớ đáp án” riêng cho mỗi hàng train. Số tham số phụ thuộc kiến trúc, còn số mẫu là lượng ví dụ dùng để học/đánh giá.

## Khi nào cách nhìn này hữu ích

Dùng để đọc lớp Linear và tự kiểm tra dấu, thứ tự đặc trưng hoặc số tham số. Ví dụ trên minh họa số học, chưa là bộ dự đoán hữu ích: trọng số được chọn tay và chưa có loss/dữ liệu kiểm chứng.

Neuron trong mạng máy tính là đối tượng toán học đơn giản hóa. Không cần gán cho từng neuron một ý nghĩa nghiệp vụ chắc chắn chỉ vì tên gọi giống neuron sinh học.

## Tự làm

**01.02A.** Tính z và ReLU với x=[1,2], w=[2,-1], b=1.

**01.02B.** Một neuron nhận 5 đặc trưng và có bias có bao nhiêu tham số?

[Lời giải theo mã 01.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính một neuron và phân biệt dữ liệu với tham số.

[Mục lục phần](../README.md) · [Bài trước](../../01-neurons-and-networks/lessons/01-from-ml-to-deep-learning.md) · [Bài tiếp](../../01-neurons-and-networks/lessons/03-activation-functions.md)
