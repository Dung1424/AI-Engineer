# API Repo 04 — Mây Lens

Base URL: `http://127.0.0.1:8013/api/v1`. Frontend gọi qua proxy cùng origin `/api`, gửi kèm cookie phiên `HttpOnly` và header `X-CSRF-Token` cho mọi request ghi. Schema tương tác đầy đủ ở `/api/docs`.

## Xác thực & Phân quyền RBAC

| Method | Endpoint | Quyền | Chức năng |
| --- | --- | --- | --- |
| GET | `/auth/me` | Công khai | Lấy thông tin phiên hiện tại và `csrf_token` |
| POST | `/auth/register` | Công khai | Đăng ký tài khoản `admin` đầu tiên của kho mới |
| POST | `/auth/login` | Công khai | Đăng nhập `Argon2id`, xoay phiên cookie + CSRF |
| POST | `/auth/logout` | Đã đăng nhập | Hủy phiên hiện tại |
| GET | `/admin/users` | `admin` | Danh sách thành viên trong kho |
| POST | `/admin/users` | `admin` | Tạo thành viên `uploader` / `moderator` / `admin` cùng kho |

## Không gian kiểm duyệt, Hàng đợi & Policy

| Method | Endpoint | Quyền | Chức năng |
| --- | --- | --- | --- |
| GET | `/system` | Công khai | Trạng thái hệ thống (`local_checks`, `vision`, giới hạn upload) |
| GET | `/workspace?sort=priority\|recent` | Đã đăng nhập | Danh sách ảnh, `queue_stats`, Policy hiện hành, trạng thái Vision AI và danh sách mẫu |
| GET | `/policy` | Đã đăng nhập | Đọc cấu hình Policy `local-v3` hiện tại của kho |
| PUT | `/policy` | `admin` | Cập nhật ngưỡng mờ/sáng/nhỏ/dHash, `vision_mode` và `auto_approve_low_risk` |
| POST | `/images/upload` | Đã đăng nhập | Multipart `file` (tối đa 5 MiB); trả **`202 Accepted`** (xếp hàng xử lý nền) hoặc `200` nếu trùng `SHA-256` |
| POST | `/samples/{sample_id}` | Đã đăng nhập | Nạp ảnh mẫu (`flower`, `architecture`, `dark`, `blurred`) vào cùng pipeline |
| GET | `/images/{id}` | Đã đăng nhập | Chi tiết ảnh, snapshot phân tích mới nhất (`vision`, `qr`, `pipeline_trace`) và lịch sử |
| GET | `/images/{id}/preview` | Đã đăng nhập | Trả ảnh JPEG canonical (kiểm quyền theo kho) |
| PUT | `/images/{id}/review` | `moderator`, `admin` | Lưu quyết định (`approved`/`rejected`/`pending`) kèm `revision`, `reason` và `inspected=true` |
| POST | `/images/{id}/reanalyze` | `moderator`, `admin` | Body `{"revision": N}`; xếp hàng chạy lại toàn bộ Tầng 0 → 3 (`202`) |
| POST | `/images/{id}/escalate-vision` | `moderator`, `admin` | Body `{"revision": N}`; leo thang thủ công gọi Cloudflare Vision AI (`202`) |
| POST | `/images/{id}/retry` | `moderator`, `admin` | Thử phân tích lại ảnh đang ở trạng thái `processing_state="failed"` (`202`) |
| GET | `/images/{id}/analyses/{analysis_id}` | Đã đăng nhập | Đọc snapshot bất biến cũ để so sánh Diff |
| GET | `/images/{id}/export?format=json\|csv` | Đã đăng nhập | Xuất báo cáo đơn lẻ JSON hoặc CSV (UTF-8 BOM cho Excel) |
| GET | `/images/export/batch?format=csv\|json&status=all` | `moderator`, `admin` | Xuất báo cáo hàng loạt toàn kho hoặc theo trạng thái |
| DELETE | `/images/{id}?revision=N` | Theo RBAC | Xóa ảnh cùng job/snapshots/events (`204`); `uploader` chỉ xóa được ảnh đang `pending` |

## Payload duyệt ảnh

```json
{
  "revision": 1,
  "decision": "approved",
  "reason": "Đã xem ảnh và đối chiếu các tín hiệu rủi ro.",
  "category": "Thiên nhiên & Thực vật",
  "inspected": true
}
```

## Mã lỗi chuẩn

```json
{"error":{"code":"revision_conflict","message":"Ảnh đã có thay đổi ở cửa sổ khác…","request_id":"…"}}
```

| HTTP | Tình huống |
| --- | --- |
| `401` | Chưa đăng nhập hoặc phiên hết hạn |
| `403` | Thiếu quyền vai trò RBAC (`uploader` gọi duyệt/Policy) hoặc sai `Origin`/`X-CSRF-Token` |
| `404` | Ảnh/snapshot không thuộc kho hiện tại |
| `409` | Xung đột `revision`, đang có job chạy trên ảnh (`job_in_progress`), hoặc kho đầy |
| `413` | File vượt 5 MiB hoặc quá 20 triệu điểm ảnh |
| `415` | Định dạng ngoài JPEG/PNG/WebP |
| `422` | Ảnh hỏng/động, thiếu xác nhận đã xem, lý do `<5` ký tự hoặc chưa cấu hình Vision AI khi gọi `escalate-vision` |
| `429` | Vượt giới hạn tốc độ đăng nhập hoặc slot phân tích bận |
