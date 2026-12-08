# Bài 03.01 — Baseline: điểm bắt đầu trước model phức tạp

## Một phương án đơn giản để so sánh

Nếu chưa dùng đặc trưng, có thể luôn dự đoán một hằng số. Với y_train=[3,5,7], mean=5. Dự báo mọi mẫu là 5 cho train MSE=(4+0+4)/3=8/3. Với loss bình phương, mean train là hằng số khớp train tốt nhất.

Nếu mục tiêu MAE, median train là một lựa chọn tối ưu cho dự đoán hằng. Mean và median có thể khác khi phân bố lệch. Chọn baseline phải phù hợp metric và thông tin thực sự có sẵn.

## Baseline cũng phải fit đúng chỗ

DummyRegressor(strategy='mean') học hằng số từ train. Khi predict validation/test, giữ hằng số đó. Không lấy mean của chính y_test để tạo dự báo, vì lúc phục vụ y mới chưa tồn tại.

Một baseline theo mùa hoặc giá trị gần nhất có thể phù hợp chuỗi thời gian, nhưng phải thiết kế theo dữ liệu biết trước. Không chỉ chọn baseline yếu nhất để model của mình trông tốt.

## So trên cùng các mẫu

Giả sử hai nhãn test là [4,8], baseline train mean=5. Sai số [1,−3], MAE=2, MSE=5. Model khác dự báo [4,7] có MAE=0.5,MSE=0.5 trên cùng hai mẫu. Đây là cải thiện theo hai metric của ví dụ, chưa phải kết luận đủ ổn định ngoài thực tế.

## Áp dụng

Trong lab hồi quy, fit DummyRegressor và LinearRegression trên cùng train; giữ validation/test như nhau; báo metric cả hai. Sau đó xem model cải thiện bao nhiêu và lỗi còn tập trung ở đâu. Nếu model không hơn baseline, bắt đầu điều tra mục tiêu, đặc trưng, cách chia và cấu hình thay vì chỉ tăng độ phức tạp.

## Tự làm

**03.01A.** Train y=[2,4,9], tính dự đoán baseline mean và median.

**03.01B.** Có nên dùng mean y_test làm baseline test không?

[Lời giải: tìm mã 03.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Xây được baseline hợp lệ và so model trên cùng dữ liệu/metric thay vì chỉ báo một score model.

[Mục lục phần](../README.md) · [Bài trước](../../02-data-and-splitting/lessons/05-leakage-time-and-groups.md) · [Bài tiếp](../../03-regression/lessons/02-linear-regression.md)
