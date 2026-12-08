# Bài 05.03 — Index, artifact và cập nhật tài liệu

## Luồng lập chỉ mục riêng

Đọc nguồn→chunk→biểu diễn→lưu index. Với TF-IDF, lưu vocabulary/IDF cùng chunks và phiên bản sklearn. Lúc nạp, khôi phục thống kê đã lưu rồi transform chunks để dựng ma trận; không fit lại bằng query.

Với backend embedding, lưu vectors, embedding model và chunks. Query phải dùng cùng không gian. Project dùng JSON để đọc được cấu trúc, chưa cần vector database ngoài hoặc pickle chứa object thực thi.

## Index không tự mới theo file nguồn

Sửa một file Markdown không tự sửa artifact đã nạp trong API. Chạy index lại, kiểm tra fingerprint và khởi động lại service. Model chat không cần train lại chỉ vì corpus thay đổi, nhưng cần đánh giá hệ thống sau cập nhật.

Ghi file tạm rồi replace giúp tránh nhìn một file viết dở trong luồng học đơn. Hệ nhiều tiến trình/phiên bản thật còn cần cơ chế triển khai/rollback phù hợp; file tạm cố định không tự là hệ cập nhật đồng thời hoàn chỉnh.

## Áp dụng

So corpus fingerprint và index fingerprint để truy phiên bản. Muốn xóa tài liệu, phải xóa cả chunk/vector liên quan và đánh giá lại, không chỉ ẩn tên file nguồn. API hiện nạp một lần, không có hot reload.

## Tự làm

**05.03A.** Sửa file nguồn có tự đổi index đang được API giữ không?

**05.03B.** Vì sao query không được fit lại TF-IDF?

[Lời giải theo mã 05.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Truy được nguồn→artifact→service và cập nhật có phiên bản.

[Mục lục phần](../README.md) · [Bài trước](../../05-documents-and-indexing/lessons/02-chunks-and-overlap.md) · [Bài tiếp](../../05-documents-and-indexing/lessons/04-vector-stores-and-access.md)
