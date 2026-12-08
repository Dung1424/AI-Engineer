# Bài 06.04 — Feature engineering và permutation importance

## Model có nhận được thông tin hữu ích không

Một model chỉ nhận số bàn không thấy số đơn giao. Tăng số cây hoặc số vòng không làm xuất hiện thông tin bị bỏ ngoài X. Feature engineering chọn/tạo biểu diễn từ các thông tin được phép có ở thời điểm dự đoán.

Ví dụ tỷ lệ hoặc tương tác có thể hữu ích nếu có ý nghĩa. Nhưng dùng thống kê nhãn theo nhóm trên toàn bộ dữ liệu để tạo feature có thể leak. Mọi bước học từ nhãn hoặc dữ liệu cần được đặt trong thiết kế train/CV phù hợp.

## Permutation importance hỏi điều gì

Giữ model đã fit, chấm trên một tập phù hợp, rồi trộn một cột để phá quan hệ của nó với mục tiêu trong các hàng đó. Nếu metric giảm nhiều, model đang dựa vào thông tin cột đó trong điều kiện đang chấm.

Lặp lại vài lần trộn để thấy dao động. Điểm thấp không chứng minh đặc trưng vô ích: một cột khác tương quan có thể thay thế nó. Trộn cũng có thể tạo các tổ hợp không thực tế, cần diễn giải thận trọng.

## Không phải tác động nhân quả

Feature importance cho biết điều về prediction và metric trong bối cảnh model/dữ liệu đó. Nó không chứng minh sửa một thuộc tính ngoài đời sẽ làm kết quả thật đổi bằng một lượng tương ứng.

Nếu dùng importance trên test để quyết định bỏ cột rồi thử lại test nhiều lần, test đã tham gia lựa chọn. Để phát triển đặc trưng, dùng train/validation/CV phù hợp; test giữ cho đánh giá phương án chốt.

## Áp dụng

Lab phần này xem importance trên validation. Đọc tên cột gốc khi đưa permutation_importance vào cả pipeline, và ghi metric đang đo. Sau đó xem các lỗi cụ thể để đặt giả thuyết bổ sung dữ liệu/feature, thay vì chỉ xếp một danh sách điểm và xem đó là lời giải thích đầy đủ.

## Tự làm

**06.04A.** Nếu hai cột gần trùng thông tin, trộn một cột cho score giảm ít có chứng minh cột đó không chứa tín hiệu không?

**06.04B.** Có nên chọn bỏ feature bằng permutation importance trên test rồi báo lại cùng test như chưa dùng tới không?

[Lời giải: tìm mã 06.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Dùng importance như công cụ đặt câu hỏi, hiểu giới hạn và không biến phân tích test thành vòng tune ẩn.

[Mục lục phần](../README.md) · [Bài trước](../../06-validation-and-tuning/lessons/03-hyperparameter-search.md) · [Bài tiếp](../../06-validation-and-tuning/lessons/05-error-analysis.md)
