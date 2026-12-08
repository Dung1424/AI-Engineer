# API local

Swagger: http://127.0.0.1:8010/api/docs. Các endpoint nghiệp vụ bắt đầu `/api/v1`. Cookie phiên được tạo tự động; giữ cookie khi dùng curl/Postman để mở lại đúng hội thoại.

| Method/path | Body chính | Kết quả |
| --- | --- | --- |
| GET `/api/health/live` | Không | Process phản hồi |
| GET `/api/health/ready` | Không | DB và provider mặc định; 503 khi Ollama chưa sẵn sàng |
| GET `/api/v1/system` | Không | Model/config công khai, mode và trạng thái Ollama |
| GET `/api/v1/store` | Không | Chính sách và mã/email fixture giả lập |
| GET `/api/v1/conversations?limit=20&offset=0` | Không | Danh sách của phiên, tổng số |
| POST `/api/v1/conversations` | `{"provider":"demo"}` hoặc `ollama` | 201, hội thoại mới |
| GET `/api/v1/conversations/{id}` | Không | Hội thoại, messages, tool sources, ticket |
| PATCH `/api/v1/conversations/{id}` | `{"title":"Đơn hàng tháng này"}` | Đổi tên |
| DELETE `/api/v1/conversations/{id}` | Không | 204, xóa local có cascade |
| POST `/api/v1/conversations/{id}/messages` | `{"content":"Đổi trả thế nào?","request_id":"learning-001"}` | Assistant message và replayed |
| POST `/api/v1/conversations/{id}/handoff` | `{"reason":"Tôi cần nhân viên hỗ trợ"}` | Ticket local, bot tạm dừng |
| POST `/api/v1/conversations/{id}/resume` | `{}` | Bot hoạt động lại |
| PATCH `/api/v1/conversations/{id}/messages/{message_id}/feedback` | `{"rating":1}`, `-1` hoặc `null` | Đánh giá assistant message |

`request_id` của tin nhắn giữ ổn định khi retry cùng nội dung. Nó khác `X-Request-ID`: mã HTTP mới để truy một lần request trong log. Trạng thái turn có running/completed/failed; trạng thái conversation có active/handoff.

Lỗi có dạng `{"error":{"code":"...","message":"...","request_id":"..."}}`. 404 không có hoặc khác owner; 409 xung đột trạng thái/key/lượt đang chạy; 422 input không hợp lệ; 503 model thiếu cấu hình/lỗi/timeout/hết budget. Lỗi provider không lộ raw exception hay tự đổi sang demo.

Sẵn sàng ở /ready chỉ là kiểm DB và Ollama/model có phản hồi, chưa chứng minh model gọi tool đúng hoặc trả lời có căn cứ. Đánh giá ngữ nghĩa phải làm trên bộ ca thử riêng.
