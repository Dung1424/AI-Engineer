# Bài 03.02 — Hồi quy tuyến tính: hệ số được tìm như thế nào

## Một đường để mô tả quan hệ

Với một đặc trưng, prediction=w*x+b. Chọn w,b để giảm tổng bình phương sai số hoặc trung bình tương ứng trên cùng tập sẽ có cùng nghiệm tối ưu. OLS là tên cho cách khớp bình phương tối thiểu này.

Với x=[1,2,3], y=[3,5,7], đường 2x+1 khớp cả ba điểm. Nếu y cuối thành 8, không có đường thẳng đi qua cả ba. Model cân bằng các sai lệch theo mục tiêu đã chọn, không tùy ý ưu tiên một điểm.

## Tự thấy một bước làm loss giảm

Tạm chỉ có một mẫu x=2,y=5 và khởi đầu w=1,b=0. Dự đoán bằng 2, error=2−5=−3, loss=error²=9. Với loss của đúng một mẫu này, gradient theo w là 2×error×x=−12, theo b là 2×error=−6.

Chọn learning rate 0.05 và cập nhật **đồng thời từ tham số cũ**: w mới = 1−0.05×(−12)=1.6; b mới = 0−0.05×(−6)=0.3. Dự đoán mới = 1.6×2+0.3=3.5, loss mới = (3.5−5)²=2.25. Đây là một bước học có hướng để giảm mục tiêu trên mẫu đang dùng; nó chưa chứng minh dự đoán tốt trên mẫu khác.

Với nhiều mẫu, tính trung bình đóng góp gradient của các mẫu trong batch rồi cập nhật. Learning rate quá lớn có thể làm loss tăng. Ôn [phần tối ưu của chặng toán](../../../02-math-for-ai/06-optimization-and-ml/README.md) nếu muốn tự viết vòng lặp trước khi dùng thư viện.

## Liên hệ với toán chặng trước

Bạn đã tự viết gradient descent để tìm w,b. `LinearRegression` của scikit-learn có cách giải tuyến tính phù hợp dữ liệu thay vì bắt buộc dùng vòng gradient descent bạn vừa viết. Vì vậy đừng mặc định mọi estimator đều có learning_rate hoặc phải chạy epoch.

Hệ số w biểu diễn thay đổi của dự đoán khi x tăng một đơn vị, giữ các đặc trưng khác cố định nếu có nhiều cột. Intercept là mức dự đoán tại đầu vào 0; mức đó có thể nằm ngoài vùng dữ liệu quan sát nên cần thận trọng khi diễn giải.

## Đọc kết quả thay vì chỉ gọi fit

Xem coef_, intercept_, dự đoán và residual. Trong phần này quy ước residual = giá trị thật − dự đoán, ngược dấu với error = dự đoán − thật đã dùng khi tính gradient. Bình phương không đổi, nhưng khi nói dự báo cao/thấp phải giữ đúng quy ước.

## Áp dụng

Dự báo số suất từ reservations là một quan hệ số đơn giản để thử. Dữ liệu giả lập có thêm delivery_orders và nhiễu; nếu chỉ dùng reservations, một phần biến thiên bị bỏ qua. Xem việc thêm cột có cải thiện trên validation không. Model tuyến tính có thể là baseline mạnh, nhưng không tự khớp mọi quan hệ phi tuyến hoặc mọi vùng ngoài dữ liệu train.

## Tự làm

**03.02A.** Với w=2,b=5, x tăng từ 3 lên 4 làm dự đoán thay đổi bao nhiêu?

**03.02B.** Residual thật−dự đoán và error dự đoán−thật có cho MSE khác nhau không?

[Lời giải: tìm mã 03.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc và diễn giải được hệ số, hiểu mục tiêu fit và phân biệt cách giải của thư viện với vòng học tự viết.

[Mục lục phần](../README.md) · [Bài trước](../../03-regression/lessons/01-baselines.md) · [Bài tiếp](../../03-regression/lessons/03-multiple-features-and-residuals.md)
