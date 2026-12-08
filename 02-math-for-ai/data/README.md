# Dữ liệu chặng toán


## Dữ liệu suất ăn cho luồng ứng dụng

`meal_samples.csv` là dữ liệu tự tạo về nhu cầu suất ăn. `table_count` là số bàn đã đặt trước, `delivery_order_count` là số đơn giao đã biết tại thời điểm dự đoán, `meal_count` là số suất thực tế ghi nhận sau đó. Các tên `day_01`… là mã minh họa theo thứ tự thời gian, không phải dữ liệu nhà hàng thật.

Ba dòng đầu dùng train, một dòng validation và hai dòng test. Phần 05 và 06 thử model chỉ dùng số bàn; phần 02 có ví dụ dùng thêm số đơn giao; phần 03 chuẩn hóa hai đặc trưng bằng thống kê train. Đây là cách đối chiếu cùng dữ liệu qua nhiều phép toán.

Dữ liệu được tạo theo `meal_count = 2*table_count + delivery_order_count + 1` để kiểm tra kết quả. Ta biết quy luật vì tự tạo dữ liệu; không coi đây là kết quả khám phá trên thực tế. Với model chỉ dùng số bàn, biến số đơn giao bị bỏ qua nên không khớp hoàn toàn train.

Các `case_study.py` in từng bước làm việc với dữ liệu này. Bộ dữ liệu chỉ có sáu dòng để tính tay; số dòng đó chưa đủ đánh giá hiệu quả một hệ thống dự báo thực tế. Các file `linear_samples.csv` và `06-optimization-and-ml/run.py` vẫn dùng bộ đường thẳng đơn giản ở phần bên dưới.

## Dữ liệu minh họa model tuyến tính

`linear_samples.csv` là bộ số tự tạo theo quy luật `y = 2*x + 1`, không phải số liệu thực tế.

Bốn hàng đầu được đánh dấu `train`, hai hàng cuối là `test`. Chỉ dùng các hàng train để cập nhật tham số. Giữ nguyên learning rate và số bước đã chọn khi chạy bài mẫu; không nhìn điểm test để liên tục chỉnh tham số thử nghiệm.

Với train x = [0, 1, 2, 3], y = [1, 3, 5, 7], model w=b=0 có MSE ban đầu 21. Sau một bước learning rate 0.05: w=0.85, b=0.4 và MSE=7.05875. Huấn luyện đủ bước sẽ tiến gần w=2, b=1; tại x=6 dự đoán gần 13.

Hai điểm test giả lập chỉ minh họa thao tác giữ riêng dữ liệu. Chúng chưa đủ để đánh giá chất lượng ứng dụng thực tế. Quy trình chia train/validation/test đầy đủ nằm ở chặng Machine Learning.
