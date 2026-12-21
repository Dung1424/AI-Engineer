# HTTP API — Mây Documents

Base `/api/v1`; OpenAPI tại `/api/docs`. Ứng dụng chạy trên một workspace local cố định (`local-workspace`), không yêu cầu đăng nhập. Mọi request ghi (`POST`, `PUT`, `DELETE`) bắt buộc có `Origin` nằm trong danh sách local cho phép.

## Sức khỏe & Hệ thống
- `GET /api/health/live`: kiểm tra process sống (`status: "alive"`).
- `GET /api/health/ready`: kiểm tra kết nối SQLite, cấu hình OCR/AI và trả `scope: "local_workspace"`.
- `GET /api/v1/system`: cấu hình công khai (`extraction_mode`, `ai`, `ocr_enabled`, `supported_formats`, `limits`, `scope: "local_workspace"`).

## Kho chứng từ
- `GET /workspace`: danh sách tóm tắt chứng từ trong `local-workspace`, cấu hình OCR/AI và giới hạn file (`scope: "local_workspace"`).
- `POST /documents/upload`: multipart `file` (PDF/DOCX/TXT/MD/PNG/JPEG, tối đa 4 MiB) + `kind` (`auto` | `invoice` | `contract`). Chống trùng file theo `(owner_id, sha256, kind)` và cảnh báo trùng hóa đơn nghiệp vụ `(invoice_number, tax_id/supplier)`.
- `POST /samples/{sample_id}`: nạp nhanh 1 trong 3 tài liệu mẫu (`invoice`, `invoice-error`, `contract`).
- `GET /documents/{id}`: chi tiết tài liệu gồm `pages` (kèm `width`/`height` khi OCR), `fields` (kèm `source`, `evidence` có `box`), `line_items`, `checks`, `events` và `extraction_meta`.
- `GET /documents/{id}/original`: tải file gốc.
- `GET /documents/{id}/preview/{page}`: ảnh PNG/JPEG của trang tài liệu để UI vẽ SVG bounding box overlay.

## Đối chiếu, Phê duyệt / Từ chối & Xuất dữ liệu
- `PUT /documents/{id}/review`: lưu `revision`, `fields` và tùy chọn `line_items`; tính lại toàn bộ kiểm tra và đưa về `needs_review`. Sai revision trả `409 revision_conflict`.
- `POST /documents/{id}/approve`: yêu cầu đủ `reviewed` và không còn lỗi `severity=error`; ghi `approved_by: "local"`, `approved_at`.
- `POST /documents/{id}/reject`: nhận `{revision, reason}` (tối thiểu 3 ký tự); chuyển sang `rejected` và ghi audit event kèm `note`.
- `GET /documents/{id}/export?format=json|csv`: xuất JSON hoặc CSV (UTF-8 BOM cho Excel) — chỉ cho bản đã `approved`.
- `GET /documents/export/batch?format=csv|json`: xuất hàng loạt toàn bộ chứng từ đã `approved` trong kho.
- `DELETE /documents/{id}?revision=N`: xóa tài liệu kèm file gốc và toàn bộ lịch sử đối chiếu.

## Mã lỗi chuẩn
Trả `{error: {code, message, request_id}}`: `403` Origin không hợp lệ, `404` không tìm thấy tài liệu, `409` xung đột revision/chưa duyệt/kho đầy, `413` vượt dung lượng, `415` sai định dạng, `422` dữ liệu/file không hợp lệ, `429` vượt giới hạn xử lý đồng thời (`Retry-After: 60`), `503` provider/OCR lỗi (`Retry-After: 1`).
