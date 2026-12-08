# Bài 06.03 — Grid search, metric lựa chọn và đọc kết quả

## Một lưới là một tập thí nghiệm định trước

Giả sử LogisticRegression có C=[0.1,1,10], mỗi cấu hình được chấm 4 fold. Có 12 lượt fit fold, sau đó refit cấu hình được chọn nếu refit=True. Refit này mặc định trên dữ liệu đưa vào search, không tự có nghĩa được phép dùng test.

Với hai tham số có 2 và 3 giá trị, số tổ hợp là 6, không phải 5. Lưới quá lớn tốn thời gian và tăng mức lựa chọn theo nhiễu. RandomizedSearchCV có thể giới hạn số cấu hình thử, nhưng vẫn cần metric/cách chia phù hợp.

## Metric dùng để chọn phải được khai báo

Capstone chọn average_precision vì muốn so khả năng ranking trong bài nhị phân. Sau đó threshold chọn riêng trên validation bằng F1. Metric lựa chọn và metric cuối được ghi trong report để người đọc biết model đang được ưu tiên cho điều gì.

Một số sklearn scorer dùng giá trị âm cho loss vì quy ước search tối đa score. `neg_mean_absolute_error=-2` tốt hơn −5 vì tương ứng MAE 2 nhỏ hơn 5. Đừng đổi dấu tùy tiện rồi chọn ngược.

## Đọc độ ổn định

So mean, std của fold và train score. Chênh mean rất nhỏ chưa đủ để kết luận model A luôn hơn B; cần xét dao động, kích thước mẫu, thời gian và tiêu chí phục vụ. Std fold không tự là khoảng tin cậy độc lập.

## Luồng áp dụng

Đặt lưới nhỏ, estimator/pipeline, CV và scorer; chạy search trên train; đọc cv_results_; chốt phương án theo quy tắc; dùng validation cho bước đã thiết kế. Test không dùng để chọn họ model, số tham số hoặc threshold.

Nếu sau đánh giá cuối phát hiện vấn đề, có thể quay lại phát triển, nhưng cần thừa nhận test cũ đã cung cấp thông tin và thiết kế lần đánh giá tiếp phù hợp.

## Tự làm

**06.03A.** Một grid có 3 giá trị C, 2 lựa chọn class_weight và 4 fold. Có bao nhiêu fit fold trước refit?

**06.03B.** Hai score neg_MAE là −3 và −8, chọn số nào khi muốn MAE thấp hơn?

[Lời giải: tìm mã 06.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được chi phí một grid, chọn đúng hướng scorer và đọc được bảng kết quả trước khi chốt.

[Mục lục phần](../README.md) · [Bài trước](../../06-validation-and-tuning/lessons/02-cross-validation.md) · [Bài tiếp](../../06-validation-and-tuning/lessons/04-feature-inspection.md)
