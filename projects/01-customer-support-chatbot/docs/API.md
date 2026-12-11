# API local

Swagger: http://127.0.0.1:8010/api/docs. Các endpoint nghiệp vụ bắt đầu `/api/v1`. Cookie phiên được tạo tự động; giữ cookie khi dùng curl/Postman để mở lại đúng hội thoại.

| Method/path | Body chính | Kết quả |
| --- | --- | --- |
| GET `/api/health/live` | Không | Process phản hồi |
| GET `/api/health/ready` | Không | DB và cấu hình provider mặc định; Cloudflare chưa cấu hình trả 503, đã cấu hình trả 200 với state=configured |
| GET `/api/v1/system` | Không | Model/config công khai, models theo provider, trạng thái Cloudflare/Ollama; không trả token/Account ID |
| GET `/api/v1/store` | Không | Tên cửa hàng và chính sách; không trả danh sách đơn mẫu |
| GET `/api/v1/conversations?limit=20&offset=0` | Không | Danh sách của phiên, tổng số |
| POST `/api/v1/conversations` | `{"provider":"cloudflare"}`, `demo`, `ollama` hoặc `{}` để dùng provider mặc định | 201, hội thoại mới; UI luôn gửi `{}` |
| GET `/api/v1/conversations/{id}` | Không | Hội thoại, messages, tool sources, ticket |
| PATCH `/api/v1/conversations/{id}` | `{"title":"Đơn hàng tháng này"}` | Đổi tên |
| DELETE `/api/v1/conversations/{id}` | Không | 204, xóa local có cascade |
| POST `/api/v1/conversations/{id}/messages` | `{"content":"Đổi trả thế nào?","request_id":"learning-001"}` | Assistant message và replayed |
| POST `/api/v1/conversations/{id}/handoff` | `{"reason":"Tôi cần nhân viên hỗ trợ"}` | Ticket local, bot tạm dừng |
| POST `/api/v1/conversations/{id}/resume` | `{}` | Bot hoạt động lại |
| PATCH `/api/v1/conversations/{id}/messages/{message_id}/feedback` | `{"rating":1}`, `-1` hoặc `null` | Đánh giá assistant message |

`request_id` của tin nhắn giữ ổn định khi retry cùng nội dung. Nó khác `X-Request-ID`: mã HTTP mới để truy một lần request trong log. Trạng thái turn có running/completed/failed; trạng thái conversation có active/handoff.

Lỗi có dạng `{"error":{"code":"...","message":"...","request_id":"..."}}`. 404 không có hoặc khác owner; 409 xung đột trạng thái/key/lượt đang chạy; 422 input không hợp lệ; 503 model thiếu cấu hình/lỗi/timeout/hết budget. Lỗi provider không lộ raw exception hay tự đổi sang demo.

Với Cloudflare, /ready và /system chỉ kiểm cấu hình local, không gọi inference hoặc tiêu quota. State `configured` không chứng minh token còn hạn, quyền truy cập hoặc model sẵn sàng. Chạy `backend/.venv/bin/python scripts/check_cloudflare.py` từ thư mục repo để kiểm thật. Với Ollama, /ready vẫn kiểm model có trên dịch vụ. Các kiểm tra này chưa thay benchmark ngữ nghĩa M0.

Lỗi Cloudflare: `provider_auth_error` cho HTTP 401/403; `provider_rate_limited` cho HTTP 429; `provider_timeout` khi timeout; `provider_error` khi lỗi mạng/envelope/model. Chúng được trả dưới dạng 503 của ứng dụng, không chuyển nguyên body lỗi từ nhà cung cấp và không tự retry HTTP. Retry lượt chat vẫn giữ `request_id` cũ.
