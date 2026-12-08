# Bài 04.04 — Top-k, hybrid và reranking

## K ứng viên không là K bằng chứng đúng

Top-3 vẫn có thể gồm ba đoạn không liên quan. Tăng k có thể tăng recall nhưng làm context nhiễu/dài. Reranker chấm lại tập ứng viên, ví dụ 20→3; nếu đoạn đúng không nằm trong 20, nó không tự xuất hiện.

Hybrid kết hợp lexical/semantic cần thiết kế vì hai score không mặc định cùng thang. Rank fusion có thể dùng thứ hạng thay cho cộng score trực tiếp, nhưng vẫn cần đánh giá.

## Metadata và quyền truy cập

Filter phiên bản/ngôn ngữ/phạm vi quyền trước khi đưa nội dung vào context. Đừng gửi tài liệu không được phép xem rồi chỉ dặn model giữ bí mật. Project có corpus giả lập public, chưa có ACL nhiều người dùng hoặc hybrid/reranker.

Query rewrite cho câu nhiều lượt có thể giúp rõ chủ thể nhưng cũng đổi nghĩa. Core single-turn chưa lưu/rewrite lịch sử. Khi mở rộng phải thêm bộ câu nhiều lượt, không chỉ nối hết chat.

## Áp dụng

Nếu đoạn đúng thường đứng hạng 5–10, rerank đáng thử. Nếu nguồn không có hoặc chunk cắt mất điều kiện, sửa tầng đó trước. Mỗi lớp mới cần giả thuyết đo được và chi phí, không thêm vì sơ đồ người khác có.

## Tự làm

**04.04A.** Reranker có lấy được đoạn ngoài candidate set không?

**04.04B.** Top-3 có bảo đảm ba đoạn đều liên quan không?

[Lời giải theo mã 04.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đặt top-k/filter/rerank vào đúng tầng và nêu giới hạn core.

[Mục lục phần](../README.md) · [Bài trước](../../04-embeddings-and-search/lessons/03-semantic-model-and-vector-space.md) · [Bài tiếp](../../05-documents-and-indexing/lessons/01-ingestion-and-metadata.md)
