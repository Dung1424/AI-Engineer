# Bài 05.02 — Chunking và overlap bằng ví dụ nhỏ

## Vì sao chia đoạn

Một tài liệu dài khó đưa toàn bộ vào mỗi prompt. Chunking tạo đơn vị tìm kiếm/cung cấp evidence. Chunk nhỏ có thể mất điều kiện; chunk lớn có thể chứa nhiều nhiễu. Không có một kích thước chuẩn tốt cho mọi nguồn/model.

Ví dụ text 350 ký tự, max_chars=100, overlap=20: các khoảng [0,100),[80,180),[160,260),[240,340),[320,350). Có 5 chunk, hai chunk liền nhau trùng 20 ký tự, chunk cuối ngắn hơn.

![Năm khoảng chunk trên cùng một trục ký tự](../../figures/chunk-overlap.png)

Ký hiệu [start,end) gồm vị trí start, không gồm end; độ dài bằng end−start. Các dải được đặt trên cùng thước để nhìn phần trùng và giới hạn văn bản gốc.

## Đơn vị của code

Project cắt theo ký tự Unicode, không phải token. Nó có thể cắt giữa từ/câu; đây là baseline dễ kiểm tra offsets, chưa là semantic/token-aware chunker. Tám file mẫu ngắn hiện mỗi file chỉ tạo một chunk; lab dùng chuỗi dài để thấy overlap.

Mỗi chunk giữ document_id, start/end và ID có hash nội dung. Nếu bỏ metadata, khó dẫn người học về đoạn gốc hoặc xác định index đã cũ.

## Áp dụng

Đọc vài chunk cạnh nhau, xem điều kiện/ngoại lệ có bị tách khỏi quy tắc không. Với bảng hoặc tiêu đề, có thể cần chia theo cấu trúc và mang metadata phù hợp. Thử trên dev rồi đo retrieval; không tăng overlap vô hạn vì sẽ nhân ứng viên trùng/nội dung lặp.

## Tự làm

**05.02A.** 350 ký tự, max100, overlap20 tạo bao nhiêu chunk theo ví dụ?

**05.02B.** max_chars=420 có nghĩa chính xác 420 token không?

[Lời giải theo mã 05.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính offset/overlap và nêu được lỗi do cắt đoạn.

[Mục lục phần](../README.md) · [Bài trước](../../05-documents-and-indexing/lessons/01-ingestion-and-metadata.md) · [Bài tiếp](../../05-documents-and-indexing/lessons/03-index-artifacts-and-refresh.md)
