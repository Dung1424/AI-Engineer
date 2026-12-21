# Kế hoạch Mây Documents — Repo 03
Bản chỉnh sau review: 2
Trạng thái: **Bản IDP dùng thật local đã triển khai M1–M5 và M7; M6 đánh giá holdout OCR/LLM thực tế còn mở**

## 1. Đích đến của bản đầu tiên
Mây Documents chuyển hóa đơn và hợp đồng (PDF, DOCX, ảnh, TXT/MD) thành dữ liệu có cấu trúc kèm bằng chứng nguồn, kiểm tra nghiệp vụ xác định bằng Decimal và quy trình phê duyệt chứng từ (Human-in-the-Loop) ngay trên workspace cục bộ `local-workspace`.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Workspace local dùng chung `local-workspace`, kiểm duyệt/từ chối kèm lý do và audit `revision` | Đa người dùng, SSO doanh nghiệp và nhiều tổ chức |
| PDF có chữ, DOCX, TXT/MD và ảnh/PDF scan qua PaddleOCR | Chữ viết tay, con dấu, xác minh Tổng cục Thuế |
| Trích xuất Hybrid (Quy tắc + Cloudflare LLM theo line_id) | Fine-tuning model layout (LayoutLMv3) riêng |
| Dòng hàng hóa, MST VN, ngày VN, đa tiền tệ, trùng hóa đơn | Đồng bộ trực tiếp phần mềm ERP/MISA/SAP |
| Đối chiếu văn bản + SVG bounding box + xuất JSON/CSV | Hàng đợi phân tán Celery/Redis nhiều worker |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Lõi IDP dùng thật | Quy trình duyệt/từ chối + audit trên `local-workspace`, Hybrid extraction theo line_id, DOCX, line items, luật VN và xuất CSV/JSON | Tích hợp ERP và chữ ký số |
| Kiểm chứng & bàn giao | 38 test backend, 11 test frontend, eval đa tầng 12/12 và đồng bộ đầy đủ app học | Holdout OCR thực tế quy mô lớn |

### Một hành trình để nghiệm thu
1. Mở giao diện `http://127.0.0.1:5177/` vào thẳng workspace `local-workspace` toàn quyền.
2. Tải hóa đơn/hợp đồng (`.docx`, `.pdf`, `.txt` hoặc ảnh) ở chế độ tự nhận diện `auto`.
3. Kiểm tra các trường chính, bảng dòng hàng hóa và bấm nguồn để tô sáng trên văn bản hoặc khung OCR trên ảnh.
4. Thử hóa đơn lệch tổng tiền hoặc sai mã số thuế: hệ thống chặn duyệt cho tới khi sửa đúng.
5. Thử từ chối kèm lý do (`rejected`), sau đó chỉnh sửa, lưu đối chiếu và phê duyệt (`approved`) khi bản sửa đạt đủ kiểm tra.
6. Tải hóa đơn trùng số hóa đơn/MST khác file bytes: hệ thống gắn cảnh báo `duplicate_invoice`.
7. Xuất JSON, CSV đơn lẻ và CSV hàng loạt toàn bộ chứng từ đã phê duyệt, hoặc xóa chứng từ bất kỳ với kiểm tra `revision`.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue và composables"] --> API["FastAPI Middleware & Routes"]
  API --> Doc["DocumentService"]
  Doc --> Parse["ParsingService"]
  Doc --> Extract["Extraction"]
  Doc --> Valid["Validation"]
  Doc --> Repo["DocumentRepository"]
  Extract --> Provider["CloudflareExtractor"]
  Repo --> DB["SQLite"]
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | Giao diện Source/BBox Overlay, Review, Dòng hàng, Phê duyệt/Từ chối và Xóa | Không chứa khóa model hoặc tự quyết định kiểm tra nghiệp vụ |
| API/middleware | Hợp đồng HTTP, kiểm Origin, giới hạn body và gán `local-workspace` | Không chạy SQL trực tiếp |
| DocumentService | Điều phối upload, hybrid extraction, duyệt/từ chối và xuất JSON/CSV | Không giữ khóa DB khi chạy OCR/LLM |
| ParsingService | Đọc PDF/DOCX/TXT/ảnh trong subprocess cô lập có timeout | Không truy cập database hay mạng ngoài |
| Extraction | Phân loại và trích xuất kết hợp Quy tắc + LLM theo line_id | Không tự đoán giá trị thiếu bằng chứng |
| Validation | Chuẩn hóa Decimal, ngày VN, MST, VAT và kiểm dòng hàng | Quy tắc xác định thuần Python, không gọi LLM |
| Providers | Gọi Cloudflare Workers AI (HTTP/proxy/TLS CA bundle) | Không ghi database |
| Repositories | Lưu chứng từ, revision, trùng hóa đơn và audit events | Transaction ngắn BEGIN IMMEDIATE |
| create_app | Lắp ghép các lớp, kiểm migration_head và đóng tài nguyên | Không chứa logic nghiệp vụ |

