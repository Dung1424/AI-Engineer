# API local

Swagger: http://127.0.0.1:8010/api/docs. Các endpoint nghiệp vụ bắt đầu `/api/v1`. Đăng nhập bằng cookie phiên; request ghi cần Origin hợp lệ và X-CSRF-Token từ cùng phiên. Giữ cookie khi dùng curl/Postman.

| Method/path | Body chính | Kết quả |
| --- | --- | --- |
| GET `/api/health/live` | Không | Process phản hồi |
| GET `/api/health/ready` | Không | DB và cấu hình provider mặc định; Cloudflare chưa cấu hình trả 503, đã cấu hình trả 200 với state=configured |
| GET `/api/v1/system` | Không | Model/config công khai, models theo provider, trạng thái Cloudflare/Ollama; không trả token/Account ID |
| GET `/api/v1/store` | Không | Tên cửa hàng và chính sách; không trả danh sách đơn mẫu |
| GET `/api/v1/auth/csrf` | Không | Cấp pre-session/CSRF hoặc lấy CSRF hiện tại |
| POST `/api/v1/auth/register` | `{"email":"customer@example.com","password":"..."}` | 201, chỉ customer; mật khẩu 12–128 ký tự |
| POST `/api/v1/auth/login` | Email/password | Xoay cookie và CSRF, trả user + csrf_token |
| GET `/api/v1/auth/me` | Không | Tài khoản hiện tại; 401 nếu chưa đăng nhập/hết phiên |
| POST `/api/v1/auth/logout` | `{}` | 204, thu hồi phiên và xóa cookie |
| GET `/api/v1/conversations?limit=20&offset=0` | Không | Danh sách thuộc tài khoản customer, tổng số |
| POST `/api/v1/conversations` | `{"provider":"cloudflare"}`, `demo`, `ollama` hoặc `{}` để dùng provider mặc định | 201, hội thoại mới; UI luôn gửi `{}` |
| GET `/api/v1/conversations/{id}` | Không | Hội thoại, messages, tool sources, ticket |
| PATCH `/api/v1/conversations/{id}` | `{"title":"Đơn hàng tháng này"}` | Đổi tên |
| DELETE `/api/v1/conversations/{id}` | Không | 204, xóa local có cascade |
| POST `/api/v1/conversations/{id}/messages` | `{"content":"Đổi trả thế nào?","request_id":"learning-001"}` | Assistant khi active; lưu tin khách không gọi model khi chờ/đang có nhân viên |
| POST `/api/v1/conversations/{id}/handoff` | `{"reason":"Tôi cần nhân viên hỗ trợ","request_id":"handoff-001","expected_revision":1}` | Ticket chờ, hủy lượt bot đang chạy |
| POST `/api/v1/conversations/{id}/resume` | `{"request_id":"resume-001","expected_revision":2}` | Quay lại bot khi chờ/đã kết thúc; đang có nhân viên trả 409 |
| PATCH `/api/v1/conversations/{id}/messages/{message_id}/feedback` | `{"rating":1}`, `-1` hoặc `null` | Đánh giá assistant message |

`request_id` của tin nhắn giữ ổn định khi retry cùng nội dung. Nó khác `X-Request-ID`: mã HTTP mới để truy một lần request trong log. Trạng thái turn có running/completed/failed/cancelled; trạng thái conversation có active/waiting_staff/staff_active/resolved.

Lỗi có dạng `{"error":{"code":"...","message":"...","request_id":"..."}}`. 401 chưa có phiên/hết hạn; 403 vai trò/Origin/CSRF sai; 404 không có hoặc khác customer; 409 xung đột trạng thái/key/lượt đang chạy; 422 input không hợp lệ; 429 vượt giới hạn thử; 503 model thiếu cấu hình/lỗi/timeout/hết budget. Lỗi provider không lộ raw exception hay tự đổi sang demo.

Với Cloudflare, /ready và /system chỉ kiểm cấu hình local, không gọi inference hoặc tiêu quota. State `configured` không chứng minh token còn hạn, quyền truy cập hoặc model sẵn sàng. Chạy `backend/.venv/bin/python scripts/check_cloudflare.py` từ thư mục repo để kiểm thật. Với Ollama, /ready vẫn kiểm model có trên dịch vụ. Các kiểm tra này chưa thay benchmark ngữ nghĩa M0.

Lỗi Cloudflare: `provider_auth_error` cho HTTP 401/403; `provider_rate_limited` cho HTTP 429; `provider_timeout` khi timeout; `provider_error` khi lỗi mạng/envelope/model. Chúng được trả dưới dạng 503 của ứng dụng, không chuyển nguyên body lỗi từ nhà cung cấp và không tự retry HTTP. Retry lượt chat vẫn giữ `request_id` cũ.

