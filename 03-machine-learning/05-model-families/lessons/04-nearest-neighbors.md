# Bài 05.04 — KNN: dự đoán từ các hàng gần nhất

## Một model dựa vào ví dụ gần

Có các điểm 1D x=[1,2,8,9], nhãn [0,0,1,1]. Với truy vấn x=7 và k=3, khoảng cách tới các điểm là [6,5,1,2]. Ba hàng gần nhất có nhãn [1,1,0], nên bỏ phiếu đa số cho 1.

KNN thường lưu dữ liệu và tìm láng giềng khi predict thay vì học một đường ranh giới có vài hệ số. Vì vậy chi phí inference và bộ nhớ có thể tăng theo dữ liệu/cách tìm kiếm. Fit nhanh không có nghĩa phục vụ nhanh ở mọi quy mô.

## Khoảng cách cần đúng ý nghĩa

Nếu một cột là tuổi, một cột là thu nhập tính bằng đồng, cột tiền có thể chi phối khoảng cách. Scale hoặc cách biểu diễn cần fit trên train. Với dữ liệu one-hot hoặc nhiều chiều, khái niệm “gần” cũng cần được kiểm tra thay vì chọn Euclidean theo thói quen.

K nhỏ nhạy với nhiễu; k lớn làm biên mượt hơn và có thể bỏ qua nhóm nhỏ. Metric khoảng cách và trọng số láng giềng là siêu tham số có thể cần chọn.

## Không dùng nó để né đánh giá

Một điểm train có thể là láng giềng của chính nó nếu bạn chấm lại train, đặc biệt k=1 dễ cho score rất đẹp. Muốn hiểu tổng quát hóa phải dự đoán trên các mẫu không tham gia làm kho train theo thiết kế.

## Áp dụng

KNN là baseline dễ hiểu cho dữ liệu có thước đo khoảng cách hữu ích. Lab so nó với các họ khác trên cùng tập đã chuẩn bị. Nếu dùng thư viện approximate nearest neighbors cho tìm kiếm lớn, đó là thêm một lớp kỹ thuật; không thay đổi nhu cầu chọn biểu diễn và đánh giá kết quả.

## Tự làm

**05.04A.** Với dữ liệu trên, query=3,k=3, ba nhãn gần nhất là gì và lớp dự đoán nào?

**05.04B.** KNN k=1 đạt 100% trên train có chứng minh tốt trên khách hàng mới không?

[Lời giải: tìm mã 05.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tìm láng giềng trong ví dụ nhỏ và giải thích tác động của k, scale và chi phí inference.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/03-gradient-boosting.md) · [Bài tiếp](../../05-model-families/lessons/05-support-vector-machines.md)
