# Bài 05.01 — Ingestion: từ file nguồn tới tài liệu có danh tính

## Đọc được file chưa chắc đọc đúng nội dung

Ingestion lấy nội dung và metadata từ nguồn. Project chỉ nhận Markdown UTF-8 cục bộ; không có parser PDF, OCR, crawler web hoặc tự chạy file tải về. Văn bản mất bảng/cột/đơn vị khi parse có thể khiến câu trả lời sai dù retrieval đúng một đoạn.

Mỗi tài liệu có document_id là đường dẫn tương đối và text. Với nguồn thật còn cần phiên bản, thời điểm hiệu lực, trang/section, quyền truy cập và nguồn gốc. Đừng mất những thông tin này khi biến mọi thứ thành một chuỗi dài.

## Một thay đổi cần truy được

Nếu hai file có chính sách 14 và 21 ngày nhưng không có phiên bản/hiệu lực, generator có thể gặp mâu thuẫn. Cần chọn phiên bản được phép dùng, không kỳ vọng model tự biết file nào mới.

Code sắp thứ tự file ổn định, từ chối file rỗng và symlink, băm corpus để phát hiện nội dung thay đổi. Hash giúp truy vết, không tự xác thực quyền tác giả hoặc nội dung đáng tin.

## Áp dụng

Mở vài tài liệu sau ingestion, đối chiếu số/ngày/điều kiện với file gốc. Trước khi thay embedding model, kiểm tra thông tin cần trả lời có thật sự còn trong text được index hay đã mất ngay từ parser.

## Tự làm

**05.01A.** Parser làm mất đơn vị “mỗi ngày” có thể gây lỗi dù retrieval đúng file không?

**05.01B.** Hash nội dung có chứng minh chính sách là thật không?

[Lời giải theo mã 05.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giữ danh tính/nguồn/phiên bản và kiểm tra chất lượng text sau đọc.

[Mục lục phần](../README.md) · [Bài trước](../../04-embeddings-and-search/lessons/04-top-k-hybrid-and-reranking.md) · [Bài tiếp](../../05-documents-and-indexing/lessons/02-chunks-and-overlap.md)
