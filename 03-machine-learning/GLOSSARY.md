# Từ vựng để tra khi gặp

| Từ | Nghĩa trong chặng |
| --- | --- |
| sample, feature, target | Mẫu quan sát, đặc trưng đầu vào, kết quả mục tiêu. |
| label | Nhãn; trong classification là lớp đúng theo định nghĩa đã chọn. |
| parameter / hyperparameter | Trạng thái học từ dữ liệu / cấu hình điều khiển quá trình hoặc dạng model. |
| estimator | Đối tượng thư viện có cách fit; không phải tất cả đều có predict_proba. |
| fit / transform / predict | Học trạng thái / áp biến đổi / tạo dự đoán. |
| preprocessing | Kiểm tra/biến đổi đầu vào trước estimator; các thống kê học phải fit đúng train/fold. |
| baseline | Phương án đơn giản và hợp lệ để so sánh. |
| train / validation / test | Fit / lựa chọn / đánh giá cuối theo thiết kế. |
| leakage | Dùng thông tin không được phép có trong tình huống đánh giá/dự đoán. |
| regression / classification | Dự đoán lượng số / dự đoán lớp đã định nghĩa. |
| score / probability / label | Điểm theo estimator / ước lượng xác suất / quyết định sau quy tắc. |
| threshold | Ngưỡng để tạo hành động/nhãn từ score phù hợp. |
| calibration | Mức phù hợp giữa xác suất dự báo và tỷ lệ xảy ra trên các nhóm, cần dữ liệu đánh giá. |
| cross-validation, fold | Các lượt fit/chấm trên cách chia dữ liệu được phép, và từng phần chia. |
| regularization | Thay mục tiêu/giới hạn học để ưu tiên một số nghiệm hoặc độ linh hoạt. |
| residual | Trong phần hồi quy dùng thật−dự đoán; error ở công thức gradient dùng dự đoán−thật. |
| AP, ROC-AUC | Hai metric ranking khác nhau; AP không mặc định bằng mọi cách tính diện tích PR. |
| model artifact / bundle | File model; bundle giữ thêm preprocessing, threshold, giao ước và phiên bản. |
| inference | Dùng model đã fit cho đầu vào mới; không tự cập nhật trọng số. |
| IID | Giả định mẫu độc lập cùng phân phối; phải xem có phù hợp cách thu dữ liệu không. |

Gặp một chữ mới, mở bài tương ứng để xem tình huống và phép tính; không cần học thuộc bảng trước buổi đầu.
