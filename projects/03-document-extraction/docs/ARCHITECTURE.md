# Kiến trúc và luồng xử lý — Repo 03 (Mây Documents)

Hệ thống tách bạch ba tầng: **đọc chữ & bố cục (Parsing/OCR)**, **trích xuất hybrid có bằng chứng (`line_id`)**, và **kiểm tra nghiệp vụ xác định + phê duyệt chứng từ (Human-in-the-Loop)** trên một không gian làm việc local cố định (`local-workspace`).

## Sơ đồ các lớp

```mermaid
flowchart TD
    UI["Vue 3: Source/BBox Overlay, Review & Export"] --> API["FastAPI: Origin/Limit Middleware & Routes"]
    API --> DOC["DocumentService"]
    DOC --> PARSER["ParsingService: subprocess PDF/DOCX/OCR"]
    DOC --> EXT["Extraction: Rules + CloudflareExtractor (line_id)"]
    DOC --> VAL["Validation: Decimal, ngày VN, MST, line items"]
    DOC --> REPO["DocumentRepository: revision, duplicate check, audit"]
    REPO --> DB[("SQLite + Alembic")]
```

`main.py` là composition root lắp ghép database, `CloudflareClient`/`CloudflareExtractor`, `ParsingService`, `DocumentRepository` và `DocumentService`, đồng thời kiểm tra revision động qua `migration_head()` và đóng HTTP client khi tắt.

## Luồng 1: tiếp nhận, đọc file và trích xuất hybrid

1. Mở ứng dụng vào thẳng `local-workspace`: `RequestMiddleware` gắn `request.state.owner_id = "local-workspace"`, kiểm `Origin` hợp lệ với các request ghi, giới hạn dung lượng body và gắn các header bảo mật (`X-Request-ID`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`).
2. Upload nhận **PDF, DOCX, TXT, MD, PNG, JPEG** (tối đa 4 MiB) cùng `kind` (`auto`, `invoice`, `contract`).
3. `ParsingService` kiểm chữ ký bytes và chạy `parser_worker.py` trong subprocess cô lập (tối đa 2 tác vụ đồng thời, timeout 90s):
   - TXT/MD: đọc UTF-8 chuẩn hóa NFC.
   - DOCX: đọc XML bằng thư viện chuẩn (`zipfile` + `ElementTree`), giới hạn XML giải nén 10 MiB chống zip bomb, giữ cả đoạn văn lẫn bảng.
   - PDF: `pypdf` cho trang có chữ; trang scan/ảnh gọi `PaddleOCR` khi bật và lưu kèm kích thước trang `width`/`height` + tọa độ `box` từng dòng.
4. `extract_document` chạy ngoài transaction SQLite:
   - Đánh số từng dòng nguồn `L1..Ln`.
   - Chạy bộ quy tắc xác định (`extract_fields`, `extract_line_items_rules`, `classify_document_rules`).
   - Khi `INTAKE_EXTRACTION_MODE=hybrid` và đã cấu hình Cloudflare Workers AI, `CloudflareExtractor` gửi các dòng `L1..Ln` để tự phân loại và trích trường + `line_items` kèm `evidence_line_ids`.
   - Backend đối chiếu quy tắc và LLM: khớp nhau → `hybrid_agreed`; LLM bổ sung có `evidence_line_ids` hợp lệ → `llm`; LLM thiếu bằng chứng → loại bỏ (`ungrounded`); mâu thuẫn → giữ cả hai nguồn và để trống cho người duyệt chọn. Lỗi mạng/hết quota ngày `4006` tự fallback về `rules` và ghi rõ vào `extraction_meta`.
5. `DocumentRepository.create` mở transaction ghi ngắn `BEGIN IMMEDIATE`, lưu tài liệu + `fields` + `line_items` + sự kiện `extracted`, rồi chạy `validate_fields` kèm kiểm trùng nghiệp vụ hóa đơn `(số hóa đơn, MST/bên bán)` trong cùng kho.

## Luồng 2: đối chiếu, phê duyệt/từ chối và xuất dữ liệu

```mermaid
stateDiagram-v2
    [*] --> needs_review: Đọc và trích xuất
    needs_review --> needs_review: Lưu bản đối chiếu
    needs_review --> approved: Phê duyệt (đủ điều kiện kiểm tra)
    needs_review --> rejected: Từ chối kèm lý do
    rejected --> needs_review: Chỉnh sửa và lưu lại
    approved --> needs_review: Chỉnh sửa và lưu lại
    approved --> approved: Xuất JSON / CSV / Hàng loạt
```

- **Quy trình duyệt trên workspace local:** Mở app có toàn quyền đối chiếu, lưu bản nháp (`needs_review`), phê duyệt (`/approve`), từ chối kèm lý do (`/reject`), xuất dữ liệu và xóa chứng từ (có kiểm `revision` tránh ghi đè). Audit log ghi `actor_email="local"`, `actor_role="reviewer"` cùng `note` và `changes`.
- **Tách 3 lớp dữ liệu bất biến vs khả biến:** `pages[].text` + `evidence` luôn bất biến; `suggested_value` giữ nguyên gợi ý ban đầu; `value`, `reviewed`, `normalized`, `line_items` cập nhật theo mỗi revision cùng audit log (`actor_email`, `actor_role`, `note`, `changes`).
- **Chuẩn hóa & kiểm tra bằng `Decimal`:** Ngày VN (`Ngày 15 tháng 03 năm 2026`, `15.03.2026`, `dd/mm/yyyy`), đa tiền tệ (`VND`, `USD`, `EUR`), MST Việt Nam (`10` hoặc `10-3` chữ số), VAT chuẩn (`0/5/8/10%`), kiểm `SL × đơn giá = thành tiền`, `Σ dòng hàng = subtotal`, `subtotal + tax = total` và cảnh báo trùng hóa đơn nghiệp vụ.
- **Hiển thị nguồn trực quan:** `SourcePanel` cho chuyển đổi giữa văn bản tô sáng theo code-point Unicode và ảnh gốc kèm lớp phủ SVG bounding box từ tọa độ OCR.

## Giới hạn bản local

SQLite một process dùng chung một workspace `local-workspace` (không có hệ thống đa tài khoản), giới hạn đồng thời 2 tác vụ parse/AI trong bộ nhớ, chưa có hàng đợi nền phân tán, chưa có chữ ký số/xác minh hóa đơn điện tử với cổng Tổng cục Thuế, và tập đánh giá holdout OCR thực tế (M6) vẫn đang mở.
