# HTTP API — Mây Documents

Base `/api/v1`; OpenAPI tại `/api/docs`.

## Xác thực, CSRF & RBAC
- `GET /auth/me`: trả `{user, csrf_token}`, tự cấp pre-session khi chưa đăng nhập.
- `POST /auth/register`: tạo tài khoản mới (vai trò `admin` của kho mới), xoay cookie `intake_auth_session` và `csrf_token`.
- `POST /auth/login`: đăng nhập email/mật khẩu (có rate limit `429` + `Retry-After: 60`), xoay cookie và CSRF.
- `POST /auth/logout`: thu hồi phiên, cấp lại pre-session.
- `GET /admin/users`, `POST /admin/users`: quản lý thành viên cùng kho (`clerk`, `reviewer`, `admin` — chỉ `admin`).
- Mọi request ghi (`POST`, `PUT`, `DELETE`) bắt buộc có `Origin` hợp lệ và `X-CSRF-Token` khớp phiên.

## Hệ thống & Kho chứng từ
- `GET /system`: cấu hình công khai (`extraction_mode`, `ai`, `ocr_enabled`, `supported_formats`, `limits`).
- `GET /workspace`: thông tin user, danh sách tóm tắt chứng từ thuộc kho (`workspace_id`), cấu hình OCR/AI.
- `POST /documents/upload`: multipart `file` (PDF/DOCX/TXT/MD/PNG/JPEG, tối đa 4 MiB) + `kind` (`auto` | `invoice` | `contract`). Chống trùng file theo `(workspace_id, sha256, kind)` và cảnh báo trùng hóa đơn nghiệp vụ `(invoice_number, tax_id/supplier)`.
- `POST /samples/{sample_id}`: nạp nhanh 1 trong 3 tài liệu mẫu (`invoice`, `invoice-error`, `contract`).
- `GET /documents/{id}`: chi tiết tài liệu gồm `pages` (kèm `width`/`height` khi OCR), `fields` (kèm `source`, `evidence` có `box`), `line_items`, `checks`, `events` và `extraction_meta`.
- `GET /documents/{id}/original`: tải file gốc.
- `GET /documents/{id}/preview/{page}`: ảnh PNG/JPEG của trang tài liệu để UI vẽ SVG bounding box overlay.

## Đối chiếu, Phê duyệt / Từ chối & Xuất dữ liệu
- `PUT /documents/{id}/review`: lưu `revision`, `fields` và tùy chọn `line_items`; tính lại toàn bộ kiểm tra và đưa về `needs_review`. Sai revision trả `409 revision_conflict`.
- `POST /documents/{id}/approve`: chỉ `reviewer`/`admin`; yêu cầu đủ `reviewed` và không còn lỗi `severity=error`; ghi `approved_by`, `approved_at`.
- `POST /documents/{id}/reject`: chỉ `reviewer`/`admin`; nhận `{revision, reason}` (tối thiểu 3 ký tự); chuyển sang `rejected` và ghi audit event kèm `note`.
- `GET /documents/{id}/export?format=json|csv`: xuất JSON hoặc CSV (UTF-8 BOM cho Excel) — chỉ cho bản đã `approved`.
- `GET /documents/export/batch?format=csv|json`: xuất hàng loạt toàn bộ chứng từ đã `approved` trong kho.
- `DELETE /documents/{id}?revision=N`: xóa tài liệu kèm lịch sử; `clerk` không được xóa bản đã `approved`.

## Mã lỗi chuẩn
Trả `{error: {code, message, request_id}}`: `401` chưa đăng nhập, `403` Origin/CSRF/không đủ vai trò RBAC, `404` ngoài kho, `409` xung đột revision/chưa duyệt, `413` vượt dung lượng, `415` sai định dạng, `422` dữ liệu/file không hợp lệ, `429` giới hạn tốc độ (`Retry-After: 60`), `503` provider/OCR lỗi (`Retry-After: 1`).
