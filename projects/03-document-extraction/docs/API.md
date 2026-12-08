# API local

Base URL: `http://127.0.0.1:8012/api/v1`. Vue dùng proxy `/api` để cookie giữ cùng origin với giao diện. Schema tương tác nằm tại `/api/docs`.

| Method | Endpoint | Input/kết quả |
| --- | --- | --- |
| GET | `/workspace` | Danh sách tài liệu của phiên, cấu hình OCR và giới hạn |
| POST | `/documents/upload` | Multipart `file`, `kind=invoice\|contract`; trả detail, 201 mới hoặc 200 trùng |
| POST | `/samples/{sample_id}` | `invoice`, `invoice-error`, `contract`; cùng pipeline upload |
| GET | `/documents/{id}` | Văn bản, trường, kiểm tra và lịch sử |
| PUT | `/documents/{id}/review` | `revision`, đủ `fields` gồm `key`, `value`, `reviewed` |
| POST | `/documents/{id}/approve` | `revision`; server kiểm lại toàn bộ điều kiện |
| GET | `/documents/{id}/export` | JSON attachment chỉ cho bản đã xác nhận |
| GET | `/documents/{id}/original` | Bytes gốc dạng attachment, không nhúng HTML/PDF tùy ý |
| DELETE | `/documents/{id}?revision=N` | Xóa tài liệu/raw/lịch sử theo revision; trả 204 |

GET `/api/health/ready` kiểm database. `ocr_enabled` chỉ là cấu hình đã bật, không chứng minh model đã khởi tạo hoặc OCR đủ chính xác.

Ví dụ một phần payload review — khi gọi thật cần đủ tất cả trường của document:

```json
{
  "revision": 1,
  "fields": [
    { "key": "invoice_number", "value": "MAY-2026-003", "reviewed": true }
  ]
}
```

Không cho client sửa `suggested_value`, `evidence`, `status` hoặc truyền owner. Request gửi thiếu/trùng/trường lạ bị 422. Sửa một bản đã approved đưa nó về needs_review và tăng revision. Các lần xác nhận có revision cũ không tự retry hoặc tự nâng lên bản mới.

Lỗi theo cấu trúc:

```json
{ "error": { "code": "revision_conflict", "message": "Tài liệu đã thay đổi...", "request_id": "..." } }
```

| Mã HTTP | Trường hợp tiêu biểu |
| --- | --- |
| 403 | Origin của request ghi không được cho phép |
| 404 | Không có tài liệu trong đúng phiên |
| 409 | Revision cũ, chưa duyệt, lỗi kiểm tra hoặc kho đầy |
| 413 | Body/file/trang/text vượt giới hạn |
| 415 | Extension chưa hỗ trợ |
| 422 | File lỗi, cần OCR, định dạng input/schema không hợp lệ |
| 429 | Hai parser đang bận trong process API |
| 503 | OCR chưa cài/chuẩn bị |

Mỗi response thông thường có `X-Request-ID`, `Cache-Control: no-store` và `X-Content-Type-Options: nosniff`. Cookie phiên không phải xác thực người dùng thật; không triển khai API này công khai với cấu hình local hiện tại.