M2: bootstrap CSRF trước login/register; sau login dùng csrf_token mới. CSRF không nằm trong URL hoặc localStorage. /conversations và thao tác liên quan chỉ dành cho customer. 503 database_busy có Retry-After=1, 429 có Retry-After=60. Tool lookup_order chỉ nhận order_code; ActorContext được backend truyền riêng. Xem [M2_REPORT.md](M2_REPORT.md).


## Cửa hàng và quản trị M3

Các API dưới đây đã có code; dữ liệu ghi dùng cùng Origin/CSRF và cookie của M2. `limit` 1–50, mặc định 12; `offset` không âm.

| Method/path sau `/api/v1` | Quyền | Nội dung |
| --- | --- | --- |
| GET `/products`, `/products/{id}` | Công khai | Sản phẩm đang bán, danh sách có phân trang |
| POST `/orders` | Customer | Tạo đơn nguyên tử, tính giá phía server và chống đặt trùng |
| GET `/orders`, `/orders/{code}` | Customer | Chỉ đơn thuộc tài khoản, bao gồm các dòng sản phẩm tại lúc đặt |
| GET/POST `/admin/products`; GET/PATCH `/admin/products/{id}` | Admin | Thông tin, giá nguyên VND, trạng thái bán và revision |
| GET `/admin/customers?query=...&offset=0&limit=20` | Admin | Tìm khách đang hoạt động để tạo/gán đơn |
| GET/POST `/admin/orders`; GET/PATCH `/admin/orders/{code}` | Admin | Tạo đơn cho khách đã có tài khoản, cập nhật trạng thái/dự kiến giao |
| GET/POST `/admin/policies`; PATCH `/admin/policies/{code}` | Admin | Danh sách và lưu revision nháp bất biến |
| GET `/admin/policies/{code}/revisions` | Admin | Nội dung và lịch sử các revision |
| POST `/admin/policies/{code}/publish` | Admin | Chọn revision để công bố, không sửa nội dung bản cũ |

Ví dụ đặt hàng (thay product_id và giá đúng sản phẩm hiện tại):

```json
{
  "items": [{"product_id": "sample-product-1", "quantity": 1, "price_vnd": 289000}],
  "recipient_name": "Nguyễn An",
  "phone": "0901234567",
  "address": "12 Đường Hoa, Hà Nội",
  "payment_method": "cod",
  "request_id": "checkout-example-001"
}
```

Giá gửi từ client chỉ để phát hiện khách đang xác nhận giá cũ. Server kiểm với database, tính lại tổng và phí; sai giá trả `409 price_changed`, sản phẩm ngừng bán trả `409 product_unavailable`. Cùng request_id/nội dung trả lại cùng đơn; khác nội dung trả `409 request_conflict`. Không nhận customer_id/tổng tiền/trạng thái đã trả tiền trong POST của customer. POST admin thêm customer_id; các ràng buộc còn lại giữ nguyên.

PATCH sản phẩm nhận toàn bộ trường name/description/image_url/price_vnd/active và revision đang đọc. PATCH đơn nhận revision, fulfillment_status, expected_delivery, tùy chọn customer_id cho đơn mẫu/chưa có khóa checkout. Không chuyển chủ đơn khách đã đặt. Trạng thái chỉ đi pending → confirmed → shipping → delivered, hoặc pending/confirmed → cancelled. Thanh toán tách riêng: cod/unpaid hoặc demo/simulated; chưa thu tiền thật hay ghi nhận thu COD thực tế.

POST chính sách nhận code, title, sections (tối đa 4 mục có id/title/content). PATCH nhận thêm revision để kiểm xung đột; lưu tạo số phiên bản mới, không đổi bản công bố. Publish nhận revision hiện tại của policy và number của bản cần công bố. GET store và tool đọc cùng PolicyService, chỉ trả bản công bố; topic mới xuất hiện trong tool definitions mà không restart. Nguồn đã lưu trong hội thoại giữ nguyên nội dung/revision cũ.

`409 revision_conflict` yêu cầu tải lại trước khi chỉnh sửa tiếp. Khách/staff gọi khu admin bị 403, đọc đơn ngoài tài khoản trả 404. Có audit metadata cho tạo/sửa sản phẩm, đơn và lưu/công bố chính sách; không ghi địa chỉ, mật khẩu hoặc nội dung chat vào audit.


## Câu trả lời có nguồn M4

POST messages giữ content/request_id. Luồng mặc định Cloudflare/Ollama dùng một lần phân loại intent, không nhận câu trả lời tự do từ model, không gọi sửa JSON. Prototype benchmark M0/native được giữ để đối chiếu, không đi vào composition root mặc định.

POST `/api/v1/conversations/{id}/actions` nhận duy nhất `{"order_code":"MAY-1001","request_id":"order-action-001"}`. Content do backend dựng từ thao tác; không nhận câu hỏi tự do đi kèm. Endpoint có cùng quyền, CSRF, retry và nguồn kiểm như messages nhưng không gọi model. Cùng key giữa action và messages khác loại trả idempotency_conflict.

