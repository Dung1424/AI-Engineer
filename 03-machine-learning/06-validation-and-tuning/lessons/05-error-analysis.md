# Bài 06.05 — Phân tích lỗi, lát cắt và cách cải thiện có bằng chứng

## Một score chung không nói lỗi nằm ở đâu

Giả sử model có F1=0.7. Cần xem các FN, FP và những dự báo tự tin sai. Với project ticket, lập bảng ticket_id, bốn đặc trưng, nhãn thật, xác suất và nhãn dự đoán. Sắp lỗi theo độ lệch |p−y| để tìm ví dụ cần đọc trước.

Project xuất toàn bộ lỗi test vào errors.csv và bảng metric theo channel. Đây là phân tích sau khi chấm phương án chốt. Nếu dùng nó để sửa model, coi đó là một vòng phát triển mới và không lặp báo cùng test như độc lập hoàn toàn.

## Đọc theo nhóm kèm kích thước

Một kênh có 5 mẫu và một kênh có 500 mẫu không cho cùng mức bằng chứng. Báo count, tỷ lệ dương, precision/recall/F1 cùng nhau. Nhóm không có lớp dương không cho cùng khả năng diễn giải recall/AUC như nhóm có đủ hai lớp.

Các nhóm nên được chọn theo mục tiêu sử dụng, không chỉ tìm nhóm nào score đẹp. Nhóm chưa xuất hiện trong dữ liệu cần được ghi là chưa đánh giá.

## Từ lỗi tới giả thuyết

Nếu sai tập trung ở dữ liệu thiếu, kiểm tra nguồn và cách điền. Nếu sai khi ticket có nhiều lịch sử liên hệ, xem có thiếu thông tin hoặc phân phối khác. Nếu nhãn mâu thuẫn trên các mẫu tương tự, kiểm tra quy trình gắn nhãn trước khi đổi thuật toán.

Một thay đổi nên gắn với giả thuyết có thể kiểm tra, giữ cách đánh giá phù hợp và ghi kết quả. Không chép tay vài dự đoán cho đẹp rồi kết luận model đã tốt.

## Mốc đủ dùng

Chọn ít nhất 10 lỗi nếu có đủ; nếu ít hơn, xem tất cả và ghi lý do. Với mỗi lỗi, ghi quan sát, giả thuyết và bước kiểm tra tiếp. Bạn không cần tìm một lời giải thích chắc chắn cho mọi lỗi, nhưng cần phân biệt điều thấy trong dữ liệu với suy đoán về nguyên nhân.

## Tự làm

**06.05A.** Một nhóm 3 mẫu có accuracy=100%. Có đủ cơ sở nói nhóm này chắc chắn tốt hơn nhóm 300 mẫu accuracy=90% không?

**06.05B.** Sau khi đọc lỗi test và sửa feature, điều gì cần được ghi rõ khi báo kết quả vòng tiếp?

[Lời giải: tìm mã 06.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tạo được bảng lỗi/lát cắt và đề xuất bước cải thiện có giả thuyết, không chỉ đổi model theo cảm giác.

[Mục lục phần](../README.md) · [Bài trước](../../06-validation-and-tuning/lessons/04-feature-inspection.md) · [Bài tiếp](../../07-unsupervised-learning/lessons/01-kmeans.md)
