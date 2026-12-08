# Bài 01.01 — Machine Learning học điều gì từ dữ liệu?

## Bắt đầu bằng việc muốn dự đoán

Trước một ca phục vụ, biết 10 bàn đặt trước và 4 đơn giao. Sau ca mới biết dùng 30 suất. Ta muốn dùng những gì đã biết trước để ước lượng số suất cần chuẩn bị. Đây là một câu hỏi dự đoán, không phải yêu cầu model tự quyết định toàn bộ việc vận hành.

Một cách làm là tự viết quy tắc `2*reservations + delivery_orders + 5`. Một cách khác là đưa nhiều ca cũ có cả đầu vào và số suất thật để một thuật toán tìm hệ số. Cách thứ hai là học có giám sát: dữ liệu cung cấp những cặp ví dụ đầu vào/kết quả.

## Model và thuật toán học khác nhau

Model sau khi học có thể là một công thức kèm các hệ số cụ thể. Thuật toán học là cách tìm những hệ số đó. Dữ liệu là các ví dụ dùng để tìm và kiểm tra, không phải chính thuật toán. Thư viện cung cấp cách cài đặt các thuật toán, còn bạn vẫn chọn đầu vào, mục tiêu và cách đánh giá.

Ví dụ dữ liệu nhỏ (1,3),(2,5),(3,7) có thể dẫn tới quy tắc 2x+1. Với x=4, quy tắc cho 9. Nếu các số thật có nhiễu hoặc thiếu yếu tố quan trọng, thường không có một công thức đơn giản đi qua đúng mọi điểm.

## Học không đồng nghĩa ghi nhớ hoặc hiểu mọi thứ

Một bảng lưu đáp án từng mã ngày có thể khớp ngày cũ mà không giúp ngày mới. Mục tiêu là tìm quy tắc có ích trên những trường hợp chưa dùng để học. Điều đó phải được đo, không suy ra chỉ vì code chạy hoặc train score cao.

Gọi `predict` nhiều lần thường giữ nguyên tham số. Muốn học thêm cần một bước fit/update có chủ đích. Một API nhận ticket không tự cập nhật model chỉ vì vừa xử lý ticket mới.

## Dùng trong trường hợp nào

Bắt đầu khi có một mục tiêu quan sát được, các đầu vào có sẵn ở thời điểm cần dự đoán và dữ liệu phù hợp để đánh giá. Nếu quy tắc rõ ràng và ổn định như kiểm tra trường bắt buộc, code thông thường có thể đủ. Học máy có ích khi cần học quan hệ từ ví dụ; nó không tự sửa mục tiêu hoặc dữ liệu được định nghĩa sai.

## Tự làm

**01.01A.** Phân biệt model y_hat=2x+1 và thuật toán tìm ra số 2,1.

**01.01B.** Một chương trình dự đoán gọi 100 lần có nhất thiết làm model học thêm không?

[Lời giải: tìm mã 01.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nói được bài toán cần dự đoán gì, cái gì được học và vì sao phải kiểm tra trên dữ liệu chưa dùng để học.

[Mục lục phần](../README.md) · [Bài tiếp](../../01-foundations/lessons/02-samples-features-and-targets.md)
