# Bài 04.03 — Semantic embedding và cùng không gian

## Cùng ý có thể khác từ

Embedding model học biểu diễn cho mục tiêu của nó, có thể giúp nối query và nguồn dùng từ khác. Khả năng tiếng Việt/domain/độ dài phải đo. Không có bảo đảm mọi model hiểu mọi nghĩa.

Index model A thì query phải cùng model/recipe tương thích. Hai model cùng dimension 768 vẫn có thể có hệ tọa độ khác; shape đúng không đủ để trộn.

## Adapter thật trong project

Backend ollama gọi /api/embed với input list và truncate=false. Kiểm tra số vector, chiều, hữu hạn và không 0. Index lưu embedding_model; query cùng tên model và chiều. Prefix query/document nếu model yêu cầu phải được bổ sung theo đúng recipe, không tùy ý dùng cho mọi model.

Tag có thể trỏ phiên bản khác nếu thay ở bên ngoài; hệ thống thật cần định danh/digest và reindex khi phù hợp. Test embedding giả chỉ xác minh hợp đồng HTTP/index, chưa đo semantic retrieval thật.

## Áp dụng

Bộ dev nên có câu đồng nghĩa, mã riêng, tiếng Việt và câu không có đáp án. So lexical/semantic cùng corpus trước khi thêm generator. Nếu không có model local sẵn sàng, core vẫn chạy offline và báo đúng chế độ.

## Tự làm

**04.03A.** Cùng dimension có đủ để trộn embeddings hai model không?

**04.03B.** Đổi embedding model cần xem lại gì?

[Lời giải theo mã 04.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giữ cùng model/recipe cho document và query.

[Mục lục phần](../README.md) · [Bài trước](../../04-embeddings-and-search/lessons/02-cosine-and-zero-vectors.md) · [Bài tiếp](../../04-embeddings-and-search/lessons/04-top-k-hybrid-and-reranking.md)
