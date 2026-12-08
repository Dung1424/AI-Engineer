# Bài 07.04 — Bất thường: khác biệt theo model, chưa chắc là lỗi

## Chấm độ khác thay vì nhận nhãn đúng sẵn

Một tập có các điểm quanh 0–1 và một điểm 20. Theo biểu diễn đó, 20 có thể khác rõ. Nhưng nó có thể là lỗi nhập, một khách hiếm hợp lệ hoặc một chế độ vận hành khác. Anomaly score không tự phân biệt các nguyên nhân này.

Có hai tình huống: tìm outlier trong dữ liệu đang có và học một mô hình bình thường để chấm các mẫu mới. Công cụ và cách fit có thể khác; xem estimator hỗ trợ novelty/inference thế nào trước khi dùng.

## Ví dụ công cụ

IsolationForest dựa vào việc các điểm dễ bị cô lập qua các phép chia ngẫu nhiên. Không cần nhãn để fit, nhưng tham số như contamination ảnh hưởng quy tắc gắn nhãn theo điểm. Trong nhiều estimator sklearn, prediction −1 là bất thường và +1 là inlier theo cấu hình, khác quy ước lớp 0/1 của capstone.

Không so điểm thô của hai thuật toán như cùng thang “phần trăm lỗi”. Đọc định nghĩa score_samples/decision_function và hướng điểm của công cụ đã chọn.

## Đánh giá

Nếu có nhãn kiểm tra, đo các lỗi theo mục tiêu. Nếu chưa có, cần lấy mẫu kiểm tra thủ công, xem tỷ lệ cảnh báo và khả năng tạo hành động hữu ích. Đặt ngưỡng để đúng một tỷ lệ cảnh báo không chứng minh tỷ lệ đó là tỷ lệ lỗi thật.

## Áp dụng

Dùng để gợi ý kiểm tra dữ liệu hoặc phát hiện thay đổi, kèm nguồn và quy trình xác nhận. Không tự xóa mọi điểm bị đánh dấu rồi chấm lại trên dữ liệu sạch hơn mà không ghi thay đổi; có thể bạn đã loại chính những trường hợp khó cần phục vụ.

Ở mức đủ dùng, nhận ra bài toán chưa có nhãn và giới hạn của score quan trọng hơn việc thử thật nhiều thuật toán. Mạng nơ ron/autoencoder cho anomaly detection thuộc phần mở rộng sau, không cần ở lab hiện tại.

## Tự làm

**07.04A.** Một điểm bị gắn −1 bởi IsolationForest có phải nhãn needs_follow_up=0 của project không?

**07.04B.** contamination=0.05 có chứng minh chính xác 5% dữ liệu thật là lỗi không?

[Lời giải: tìm mã 07.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt cảnh báo bất thường với lỗi được xác nhận và nêu được cách kiểm tra kết quả phù hợp.

[Mục lục phần](../README.md) · [Bài trước](../../07-unsupervised-learning/lessons/03-pca.md) · [Bài tiếp](../../08-project-and-api/lessons/01-project-architecture.md)