## 3. Các mốc
### M0 — Nền tảng đọc file và đối chiếu cơ bản
**Trạng thái:** completed — 31 test nền, subprocess pypdf/PaddleOCR, revision và evidence bất biến.

- Tách 3 lớp nguồn, gợi ý và giá trị duyệt.

**Qua mốc:** Baseline chạy được. Commit dự kiến: `feat(intake): complete m0`.

### M1 — Quy trình phê duyệt, từ chối và kiểm toán trên workspace local
**Trạng thái:** completed — Gộp về workspace local `local-workspace` mở thẳng toàn quyền, kiểm Origin/giới hạn body, luồng phê duyệt/từ chối kèm lý do, chống ghi đè bằng `revision` và lưu dấu vết kiểm toán `review_events`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Migration `0002_auth_idp` giữ nguyên dữ liệu cũ, mở rộng cột IDP/audit và tự sao lưu SQLite trước nâng cấp.

**Qua mốc:** Mở app dùng trực tiếp đầy đủ quy trình lưu/từ chối/duyệt/xóa có audit và chống xung đột revision. Commit dự kiến: `feat(intake): complete m1`.

### M2 — Trích xuất Hybrid và tự phân loại theo line_id
**Trạng thái:** completed — Tích hợp Cloudflare Workers AI structured JSON theo mã dòng L1..Ln, đối chiếu chéo với quy tắc và tự fallback an toàn khi lỗi tạm thời/hết quota 4006.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Từ chối gợi ý LLM không có `evidence_line_ids` hợp lệ; giữ cả hai nguồn khi xung đột.

**Qua mốc:** Trích xuất hybrid có bằng chứng thật và fallback minh bạch. Commit dự kiến: `feat(intake): complete m2`.

### M3 — Nghiệp vụ Việt Nam, dòng hàng hóa và DOCX
**Trạng thái:** completed — Hỗ trợ DOCX (đoạn văn + bảng, chặn zip bomb), bảng `line_items`, ngày tiếng Việt, MST VN, đa tiền tệ VND/USD/EUR, cảnh báo VAT và trùng hóa đơn nghiệp vụ.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Kiểm chéo `SL × đơn giá = thành tiền`, `Σ dòng hàng = subtotal` và xuất CSV/JSON hàng loạt.

**Qua mốc:** Đạt 12/12 ca đánh giá đa tầng. Commit dự kiến: `feat(intake): complete m3`.

### M4 — Giao diện đối chiếu IDP trực quan
**Trạng thái:** completed — Giao diện vào thẳng workspace toàn quyền, chế độ Ảnh & khung SVG bounding box OCR, tab dòng hàng hóa, nút phê duyệt/từ chối kèm lý do, nút xóa tài liệu và xuất JSON/CSV.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- 11/11 test Vitest và `vue-tsc` + `vite build` đạt.

**Qua mốc:** Đủ hành trình đối chiếu và phê duyệt trên trình duyệt. Commit dự kiến: `feat(intake): complete m4`.

### M5 — Kiểm thử hồi quy và đánh giá đa tầng
**Trạng thái:** completed — 38 test backend, 11 test frontend, `ruff` sạch và `evaluate.py` báo cáo riêng 3 tầng (phân loại, trích xuất, kiểm tra) đạt 12/12.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Kiểm Origin/body limits, luồng duyệt/từ chối/xóa, DOCX, hybrid grounding, fallback quota 4006, duplicate invoice và CSV export.

**Qua mốc:** Mọi kiểm thử tự động đạt. Commit dự kiến: `feat(intake): complete m5`.

### M6 — Đánh giá holdout OCR và chứng từ thực tế
**Trạng thái:** in_progress — Bộ đánh giá tổng hợp 12 ca đã tách 3 tầng; cần bổ sung tập ảnh chụp hóa đơn/hợp đồng thực tế ẩn danh để đo CER/WER và độ chính xác LLM ngoài mẫu phát triển.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Đo riêng tầng OCR (CER/WER), tầng Hybrid Extraction và tầng Validation trên chứng từ thật.

**Qua mốc:** Có báo cáo holdout độc lập và phân tích ca sai. Commit dự kiến: `feat(intake): complete m6`.

### M7 — Đồng bộ tài liệu và app học
**Trạng thái:** completed — Đồng bộ kiến trúc, kế hoạch, sơ đồ Mermaid, bản đồ code và hướng dẫn Repo 3.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Tài liệu và kiểm thử khớp 100% với code thực tế Repo 3.

**Qua mốc:** Tài liệu khớp code thực tế Repo 3. Commit dự kiến: `feat(intake): complete m7`.