Messages có field action nullable để UI retry đúng loại thao tác. Nguồn chính sách gồm items[].revision/revision_id/sections; nguồn đơn thêm revision và fetched_at. Snapshot đơn có thể cũ hơn trạng thái DB hiện tại nhưng hiển thị thời điểm tra; quyền chủ đơn vẫn kiểm lại trước finalize. Chính sách đổi revision trước finalize trả 503 source_changed, không chốt assistant message cũ.

Lỗi 503 mới: invalid_intent_plan, invalid_reply_plan, source_changed, catalogue_too_large, tool_budget_exceeded, reply_too_large và model_busy. model_busy có Retry-After=1, không xếp hàng vô hạn. Mất kết nối/provider lỗi giữ turn failed và cho retry cùng request_id, không đổi sang demo. Metadata model/prompt/workflow/usage/độ trễ/số lượt đọc được lưu trong turn trace_json, không trả trace thô hoặc prompt qua API khách.

## Hỗ trợ hai chiều M5

| Method/path sau `/api/v1` | Quyền | Kết quả |
| --- | --- | --- |
| GET `/conversations/{id}/events?after=0&limit=100` | Khách sở hữu | Tin sau sequence, trạng thái hội thoại/ticket và cập nhật turn |
| GET `/staff/tickets?view=waiting&limit=20&cursor=...` | Staff/Admin | items, counts theo waiting/mine/closed, next_cursor |
| GET `/staff/tickets/{id}` | Staff/Admin | Lịch sử hội thoại và selected_ticket đang xem |
| GET `/staff/tickets/{id}/events?after=0&limit=100` | Staff/Admin | Các tin mới, trạng thái và selected_ticket |
| POST `/staff/tickets/{id}/claim` | Staff/Admin | Nhận ticket waiting và chuyển hội thoại sang staff_active |
| POST `/staff/tickets/{id}/messages` | Người nhận/Admin | Gửi tin staff; không gọi model |
| POST `/staff/tickets/{id}/resolve` | Người nhận/Admin | Đóng ticket; mode bot bật bot, mode resolved kết thúc hỗ trợ |

Claim nhận `{"request_id":"claim-example-001","expected_revision":1}`. Message thêm `content` 1–2000 ký tự. Resolve thêm `mode` là `bot` hoặc `resolved`. Revision này thuộc ticket; handoff/resume dùng revision của conversation. Không gửi assignee_id hoặc role từ client. Claim đồng thời có một thành công, một 409; trước khi claim không được trả lời/kết thúc.

`view=mine` chỉ ticket assigned của staff hiện tại; Admin thấy tất cả ticket assigned. Mọi staff được đọc lịch sử yêu cầu trong hộp thư, nhưng chỉ người đã nhận hoặc Admin được ghi. Khách không được đọc endpoint staff; staff không được dùng khu quản trị hoặc giả khách đọc hội thoại qua endpoint customer. Các yêu cầu legacy không nằm trong hộp thư.

`ticket` là ticket mới nhất của hội thoại, `selected_ticket` là ticket cụ thể nhân viên đã mở. Xem ticket cũ vẫn thấy lịch sử hội thoại cập nhật nhưng không được dùng ticket đã đóng để trả lời cho lần hỗ trợ mới. Ticket có status waiting/assigned/resolved/cancelled cùng assignee_id, revision và mốc thời gian.

Mọi tin có sequence tăng theo hội thoại; turn_id nullable cho tin khách gửi tới nhân viên, staff và system. Tin không qua model có model_rounds/tool_calls bằng 0. `cursor` là sequence cuối của trang trả về; `has_more=true` yêu cầu đọc tiếp với cursor mới. `limit` 1–100. `turn_updates` cập nhật trạng thái turn đã nằm trước cursor, gồm lượt bot bị cancelled khi handoff.

Giao diện poll mỗi 3 giây, ghép theo ID/sequence và bỏ response cũ. Phân trang inbox dùng next_cursor nguyên vẹn, không tự tính offset. Retry các lệnh ghi phải giữ cùng request_id, revision và nội dung; cùng key khác payload trả idempotency_conflict. Kết quả replay là snapshot của thao tác gốc, nên đọc events để nhận trạng thái mới nhất. Handoff/resume vẫn cho phép bỏ request_id/expected_revision để tương thích client cũ, nhưng khi đó không có đủ bảo đảm retry do client giữ key; UI mới luôn gửi cả hai.

Handoff hủy turn running và tăng bot_epoch trong cùng transaction. Kết quả model đến sau bị chặn kể cả khách đã chuyển lại bot. Hủy request HTTP hoặc dừng phí inference ở nhà cung cấp không được bảo đảm. Khách vẫn gửi được tin khi waiting_staff/staff_active; resolved trả 409 conversation_resolved. Khách tự resume khi staff_active trả 409 staff_active.
