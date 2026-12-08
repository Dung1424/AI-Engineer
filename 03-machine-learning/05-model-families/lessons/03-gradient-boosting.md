# Bài 05.03 — Boosting: các model sau sửa phần model trước còn thiếu

## Một ví dụ hồi quy để thấy cách sửa

Hai mục tiêu là [3,7]. Dự đoán ban đầu hằng mean=5 cho [5,5]. Residual thật−dự đoán là [−2,2]. Giả sử một cây nhỏ học được residual đó, learning_rate=0.5 thì dự đoán mới là [5,5]+0.5×[−2,2]=[4,6]. MSE giảm từ 4 xuống 1.

Đây là minh họa squared-error boosting. Với các loss khác, việc học hướng sửa liên quan gradient của loss chứ không chỉ lấy residual theo công thức hồi quy trên. Không copy nguyên phép cộng này sang xác suất classification rồi cộng ngoài khoảng tùy ý.

## Nối tiếp khác với độc lập nhiều cây

Random Forest tạo nhiều cây tương đối song song từ các biến thể dữ liệu. Boosting xây chuỗi, bước sau phụ thuộc trạng thái mô hình trước. Tổng các bước nhỏ có thể biểu diễn quan hệ phức tạp.

Số bước, độ linh hoạt base learner và learning rate tương tác: bước nhỏ thường cần nhiều vòng hơn nhưng không tự bảo đảm tốt. Quá nhiều vòng có thể overfit; chọn bằng validation/CV hoặc cơ chế early stopping thiết kế đúng.

## Những triển khai thường gặp

Scikit-learn có GradientBoosting và HistGradientBoosting; những thư viện khác cũng có cách tối ưu/đặc tính riêng. Chặng này dùng một ví dụ sklearn để hiểu nguyên lý, không yêu cầu cài nhiều thư viện boosting cùng lúc.

## Áp dụng

Khi model tuyến tính chưa nắm quan hệ bảng phi tuyến, so thêm boosting là một lựa chọn cần đo. Giữ baseline, cùng cách chia và tiêu chí. Không mặc định thuật toán phức tạp luôn thắng; lượng dữ liệu, tín hiệu, nhiễu và cấu hình đều ảnh hưởng.

## Tự làm

**05.03A.** Trong ví dụ residual trên, learning_rate=1 cho dự đoán và MSE bao nhiêu nếu cây học đúng residual?

**05.03B.** Vì sao không nói mọi bước boosting classification chỉ cộng trực tiếp residual vào probability?

[Lời giải: tìm mã 05.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được một bước sửa residual ở hồi quy và phân biệt chuỗi boosting với tập cây forest.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/02-random-forests.md) · [Bài tiếp](../../05-model-families/lessons/04-nearest-neighbors.md)
