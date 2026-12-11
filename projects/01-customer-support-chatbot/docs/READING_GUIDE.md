# Đọc project từ một yêu cầu cụ thể

Mục tiêu là theo được câu “Chính sách đổi trả thế nào?” từ UI tới dữ liệu lưu, rồi tự sửa một phần mà không làm các lớp khác rối theo.

## Buổi 1: xem chương trình đang làm gì

Cấu hình Cloudflare ở backend, chạy app, hỏi đổi trả rồi mở nguồn. Giao diện tự tạo hội thoại theo cấu hình backend, không chọn model hoặc luồng mẫu. Tool trả chính sách 7 ngày từ `services/store_tools.py`; provider dùng tool calling để lấy nguồn. Demo/Ollama cũ chỉ giữ cho kiểm thử và đối chiếu.

Mở `domain/schemas.py`: SendMessage có content và request_id. Thử gửi trường lạ ở Swagger, server trả 422. Schema là hợp đồng request, chưa phải phép kiểm owner hoặc quyền tra đơn.

## Buổi 2: theo backend theo thứ tự

| Đọc file | Tìm điều cần giải thích |
| --- | --- |
| `api/routes.py` | Route messages chuyển input cho ChatService, không tính nghiệp vụ ở đây |
| `services/chat.py` | Reserve, gọi provider, complete hoặc fail |
| `repositories/turns.py` | Key được kiểm ở đâu, khóa được thả lúc nào, retry có thêm user message không |
| `providers/cloudflare.py` | Luồng model/tool hiện tại qua Workers AI |
| `providers/cloudflare_client.py` | HTTP/envelope/lỗi được tách khỏi nghiệp vụ thế nào |
| `services/store_tools.py` | Vì sao chỉ có hai tool, vì sao phải khớp mã và email |
| `repositories/models.py` | Ràng buộc unique/cascade nào bảo vệ dữ liệu |
| `main.py` | Những dependency trên được ghép ở đâu |

Chạy test `test_provider_failure_retry_keeps_single_user_message` rồi đọc từng assert. Nó kiểm việc có ích về nghiệp vụ: lỗi một lần, thử lại thành công, DB vẫn chỉ một tin người dùng. Không phải chỉ kiểm một method được gọi.

## Buổi 3: đọc frontend

`App.vue` ghép màn hình và nối sự kiện. Component Sidebar/Welcome/Composer/MessageBubble/StoreContext nhận props và emit, không tự gọi fetch. `useChat.ts` quản lý state và xử lý hai request tới lệch thứ tự. `services/api.ts` là chỗ duy nhất dựng URL và chuẩn hóa lỗi.

Thử gửi ở hội thoại A rồi chọn B khi A đang chờ. Kết quả A phải lưu vào A, không được xuất hiện như câu trả lời của B. Test composable giữ tình huống này để tránh lỗi khi sau này đổi provider chậm hơn.

## Bài tự mở rộng có thứ tự

Đầu tiên thêm một chính sách bảo hành, cho tool schema nhận topic tương ứng và thêm test. Sau đó thêm bộ câu hỏi đánh giá model thật về chính sách và yêu cầu thiếu thông tin. Chỉ khi hiểu cả hai mới thêm tool có effect, ví dụ tạo yêu cầu đổi trả; effect phải có quyền, xác nhận và idempotency riêng.

Không cần thay kiến trúc mỗi khi thêm một endpoint. Tìm đúng trách nhiệm, thêm code/test ở lớp đó, rồi chạy cả test và build trước khi đổi tiếp.
