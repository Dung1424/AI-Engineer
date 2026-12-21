# Kiến trúc Mây Knowledge

Ứng dụng có một frontend Vue 3/TypeScript và một backend FastAPI. SQLite lưu workspace cục bộ cố định (`local-workspace`), văn bản tài liệu theo phiên bản, chunks, vector snapshot và lịch sử câu hỏi. Cloudflare Workers AI cung cấp embedding BGE-M3, reranker tùy chọn BGE-Reranker-Base và model Qwen 3.8 27B. Frontend mở thẳng vào màn làm việc toàn quyền và không chứa API token hay truy cập trực tiếp database/provider.

## Các lớp

| Thư mục | Thành phần | Trách nhiệm |
| --- | --- | --- |
| frontend/src/App.vue | Gốc giao diện | Mount trực tiếp màn làm việc `KnowledgeWorkspace` |
| frontend/src/KnowledgeWorkspace.vue | Màn làm việc | Kết hợp kho, hỏi đáp, nguồn, upload và quản lý phiên bản |
| frontend/src/composables | useLibrary / useQuestions | Trạng thái bất đồng bộ, retry, lịch sử |
| frontend/src/components | Reader/Answer/Sidebar/Index/Upload | Hiển thị và thao tác UI |
| frontend/src/services/api.ts | api | Giao tiếp HTTP với `/api/v1` và chuẩn hóa lỗi |
| backend/src/document_rag/api | routes, middleware | Schema HTTP, kiểm Origin, giới hạn body, gắn `local-workspace` |
| services/library.py | LibraryService | Parse/chunk ngoài transaction; nhập hoặc thay phiên bản |
| services/indexing.py | IndexingService | Đọc snapshot, tái dùng vector chưa đổi, tạo embedding phần mới và publish |
| services/retrieval.py | RetrievalService | Cosine + BM25, RRF, reranker tùy chọn, đoạn liền kề và budget context |
| services/ranking.py | lexical_scores / lexical_match_flags / fused_ranking | Từ khóa tổng quát (unigram + bigram + mã định danh/giờ), gộp RRF và nhận diện khớp mạnh tại backend |
| services/answering.py | AnswerService | Reserve, retrieval, generation, validate, finalize |
| providers/cloudflare.py | CloudflareEmbedder / CloudflareReranker / CloudflareGenerator | Hợp đồng embedding, rerank và trả lời theo claims |
| providers/cloudflare_client.py | CloudflareClient | HTTP, proxy, timeout, envelope, giới hạn đồng thời |
| repositories | Library/Index/QuestionRepository | Truy vấn theo `local-workspace`, transaction và các điều kiện ghi |
| main.py | create_app | Khởi tạo `local-workspace`, lắp ghép dependency và vòng đời HTTP client/DB |

API gọi service; service sử dụng repository/provider. Repository chỉ biết SQLite và bất biến dữ liệu, không gọi mạng. Provider không ghi database. Domain chứa request/response/schema và lỗi công khai. Adapter lexical/semantic/generation cũ tồn tại để đối chứng, không là luồng mặc định.

## Luồng liên tục

Mở ứng dụng → backend gắn `request.state.owner_id = "local-workspace"` (được đảm bảo tồn tại khi khởi động) → tải file → kiểm file/chuẩn hóa theo trang → chia theo mục/đoạn/câu, tối đa 800 ký tự và overlap tối đa 120 ký tự, giữ nguyên văn bản → lưu văn bản/hash/vị trí → tăng revision kho.

Lập chỉ mục → đọc chunks hiện hành, revision và vector của snapshot gần nhất → tái sử dụng vector của các chunk chưa đổi nếu khớp backend/model/recipe (`section_path_and_text_v2`), chỉ gửi các chunk mới đến embedding ngoài transaction → nhận vector hữu hạn, kiểm đủ và đúng thứ tự → khóa ghi ngắn, kiểm revision/active index → công bố snapshot hoặc báo kho đã đổi. Vector và recipe lưu SQLite, chưa dùng vector database.

Hỏi → kiểm nguồn thuộc `local-workspace` → kiểm index còn mới → reserve theo `request_id` → embedding câu hỏi bằng đúng model trong recipe → lọc tài liệu trước tìm → cosine và BM25 (unigram + bigram) mỗi bên tối đa 20 ứng viên → gộp RRF → nếu bật `RAG_RERANKER_ENABLED=true`, gọi Cloudflare reranker (`@cf/baai/bge-reranker-base`) xếp hạng lại nhóm ứng viên đầu (lỗi tạm thời tự fallback về RRF và ghi diagnostics) → chọn top-k đoạn chính (nhận đoạn đạt ngưỡng cosine hoặc khớp mã/từ khóa mạnh), bổ sung tối đa 2 đoạn liền kề cùng tài liệu/trang → giới hạn ngữ cảnh → không có context thì báo thiếu nguồn → có context thì backend cấp mã cho từng câu/dòng bằng chứng (giữ dòng bảng, không cắt chữ viết tắt, khử trùng theo ngữ cảnh tài liệu/trang/mục) → model trả claims và `evidence_ids` → kiểm schema/ID → ánh xạ quote nguyên văn tại backend → ánh xạ nguồn từ DB → kiểm revision/attempt một lần nữa trong transaction → lưu và trả UI.

