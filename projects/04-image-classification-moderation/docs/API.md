# API Repo 04 — Mây Lens

Base URL: `http://127.0.0.1:8013/api/v1`. Frontend gọi qua proxy cùng origin `/api`. Ứng dụng hoạt động trực tiếp trên một không gian cục bộ cố định (`local-workspace`), kiểm `Origin` và giới hạn kích thước body cho mọi request ghi. Schema tương tác đầy đủ ở `/api/docs`.

## Không gian kiểm duyệt, Hàng đợi & Policy

| Method | Endpoint | Chức năng |
| --- | --- | --- |
| GET | `/api/health/ready` | Kiểm tra kết nối SQLite (`scope: "local_workspace"`) |
| GET | `/system` | Trạng thái hệ thống (`local_checks`, `vision`, giới hạn upload) |
| GET | `/workspace?sort=priority\|recent` | Danh sách ảnh, `queue_stats`, Policy hiện hành, trạng thái Vision AI và danh sách mẫu |
| GET | `/policy` | Đọc cấu hình Policy `local-v3` hiện tại của `local-workspace` |
| PUT | `/policy` | Cập nhật ngưỡng mờ/sáng/nhỏ/dHash, `vision_mode` và `auto_approve_low_risk` |
| POST | `/images/upload` | Multipart `file` (tối đa 5 MiB); trả **`202 Accepted`** (xếp hàng xử lý nền) hoặc `200` nếu trùng `SHA-256` |
| POST | `/samples/{sample_id}` | Nạp ảnh mẫu (`flower`, `architecture`, `dark`, `blurred`) vào cùng pipeline |
| GET | `/images/{id}` | Chi tiết ảnh, snapshot phân tích mới nhất (`vision`, `qr`, `pipeline_trace`) và lịch sử |
| GET | `/images/{id}/preview` | Trả ảnh JPEG canonical |
| PUT | `/images/{id}/review` | Lưu quyết định (`approved`/`rejected`/`pending`) kèm `revision`, `reason` và `inspected=true` |
| POST | `/images/{id}/reanalyze` | Body `{"revision": N}`; xếp hàng chạy lại toàn bộ Tầng 0 → 3 (`202`) |
| POST | `/images/{id}/escalate-vision` | Body `{"revision": N}`; leo thang thủ công gọi Cloudflare Vision AI (`202`) |
| POST | `/images/{id}/retry` | Thử phân tích lại ảnh đang ở trạng thái `processing_state="failed"` (`202`) |
| GET | `/images/{id}/analyses/{analysis_id}` | Đọc snapshot bất biến cũ để so sánh Diff |
| GET | `/images/{id}/export?format=json\|csv` | Xuất báo cáo đơn lẻ JSON hoặc CSV (UTF-8 BOM cho Excel) |
| GET | `/images/export/batch?format=csv\|json&status=all` | Xuất báo cáo hàng loạt toàn kho hoặc theo trạng thái |
| DELETE | `/images/{id}?revision=N` | Xóa ảnh cùng job/snapshots/events (`204`) |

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
| `403` | `Origin` không nằm trong danh sách cho phép |
| `404` | Không tìm thấy ảnh, snapshot hoặc ảnh mẫu |
| `409` | Xung đột `revision`, đang có job chạy trên ảnh (`job_in_progress`), hoặc kho đầy |
| `413` | File vượt 5 MiB, payload vượt giới hạn, hoặc ảnh quá 20 triệu điểm ảnh |
| `415` | Định dạng ngoài JPEG/PNG/WebP |
| `422` | Ảnh hỏng/động, thiếu xác nhận đã xem, lý do `<5` ký tự hoặc chưa cấu hình Vision AI khi gọi `escalate-vision` |
| `429` | Slot phân tích cục bộ đang bận |
