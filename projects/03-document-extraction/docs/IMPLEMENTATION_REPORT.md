# Báo cáo triển khai Repo 03 — Mây Documents (IDP)

Ngày cập nhật: 21/12/2026.

## Tóm tắt kết quả

| Hạng mục | Kết quả xác minh |
| --- | --- |
| Backend tests (`pytest`) | **38/38 đạt** (workspace local toàn quyền, Origin/body limits, Hybrid LLM grounding/conflict/fallback, DOCX, PDF/OCR 2D layout, line items, luật VN, duplicate invoice, duyệt/từ chối/xóa, CSV/JSON export, concurrency) |
| Lint & Format (`ruff`) | `ruff check` và `ruff format --check` sạch |
| Frontend tests & build | **11/11 đạt** (`vitest`), `vue-tsc --noEmit && vite build` thành công |
| Đánh giá đa tầng (`scripts/evaluate.py`) | **12/12 tình huống đạt** (Phân loại 100%, Trường 100%, Kiểm tra 100%) |
| Kiểm thử OCR ảnh hóa đơn thực tế | `hoa-don-chup-vat-8-ocr.png`: **9/9 trường chính**, **3/3 dòng hàng hóa**, **0 lỗi toán học**, đủ khung SVG bounding box (~11.7s CPU) |

## Chi tiết các mốc đã hoàn thành
- **M1:** Đơn giản hóa vận hành local về một không gian làm việc cố định `local-workspace` (`scope: "local_workspace"`), bỏ lớp tài khoản/phiên để mở app vào thẳng toàn quyền, giữ nguyên kiểm tra `Origin`, giới hạn body, migration `0002_auth_idp.py` cho các cột IDP/kiểm toán (`line_items_json`, `classified_kind`, `rejection_reason`, `approved_by`, `approved_at`, `extraction_meta_json`, `review_events`), endpoint `/reject`, chống xung đột `revision` và `migration_head()` động.
- **M2:** Thêm `CloudflareClient` (hỗ trợ proxy, CA bundle TLS, nhận diện quota `4006`) và `CloudflareExtractor` trích JSON theo `evidence_line_ids`; `extract_document` đối chiếu quy tắc và LLM, chặn gợi ý thiếu căn cứ, cảnh báo xung đột và tự fallback về quy tắc khi lỗi tạm thời hoặc hết hạn mức ngày.
- **M3:** Thêm đọc `.docx` trong subprocess cô lập (chặn zip bomb 10 MiB), trích dòng hàng hóa cho cả bảng `|` (TXT/DOCX/OCR 2D) và bảng tách khoảng trắng (PDF), chuẩn hóa ngày tiếng Việt, MST VN, đa tiền tệ `VND`/`USD`/`EUR` (`Decimal`, hỗ trợ cả khoảng trắng ngăn nghìn từ OCR), kiểm thuế suất VAT, phát hiện trùng hóa đơn nghiệp vụ và xuất CSV/JSON đơn lẻ + hàng loạt.
- **M3+ (OCR tiếng Việt & Layout 2D):** Nâng cấp [paddle.py](../backend/src/document_intake/providers/paddle.py) sang pipeline 2 giai đoạn **PP-OCRv5_mobile_det + VietOCR (`vgg_seq2seq`)** đọc chuẩn dấu tiếng Việt kèm **gom hàng bảng 2D theo tọa độ `(x, y)`** (`reconstruct_layout_lines`) và bắt dòng OCR rớt dấu `:`. Tạo thêm bộ 5 tài liệu mẫu sát thực tế (PDF GTGT điện tử, PDF sai lệch, DOCX hợp đồng có bảng, PDF hợp đồng 2 trang USD, ảnh PNG VAT 8%) tại `backend/data/samples/realistic/`.
- **M4:** Hoàn thiện giao diện Vue vào thẳng không gian làm việc toàn quyền: xem song song Văn bản / Ảnh & khung SVG bounding box OCR, tab dòng hàng hóa, luồng Phê duyệt / Từ chối kèm lý do, lọc trạng thái `Từ chối`, nút **Xóa tài liệu** rõ ràng ngay trên sidebar lẫn thanh tiêu đề (có kiểm tra `revision`) và xuất CSV/JSON.
- **M6 (đang mở):** Cần tập ảnh chụp/scan thực tế ngoài bộ mẫu (nghiêng, ánh sáng kém, bố cục đa dạng) để đo CER/WER và đánh giá holdout độc lập.