Thay phiên bản → giữ nguyên text/chunks cũ, đánh dấu cũ không còn hiện hành, tạo phiên bản mới cùng `family_id` → tăng revision → index cũ không dùng để hỏi tiếp. Lịch sử cũ vẫn có nguồn đúng thời điểm. Xóa tài liệu xóa cả family và lượt hỏi đã truy xuất bất kỳ phiên bản nào.

## Các bảo đảm và giới hạn

Middleware kiểm `Origin` theo allowlist local cho mọi thao tác ghi, giới hạn dung lượng request body, gắn `X-Request-ID`, `Cache-Control: no-store` và `X-Content-Type-Options: nosniff`. Ứng dụng dùng chung một workspace cục bộ `local-workspace`, không có lớp tài khoản hay đăng nhập.

Reserve → mạng → finalize giữ transaction ngắn. Lease hỗ trợ phục hồi lượt bị ngắt; attempt token chặn kết quả cũ. Revision/index fencing chặn kết quả dựa trên kho đã đổi.

Kiểm quote chứng minh bằng chứng nằm trong context, không chứng minh diễn giải của model được suy ra hợp lý. Context budget tính ký tự, không phải tokenizer chính xác. Mỗi câu hỏi độc lập; chưa có conversation memory, OCR hay hạ tầng nhiều instance. Reranker qua Cloudflare là tùy chọn tắt mặc định (`RAG_RERANKER_ENABLED=false`).

Migration 0002 thêm cột phiên bản tài liệu (`family_id`, `version`, `is_active`) và chỉ mục `uq_active_family`, không drop/recreate bảng tài liệu. CLI và startup kiểm tra revision động theo `migration_head()` của Alembic và sao lưu SQLite bằng backup API trước khi nâng schema cũ.

## Tài liệu dài và thời gian xử lý

File mới chia tại ranh giới mục (hỗ trợ cả Markdown `#` và tiêu đề cấu trúc TXT/PDF) và ưu tiên đoạn/câu, tránh bắt đầu giữa từ. `section_path` được suy ra từ văn bản canonical để giữ tên mục kể cả với dữ liệu đã nhập trước đây. Không sửa text, chunk ID hoặc offset đã lưu của các nguồn cũ. Khi lập lại chỉ mục, chỉ các chunk chưa có vector khớp recipe/model (`section_path_and_text_v2`) mới phải gọi embedding; câu hỏi dùng cùng model đã ghi trong recipe.

RRF là gộp hạng từ hai tín hiệu tại backend, không thêm lời gọi AI; khi bật `RAG_RERANKER_ENABLED=true`, Cloudflare reranker chạy thêm trên nhóm ứng viên đầu và tự fallback về RRF khi gặp lỗi tạm thời. Đoạn liền kề chỉ lấy trong tập tài liệu đã lọc, cùng document/page, tối đa hai đoạn và không vượt tổng budget. TF-IDF đối chứng giữ cách tìm cosine cũ để benchmark không âm thầm đổi ý nghĩa.

Embedding câu hỏi được cache tối đa 256 vector trong 5 phút, key gồm hash câu hỏi/model/recipe/dimension. Cache không chứa câu trả lời hoặc dữ liệu kho; không bỏ qua kiểm bộ lọc tài liệu, index hoặc revision. Không giữ writer lock khi gọi mạng.

Mỗi lượt có diagnostics riêng: thời gian embedding, cache hit, xếp hạng local, thời gian HTTP đến headers, đọc body và token usage do provider trả. Headers timing gộp mạng/proxy/chờ phía provider, không chứng minh riêng queue hoặc inference. HTTP được đọc có quan sát headers nhưng câu trả lời vẫn chỉ xuất sau kiểm nguồn, không streaming nội dung chưa xác minh.

Model chọn ID của câu/dòng do backend cấp, không tự chép lại quote. Backend ánh xạ bằng chứng về chunk thật, loại ý trùng nguyên văn và giới hạn ba ý. Việc ID hợp lệ vẫn chưa chứng minh mọi claim được suy ra đúng; kiểm thử ranh giới thời gian và diễn giải chính sách vẫn cần thiết.
