# Bài 03.04 — Regularization: hạn chế độ linh hoạt của model

## Khớp dữ liệu và giữ hệ số có kiểm soát

Một model có thể bẻ theo nhiễu để giảm train loss. Regularization thêm một mức phạt vào mục tiêu học nhằm ưu tiên các nghiệm có tính chất mong muốn, như hệ số nhỏ hơn. Đây là lựa chọn khi fit, không sửa nhãn thật.

Ridge thường có dạng mục tiêu bình phương sai số cộng alpha*sum(weights²). Lasso dùng mức phạt theo sum(abs(weights)) và có thể làm một số hệ số đúng 0. Chi tiết hệ số chuẩn hóa loss tùy estimator; khi so thư viện cần xem định nghĩa của nó.

## Ví dụ chấm hai phương án

Giả sử dùng mục tiêu minh họa MSE+alpha*sum(weights²). Phương án A có MSE=1, tổng bình phương hệ số=100; B có MSE=2, tổng đó=4. Với alpha=0.1, A được 11, B được 2.4. Mục tiêu có phạt ưu tiên B dù MSE train cao hơn.

Không kết luận B sẽ tốt trên mọi dữ liệu mới. Độ phạt là siêu tham số cần chọn bằng validation/CV. Quá mạnh có thể khiến model quá đơn giản và underfit.

## Scale ảnh hưởng mức phạt

Đổi đơn vị một cột sẽ đổi hệ số cần để tạo cùng đóng góp. Vì penalty tác động vào hệ số, scale có ý nghĩa với Ridge/Lasso. Dùng StandardScaler trong pipeline, fit theo fold, rồi estimator có regularization.

Trong LogisticRegression, C thường là tham số nghịch với độ mạnh regularization: C nhỏ tương ứng phạt mạnh hơn theo cấu hình thông dụng. Đừng lẫn ý nghĩa C với alpha của Ridge.

## Áp dụng

So vài alpha bằng CV trong train. Dùng metric dự đoán trên validation của fold để chọn, không chỉ mục tiêu có penalty trên train. Lưu preprocessor và estimator cùng nhau để việc diễn giải hệ số và dự đoán dùng đúng thang dữ liệu đã học.

## Tự làm

**03.04A.** Với hai phương án ở trên nhưng alpha=0, phương án nào có mục tiêu thấp hơn?

**03.04B.** Nếu scale một cột từ mét sang cm mà giữ nguyên penalty, có nên mặc định bài toán regularization không đổi không?

[Lời giải: tìm mã 03.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải thích được vì sao thêm penalty, chọn độ mạnh bằng dữ liệu phù hợp và xem scale là một phần pipeline.

[Mục lục phần](../README.md) · [Bài trước](../../03-regression/lessons/03-multiple-features-and-residuals.md) · [Bài tiếp](../../03-regression/lessons/05-regression-metrics.md)
