# Bài 07.01 — KMeans: gán cụm rồi cập nhật tâm

## Không có nhãn đúng đưa vào fit

Có các điểm 1D [1,2,8,9], muốn thử hai nhóm. Chọn tâm ban đầu 1 và 8. Gán mỗi điểm vào tâm gần nhất cho nhóm [1,2] và [8,9]. Cập nhật tâm bằng mean của mỗi nhóm, được 1.5 và 8.5. Lặp gán/cập nhật cho đến điều kiện dừng.

KMeans tối ưu một tiêu chí tổng bình phương khoảng cách tới tâm theo quy trình của nó. Có thể dừng ở nghiệm địa phương phụ thuộc khởi tạo; nhiều lần khởi tạo/seed giúp đối chiếu, không tạo một “nhãn thật” sẵn có.

## Scale ảnh hưởng nhóm

Nếu một cột đo bằng số rất lớn, khoảng cách dễ bị cột đó chi phối. Chọn biểu diễn và scale theo ý nghĩa trước khi fit. Các cụm gần dạng tâm Euclidean sẽ phù hợp tiêu chí KMeans hơn những cấu trúc hình dạng khác.

Số k cần được chọn/đánh giá theo mục tiêu. Inertia giảm khi tăng k không tự chứng minh k càng lớn càng tốt; k bằng số mẫu có thể khớp từng điểm mà không tạo nhóm hữu ích.

## Đánh giá bằng gì

Nếu chưa có nhãn, có thể dùng các chỉ số nội bộ như silhouette kèm kiểm tra ý nghĩa và độ ổn định. Điểm số không thay thế việc xem nhóm có giải quyết nhu cầu không. Mã cụm có thể đổi hoán vị giữa các lần fit, nên cụm 0 hôm nay không tự là cùng tên nghiệp vụ ngày khác.

## Áp dụng

Thử nhóm những hành vi gần nhau để khảo sát hoặc tạo giả thuyết. Luồng là chọn đặc trưng, scale phù hợp, fit cụm, đọc các tâm/phân bố, rồi đối chiếu mục đích. Nếu sẽ gán mẫu mới, giữ model/tiền xử lý đã fit và biết việc gần tâm không phải xác suất được bảo đảm.

## Tự làm

**07.01A.** Với nhóm [2,4] và [10,12], tâm cập nhật là gì?

**07.01B.** Inertia giảm khi tăng k từ 2 lên 10 có đủ để kết luận k=10 tốt hơn cho sản phẩm không?

[Lời giải: tìm mã 07.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được một lượt gán/cập nhật và hiểu cụm là kết quả thuật toán theo biểu diễn/giả định đã chọn.

[Mục lục phần](../README.md) · [Bài trước](../../06-validation-and-tuning/lessons/05-error-analysis.md) · [Bài tiếp](../../07-unsupervised-learning/lessons/02-dbscan.md)
