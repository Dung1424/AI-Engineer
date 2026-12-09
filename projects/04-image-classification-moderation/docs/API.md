# API repo 04

Base URL: `http://127.0.0.1:8013/api/v1`. Frontend gọi proxy cùng origin `/api`, cookie được gửi tự động. Schema tương tác ở `/api/docs`.

| Method | Endpoint | Chức năng |
| --- | --- | --- |
| GET | `/workspace` | Kho ảnh của phiên, trạng thái có trọng số classifier, cấu hình safety và danh sách mẫu |
| POST | `/images/upload` | Multipart `file`, tối đa 5 MiB; trả detail, 201 mới hoặc 200 trùng |
| GET | `/images/{id}` | Ảnh hiện hành, analysis mới nhất và lịch sử |
| GET | `/images/{id}/preview` | JPEG canonical, yêu cầu đúng cookie owner |
| PUT | `/images/{id}/review` | Lưu quyết định kèm revision, lý do và xác nhận đã xem |
| POST | `/images/{id}/reanalyze` | Body `revision`; chạy lại ngoài transaction rồi kiểm revision khi commit |
| GET | `/images/{id}/analyses/{analysis_id}` | Snapshot bất biến, kiểm quyền qua image owner |
| GET | `/images/{id}/export` | JSON attachment gồm trạng thái, analysis và lịch sử; cho cả pending |
| DELETE | `/images/{id}?revision=N` | Xóa ảnh cùng snapshots/events, trả 204 |
| GET | `/samples/{sample_id}/preview` | Ảnh mẫu công khai cố định của repo |
| POST | `/samples/{sample_id}` | Nạp mẫu qua cùng pipeline phân tích |

Sample ID: `flower`, `architecture`, `dark`, `blurred`. Không nhận đường dẫn tùy ý. GET `/api/health/ready` kiểm DB, không có nghĩa đã thử mọi model.

Payload duyệt:

```json
{
  "revision": 1,
  "decision": "approved",
  "reason": "Đã xem ảnh hoa mẫu và kiểm tra bằng mắt.",
  "category": "Hoa",
  "inspected": true
}
```

Decision chỉ nhận `pending`, `approved`, `rejected`. Reason tối thiểu 5 ký tự có nội dung, tối đa 1.000; category tùy chọn tối đa 100. Backend không tin điều kiện canSave từ UI; không cho client ghi score, analysis hoặc owner.

`revision` là phiên bản toàn ảnh, tăng khi review hoặc reanalyze. Không gửi request cũ với revision tự nâng mà chưa tải bản mới. Request retry sau khi response bị mất có thể nhận 409 dù lần trước đã lưu; cần GET đối chiếu, bản này chưa có idempotency key cho review.

Lỗi trả JSON:

```json
{"error":{"code":"revision_conflict","message":"Ảnh đã có thay đổi…","request_id":"…"}}
```

| HTTP | Ví dụ |
| --- | --- |
| 403 | Origin ghi không được cho phép |
| 404 | Ảnh/snapshot không nằm trong phiên hoặc không có sample |
| 409 | Revision cũ, kho đầy, quá 100 thay đổi |
| 413 | File/body/pixel vượt giới hạn |
| 415 | Format ảnh chưa hỗ trợ |
| 422 | Ảnh hỏng/động, timeout, thiếu xác nhận hoặc lý do không hợp lệ |
| 429 | Slot inference đang bận |

Response thông thường có no-store, nosniff và X-Request-ID. Model classifier lỗi trả trong Analysis có status error/predictions trống, thay vì tạo score mẫu; lỗi input/timeout thì chưa commit ảnh. Cookie phân vùng dữ liệu ẩn danh, chưa phải đăng nhập/phân quyền production.
