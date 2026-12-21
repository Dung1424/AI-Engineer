# Kế hoạch Mây Knowledge
Bản chỉnh sau review: 5
Trạng thái: **Bản dùng thật local (single-workspace) đã triển khai và nâng cấp lõi RAG; M6 đánh giá độc lập còn mở**

## 1. Đích đến của bản đầu tiên
Mây Knowledge giúp người dùng tải tài liệu của mình, tìm thông tin và nhận câu trả lời tiếng Việt kèm đoạn nguồn có thể mở để đối chiếu. Ứng dụng mở thẳng vào một kho làm việc cục bộ dùng chung (`local-workspace`); hệ thống dùng model thật, không nạp tài liệu mẫu vào luồng sử dụng.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Kho làm việc local dùng chung (`local-workspace`) | Đa người dùng, SSO và chia sẻ liên máy |
| TXT, Markdown, PDF có chữ | OCR và hình ảnh |
| Embedding, rerank tùy chọn và trả lời bằng Workers AI | Chuyển provider tự động |
| Nguồn, phiên bản, lịch sử | Tự động bảo đảm đúng mọi nhận định |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Kho dùng thật | Mở thẳng workspace, tải tài liệu, lập chỉ mục | Phân nhóm doanh nghiệp |
| Hỏi đáp có nguồn | Model thật, trích dẫn, kiểm hồi quy | Kiểm tải production |

### Một hành trình để nghiệm thu
1. Mở ứng dụng và vào thẳng kho tài liệu `local-workspace`.
2. Tải tài liệu, xem nội dung trích xuất và lập chỉ mục.
3. Hỏi bằng lời của mình và nhận câu trả lời có nguồn.
4. Mở nguồn đúng trang, xem các đoạn đã dùng.
5. Cập nhật tài liệu và lập lại chỉ mục tăng dần.
6. Mở lịch sử, phân biệt câu trả lời theo phiên bản cũ.
7. Xóa tài liệu và kiểm tra lịch sử/chỉ mục cập nhật tương ứng.
8. Chạy kiểm thử và đọc giới hạn của bản local.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue và composables"] --> API["API và middleware"]
  API --> Library["LibraryService"]
  API --> Index["IndexingService"]
  API --> Answer["AnswerService"]
  Library --> Repo["Repositories"]
  Index --> Repo
  Answer --> Repo
  Answer --> Retrieval["RetrievalService"]
  Retrieval --> Provider["Embedding, reranker và generation"]
  Index --> Provider
  Answer --> Provider
  Repo --> DB["SQLite"]
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | Giao diện và trạng thái yêu cầu | Không chứa khóa model |
| API/middleware | Hợp đồng HTTP, kiểm Origin, gắn `local-workspace` | Không quyết định nguồn bằng client |
| LibraryService | Đọc file và chia đoạn | Không gọi model trong transaction |
| IndexingService | Xây snapshot vector tăng dần | Chỉ công bố khi revision còn khớp |
| AnswerService | Điều phối hỏi đáp và kiểm nguồn | Model không tự chọn tài liệu ngoài context |
| RetrievalService | Xếp hạng hybrid, rerank và chọn ngữ cảnh | Lọc tài liệu trước khi tìm |
| Providers | Gọi embedding, rerank và model | Không ghi cơ sở dữ liệu |
| Repositories | Lưu và kiểm bất biến | Transaction ngắn |
| create_app | Khởi tạo `local-workspace` và lắp ghép các lớp | Không chứa nghiệp vụ |

## 3. Các mốc
### M0 — Rà soát nền hiện có
**Trạng thái:** completed — 40 test backend nền tảng đã qua.

- Giữ snapshot, lease, idempotency và phân tách lớp.

**Qua mốc:** Baseline chạy được. Commit dự kiến: `feat(rag): complete m0`.

### M1 — Không gian làm việc cục bộ (`local-workspace`)
**Trạng thái:** completed — Đã chuẩn hóa một kho local cố định (`local-workspace`), kiểm Origin/body/headers ở middleware và tự khởi tạo workspace khi mở server.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Vào thẳng giao diện làm việc toàn quyền; giữ kiểm Origin, giới hạn kích thước body và `X-Request-ID`.

**Qua mốc:** Mọi API và UI hoạt động trực tiếp trên `local-workspace`. Commit dự kiến: `feat(rag): complete m1`.

### M2 — Model và truy xuất thật
**Trạng thái:** completed — Đã có hybrid retrieval (BM25 unigram/bigram tổng quát + cứu khớp mã mạnh), reranker Cloudflare tùy chọn, lập chỉ mục tăng dần, đoạn liền kề và ID bằng chứng.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Không tự chuyển sang trích đoạn khi model lỗi.

**Qua mốc:** Có trả lời và từ chối khi thiếu nguồn. Commit dự kiến: `feat(rag): complete m2`.

