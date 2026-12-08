# Bài 01.04 — fit, predict, tham số và siêu tham số

## Hai thời điểm khác nhau

`fit(X_train,y_train)` tìm trạng thái model từ dữ liệu. Với LinearRegression, trạng thái gồm các hệ số và intercept. `predict(X_new)` áp trạng thái đó cho những hàng mới. Nếu chưa fit mà predict, nhiều estimator scikit-learn sẽ báo chưa được huấn luyện.

Các hệ số được tìm từ dữ liệu gọi là tham số học được. Lựa chọn như độ sâu tối đa của cây, số lá tối thiểu hoặc hệ số regularization do cấu hình quá trình học gọi là siêu tham số. Chúng vẫn cần được chọn bằng một quy trình đánh giá, không thử theo test vô hạn.

## Ví dụ theo dõi trạng thái

Fit một đường thẳng trên x=[1,2,3], y=[3,5,7] cho coef gần 2, intercept gần 1. Đưa x=4 vào predict được 9. Gọi predict với 5 cho 11 không làm coef tự đổi thành một số khác.

Một lần fit mới có thể thay trạng thái cũ. Các API như partial_fit là cách cập nhật tăng dần riêng mà chỉ một số estimator hỗ trợ; không mặc định mọi lần fit đều cộng thêm kiến thức vào model trước đó.

## transform là gì

Một scaler có fit để học mean/std, transform để áp phép đổi đã học. Nó không phải classifier. Pipeline có thể nối transformer với estimator: gọi fit sẽ fit các phép biến đổi trên train rồi fit model; gọi predict sẽ chỉ transform và dự đoán.

## Áp dụng

Khi đọc code, khoanh những dòng làm dữ liệu hoặc trạng thái thay đổi. Những dòng fit thuộc quá trình học/lựa chọn; những dòng predict/transform dùng trạng thái đã có. Việc tách rõ giúp phát hiện model vô tình fit lại trên dữ liệu đánh giá hoặc request API.

Điều chỉnh một siêu tham số có thể khiến cần fit lại; chỉ đổi ngưỡng quyết định trên cùng các điểm xác suất không nhất thiết đổi model bên dưới. Phần phân loại sẽ phân tích trường hợp đó.

## Tự làm

**01.04A.** coef_ của hồi quy và max_depth của cây thuộc hai nhóm nào?

**01.04B.** StandardScaler.transform trên test có được tính lại mean từ test không?

[Lời giải: tìm mã 01.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc được những dòng nào học trạng thái, những dòng nào chỉ áp dụng, và phân biệt tham số với siêu tham số.

[Mục lục phần](../README.md) · [Bài trước](../../01-foundations/lessons/03-types-of-learning.md) · [Bài tiếp](../../01-foundations/lessons/05-first-model.md)
