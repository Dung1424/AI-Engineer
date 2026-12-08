# Bài 03.03 — Nhiều đặc trưng, tương tác và phân tích residual

## Mỗi cột thêm một đóng góp

Với hai đặc trưng, prediction=w1*reservations+w2*delivery_orders+b. Một mẫu [10,4], weights=[2,1],b=5 cho dự báo 29. X của nhiều ca có hai cột theo đúng thứ tự đã ghi.

Thêm một cột không tự bảo đảm dự báo tốt. Cột có thể trùng thông tin, nhiễu, chưa biết lúc dự đoán hoặc chỉ có tương quan trong train. So cấu hình một cột và hai cột trên validation, không chốt chỉ bằng train score.

## Hệ số không tự là nguyên nhân

Nếu hai cột rất tương quan, nhiều bộ hệ số có thể cho dự đoán gần nhau; hệ số riêng có thể thay đổi khi thêm/bớt cột. Nói “tăng cột này làm mục tiêu tăng đúng bằng hệ số” là diễn giải công thức dự đoán có điều kiện, chưa chứng minh tác động nhân quả ngoài đời.

Các đơn vị khác nhau cũng làm độ lớn hệ số khó so trực tiếp. Một hệ số tiền tính bằng đồng sẽ khác tiền tính bằng triệu đồng dù dự đoán tương ứng có thể giống nhau.

## Nhìn lỗi theo đầu vào

Residual=y−prediction dương nghĩa model dự báo thấp. Nếu residual tăng dần theo reservations, quan hệ còn thiếu cấu trúc. Nếu có hình cong, có thể cần đặc trưng phi tuyến; nếu độ phân tán tăng theo x, độ bất định có thể không đồng đều.

Có thể tạo feature tương tác như reservations*is_weekend nếu câu chuyện và dữ liệu phù hợp. Feature engineering vẫn phải dùng thông tin có sẵn và được chọn/đánh giá trong quy trình train/validation.

## Áp dụng

Lab in metric của model một cột và hai cột, giữ cùng cách chia. Sau đó lập bảng sample_id, giá trị thật, dự đoán và residual để truy được lỗi. Xem một mẫu lớn bất thường trước khi xóa: nó có thể là nhập sai, hoặc một trường hợp thật mà model cần phục vụ.

## Tự làm

**03.03A.** Với X=[3,2], weights=[2,4],bias=1, dự đoán và residual khi y=17 bằng bao nhiêu?

**03.03B.** Model thêm một cột giảm lỗi train nhưng tăng lỗi validation. Có đủ cơ sở giữ cột vì train tốt hơn không?

[Lời giải: tìm mã 03.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính dự đoán nhiều cột và dùng residual để đặt câu hỏi về dữ liệu/cấu trúc model.

[Mục lục phần](../README.md) · [Bài trước](../../03-regression/lessons/02-linear-regression.md) · [Bài tiếp](../../03-regression/lessons/04-regularization.md)