### M3 — Vòng đời tài liệu
**Trạng thái:** completed — Nguồn theo phiên bản, vô hiệu index và xóa family đã được kiểm.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Tải, thay phiên bản, xóa và vô hiệu chỉ mục.

**Qua mốc:** Nguồn cũ không bị thay nội dung. Commit dự kiến: `feat(rag): complete m3`.

### M4 — Giao diện dùng thật
**Trạng thái:** completed — UI workspace desktop và mobile mở thẳng vào kho tài liệu; không có luồng nạp mẫu.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Bỏ nạp mẫu, chọn provider và câu hỏi dựng sẵn.

**Qua mốc:** Luồng chính dùng tài liệu người dùng. Commit dự kiến: `feat(rag): complete m4`.

### M5 — Kiểm thử hồi quy
**Trạng thái:** completed — 79 test backend, 16 test frontend; lint ruff, build frontend và kiểm model thật (embedding, reranker, generation) đã chạy.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Kiểm nguồn, phiên bản, revision, Origin/giới hạn body, lỗi model và build.

**Qua mốc:** Các kiểm tra bắt buộc qua. Commit dự kiến: `feat(rag): complete m5`.

### M6 — Đánh giá chất lượng độc lập
**Trạng thái:** in_progress — Đã mở rộng tới cẩm nang dài và đối chứng model; có lỗi được giữ trong báo cáo, holdout độc lập và kiểm tải chưa xong.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Tập câu hỏi độc lập, đúng nguồn, đủ ý và từ chối.

**Qua mốc:** Báo cáo kết quả và giới hạn trung thực. Commit dự kiến: `feat(rag): complete m6`.

### M7 — Tài liệu và app học
**Trạng thái:** completed — Đồng bộ mục đích, luồng liên tục, kiến trúc, kế hoạch và lệnh chạy.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Giải thích toàn bộ luồng trong một trang.

**Qua mốc:** Tài liệu khớp code thực tế. Commit dự kiến: `feat(rag): complete m7`.

## Cải tiến tài liệu dài ngày 14/12/2026

- File mới được chia theo mục/đoạn/câu; file và trích dẫn cũ giữ nguyên.
- Cosine + BM25, gộp RRF tại backend; tối đa hai đoạn liền kề trong cùng tập tài liệu đã lọc.
- Model chọn ID bằng chứng, backend lấy quote nguyên văn; từ chối thì bỏ mọi ý kèm theo.
- Cache query vector 5 phút, số đo embedding/xếp hạng/headers/body/token và thời gian chờ trên UI.
- Qwen 3.8 27B với `reasoning_effort=low` được chọn theo đối chứng ca khó. Độ trễ và chi phí vẫn cần theo dõi.
- Kết quả và các lần không đạt nằm trong [Báo cáo tài liệu dài](LONG_DOCUMENT_REPORT.md). M6 tiếp tục mở.

## Nâng cấp lõi RAG ngày 15/12/2026

- Bỏ hardcode miền dữ liệu (`room_`) trong BM25; chuyển sang bộ tách từ tổng quát gồm unigram + bigram liền kề trong cùng mệnh đề, giữ mã định danh và mốc giờ (`MAY-1003`, `HD-2026-09`, `14:20`).
- Bổ sung cổng cứu khớp mã/từ khóa mạnh (`lexical_match_flags`) để đoạn trùng mã chính xác không bị ngưỡng cosine thuần loại nhầm trong chế độ hybrid, đồng thời vẫn từ chối câu hỏi nhiễu.
- Mở rộng `chunking.py` nhận diện tiêu đề cấu trúc cho cả TXT/PDF (`Chương`, `Mục`, `Điều`, đánh số `1.1`, tiêu đề in hoa); cải thiện `evidence_spans` giữ nguyên dòng bảng, tránh cắt nhầm chữ viết tắt và khử trùng theo ngữ cảnh tài liệu/trang/mục.
- Triển khai lập chỉ mục tăng dần (`section_path_and_text_v2`): tái sử dụng vector từ snapshot gần nhất cho các chunk không đổi khi cùng model/recipe.
- Thêm Cloudflare Neural Reranker tùy chọn (`@cf/baai/bge-reranker-base`, tắt mặc định `RAG_RERANKER_ENABLED=false`), hỗ trợ cả thang xác suất `[0, 1]` và logit, tự fallback về RRF khi gặp lỗi tạm thời.
- Chuẩn hóa `migration_head()` động theo Alembic, `RAG_ALLOWED_HOSTS`, header `Retry-After` cho 429/503 và nạp CA bundle môi trường (`SSL_CERT_FILE` / `REQUESTS_CA_BUNDLE`) khi kết nối qua HTTPS proxy.
- Gỡ lớp đăng nhập/tài khoản để chạy trực tiếp trên kho local `local-workspace`, giữ nguyên 100% pipeline RAG, phiên bản tài liệu và các cơ chế kiểm nguồn.
