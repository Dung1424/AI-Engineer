# HTTP API

Base /api/v1; OpenAPI tại /api/docs. Không có endpoint nạp mẫu.

## Phiên và CSRF
GET /auth/me trả user (hoặc null) và csrf_token, tạo pre-session khi cần.
POST /auth/register nhận email/name/password; POST /auth/login nhận email/password.
POST /auth/logout thu hồi phiên và tạo pre-session mới.
Mọi write cần Origin hợp lệ và X-CSRF-Token khớp phiên. Sau đăng ký/đăng nhập/đăng xuất phải dùng token mới từ response. Cookie rag_auth_session có HttpOnly, SameSite=Strict, path=/api; chỉ bật Secure khi triển khai HTTPS bằng RAG_COOKIE_SECURE=true.

## Kho tài liệu
- GET /system: cấu hình công khai (gồm `retrieval_recipe`, `chunking_recipe`, `reranker_enabled`, `reranker_model`), không inference.
- GET /workspace: revision, số tài liệu/đoạn đang dùng và index.
- GET /documents: các phiên bản hiện hành.
- POST /documents/upload: multipart file; trùng nội dung hiện hành thì trả duplicate=true, không tăng revision.
- POST /documents/{id}/versions: multipart file, tạo bản mới từ phiên bản hiện hành. Bản cũ giữ nguyên để mở nguồn lịch sử.
- GET /documents/{id}: text theo trang và chunks. Chủ kho đọc được bản cũ.
- DELETE /documents/{id}: xóa cả họ phiên bản và câu hỏi có nguồn liên quan.
- POST /indexes với {}: lập chỉ mục tăng dần (tái dùng vector cũ khớp recipe/model, chỉ embed phần mới), publish khi revision khớp và trả thêm `reused_chunks`, `embedded_chunks`.

Tất cả tài liệu/câu hỏi đều cần đăng nhập và lọc owner ở backend. ID ngoài quyền trả cùng 404 như ID không tồn tại. Dữ liệu cũ thuộc cookie ẩn danh được giữ nhưng không tự chuyển quyền.

## Hỏi và lịch sử
POST /questions: question, request_id, document_ids (mặc định toàn kho), top_k mặc định 3, min_score mặc định 0.18.
Không cần gửi mode; backend chọn Cloudflare. API chặn tfidf/extractive/ollama/sentence_transformers nếu chưa bật offline modes.
POST /search: cùng câu hỏi và bộ lọc, trả retrieved/context_ids, không gọi bộ sinh.
GET /questions?offset=0&limit=20, GET /questions/{id}, DELETE /questions/{id}.

Response câu trả lời có answer, abstained, claims (text + bằng chứng nguyên văn do backend ánh xạ từ evidence_ids), citations (nguồn thật), retrieved, context_ids, index_id, corpus_revision, parameters, trace và diagnostics. Evidence có thêm section_path và source_type (ranked/adjacent). Lịch sử không tự trở thành trí nhớ hội thoại.

request_id dùng lại với đúng payload/index cho phép replay hoặc retry lượt lỗi. Đổi payload/index với cùng key trả 409; gửi lại sau thay kho cần tạo key mới. Mỗi kho tối đa một câu hỏi đang có lease.

Lỗi trả error.code/message/request_id, không trả nội dung upstream. 401 cần đăng nhập, 403 Origin/CSRF, 404 ngoài quyền, 409 xung đột snapshot/key, 413 file quá lớn, 422 input/quota/mode, 429 auth rate limit (kèm `Retry-After: 60`), 503 provider/grounding/busy (kèm `Retry-After: 1`).

## Truy xuất dài và chẩn đoán

top_k là số đoạn chính, không phải tổng số đoạn model nhận. Với embedding neural, có thể thêm tối đa hai đoạn liền kề; mọi đoạn phải cùng phạm vi đã lọc quyền, tổng context không quá 8 nguồn và không vượt budget. source_type phân biệt nguồn được xếp hạng với nguồn liền kề.

diagnostics.retrieval có method, candidate_count, context_count, adjacent_count, lexical_rescued_count, query_cache_hit, query_embedding_ms, ranking_ms, và (khi bật reranker) reranker_status, reranker_model, reranker_ms, reranked_count. diagnostics.generation có prompt_version, headers_ms, body_read_ms, http_total_ms, claim_count, output_chars và usage nếu provider cung cấp. Không điền token giả khi provider thiếu số đo. Lịch sử cũ có thể không có diagnostics.

Payload model là chi tiết nội bộ: source spans có ID ngắn; response model dùng evidence_ids. Public response vẫn có claims.evidence gồm chunk_id/quote để frontend mở nguồn như trước. Thay đổi này không yêu cầu frontend hoặc người dùng tự tạo evidence IDs.
