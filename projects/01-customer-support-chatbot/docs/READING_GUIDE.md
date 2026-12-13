# Đọc project từ một yêu cầu cụ thể

Mục tiêu là theo được câu “Chính sách đổi trả thế nào?” từ UI tới dữ liệu lưu, rồi tự sửa một phần mà không làm các lớp khác rối theo.

## Buổi 1: xem chương trình đang làm gì

Cấu hình Cloudflare ở backend, chạy app, đăng ký/đăng nhập rồi hỏi đổi trả rồi mở nguồn. Giao diện tự tạo hội thoại theo cấu hình backend, không chọn model hoặc luồng mẫu. Tool đọc chính sách đang công bố từ `PolicyService`/`PolicyRepository`; dữ liệu mẫu khởi đầu có thời hạn 7 ngày. ChatOrchestrator điều phối client và ToolExecutor để lấy nguồn. Demo/Ollama cũ chỉ giữ cho kiểm thử và đối chiếu.

Mở `domain/schemas.py`: SendMessage có content và request_id. Thử gửi trường lạ ở Swagger, server trả 422. Schema là hợp đồng request; ActorContext lấy từ phiên và repository kiểm customer_id mới quyết định quyền.

## Buổi 2: theo backend theo thứ tự

| Đọc file | Tìm điều cần giải thích |
| --- | --- |
| `api/routes.py` | Route messages chuyển input cho ChatService, không tính nghiệp vụ ở đây |
| `services/chat.py` | Reserve, gọi provider, complete hoặc fail |
| `repositories/turns.py` | Key được kiểm ở đâu, khóa được thả lúc nào, retry có thêm user message không |
| `services/chat_orchestrator.py` | Vòng model/tool dùng chung, timeout và trần số lần gọi |
| `services/chat_workflow.py` | Prompt và phiên bản của workflow native tham chiếu |
| `services/tool_executor.py` | Bộ đếm theo lượt, kiểm mã/email và chuyển sang StoreTools |
| `api/dependencies.py` | Cấp service và owner theo từng request |
| `services/conversations.py`, `services/support.py` | Ranh giới nghiệp vụ hội thoại và hỗ trợ trước repository |
| `providers/cloudflare_client.py` | HTTP/envelope/lỗi được tách khỏi nghiệp vụ thế nào |
| `services/store_tools.py` | Tool chỉ nhận mã đơn; ActorContext truyền riêng, không nhận email/customer_id từ model |
| `services/auth.py`, `repositories/sessions.py` | Pre-session, CSRF, xoay/thu hồi phiên và kiểm actor mới nhất |
| `repositories/models.py` | Ràng buộc unique/cascade nào bảo vệ dữ liệu |
| `main.py` | Những dependency trên được ghép ở đâu |

Chạy test `test_provider_failure_retry_keeps_single_user_message` rồi đọc từng assert. Nó kiểm việc có ích về nghiệp vụ: lỗi một lần, thử lại thành công, DB vẫn chỉ một tin người dùng. Không phải chỉ kiểm một method được gọi.

## Buổi 3: đọc frontend

`App.vue` giữ RouterView và đồng bộ phiên; `views/chat/ChatView.vue` ghép màn hình chat và nối sự kiện. Component Sidebar/Welcome/Composer/MessageBubble/StoreContext nhận props và emit, không tự gọi fetch. `useChat.ts` quản lý state và xử lý hai request tới lệch thứ tự. `services/api.ts` là chỗ duy nhất dựng URL và chuẩn hóa lỗi.

Thử gửi ở hội thoại A rồi chọn B khi A đang chờ. Kết quả A phải lưu vào A, không được xuất hiện như câu trả lời của B. Test composable giữ tình huống này để tránh lỗi khi sau này đổi provider chậm hơn.

## Bài tự mở rộng có thứ tự

Đầu tiên dùng giao diện Admin tạo chính sách bảo hành theo section, công bố và kiểm topic tự xuất hiện trong tool definitions; không sửa enum Python để thêm topic. Sau đó thêm bộ câu hỏi đánh giá model thật về chính sách và yêu cầu thiếu thông tin. Chỉ khi hiểu cả hai mới thêm tool có effect, ví dụ tạo yêu cầu đổi trả; effect phải có quyền, xác nhận và idempotency riêng.

Không cần thay kiến trúc mỗi khi thêm một endpoint. Tìm đúng trách nhiệm, thêm code/test ở lớp đó, rồi chạy cả test và build trước khi đổi tiếp.


## Buổi 4: đặt hàng và công bố chính sách

1. Đọc views/shop/ShopView.vue → useCart.ts → CheckoutView.vue → services/commerce.ts. Chú ý giá khách đã xác nhận, khóa sửa đơn khi chưa rõ kết quả và giữ cùng request_id khi thử lại.
2. Đọc api/commerce_routes.py → services/commerce.py → repositories/commerce.py. Tìm vị trí kiểm actor, tính phí, lưu snapshot và transaction Order/OrderItem/CheckoutRequest.
3. Mở khu Admin: ProductsView.vue, OrdersView.vue, PoliciesView.vue. Theo thao tác lưu nháp/công bố tới services/policies.py và repositories/policies.py. Bản nháp và bản công bố khác nhau ở đâu?
4. Chạy tests/test_commerce.py: hai request đồng thời chỉ tạo một đơn; khách khác không thấy đơn; sửa giá không đổi snapshot; công bố chính sách mới không đổi nguồn chat đã lưu. Phân biệt kiểm API/component với việc dùng thử toàn bộ trình duyệt sau restart.


## Buổi 5: phân loại và dựng câu trả lời M4

Theo main.py → services/bounded_chat.py → providers/support_classifier.py. Model trả intent/topic, mốc căn cứ, đích mã đơn trong danh sách ứng viên và quan hệ yêu cầu/phủ định/thông tin nền. Đọc services/dialogue_context.py để hiểu vì sao mã được nhắc trong câu chưa chắc là mã cần tra và vì sao hỏi nối tiếp dùng trạng thái đã xác minh. Đọc domain/reply_plan.py, services/reply_validator.py và services/answer_renderer.py để thấy vì sao số tiền/số ngày không có chỗ đi từ model vào câu trả lời. Native ChatOrchestrator ở các buổi trước giữ làm tham chiếu lịch sử.

Đọc TurnRepository.complete: trước commit kiểm phiên/chủ đơn, revision chính sách, attempt và bot_epoch. Chạy test_bounded_chat.py và test_support_smoke.py; phân biệt model mô phỏng với scripts/check_m4.py gọi API thật. Source_changed phải làm failed và không ghi assistant message, còn đơn đổi trạng thái được giữ snapshot có thời điểm.

## Buổi 6: nhân viên tiếp quản M5

Trước khi đi tiếp, đọc [Hội thoại xã giao và ngoài chủ đề](CONVERSATION_HANDLING.md). Theo dõi cách một câu “hôm nay ngày đẹp” đi qua bộ phân loại và bộ dựng câu; so sánh với lời hỏi lại khi JSON sai và sự cố thật khi mất kết nối. Chạy `test_conversation_handling.py` để kiểm câu ghép vẫn giữ phần nghiệp vụ và câu xã giao không tra lại đơn cũ.

Mở hai phiên đăng nhập riêng: khách yêu cầu hỗ trợ, nhân viên vào `/staff` để nhận và trả lời. Theo `views/staff/SupportView.vue` → `composables/useSupport.ts` → `services/support.ts` → `api/support_routes.py` → `services/support.py` → `repositories/tickets.py`. So sánh revision của ticket với revision của conversation; vì sao retry phải giữ nguyên revision đã gửi?

Đọc `repositories/messages.py` và migration `0005_staff_support.py`: tin staff/system không cần turn, mỗi tin vẫn có sequence duy nhất. Theo endpoint events và `services/conversation-events.ts`: cursor nhận tin mới, turn_updates cập nhật lượt cũ bị hủy. Khi mở ticket đã kết thúc và có lần hỗ trợ mới, selected_ticket và ticket khác nhau thế nào?

Chạy `test_staff_support.py` để xem claim đồng thời, replay sau resolve, chặn staff khác và handoff lúc bot đang chạy. `test_staff_migration.py` kiểm nâng database M4 có tin nhắn/customer/legacy. Frontend có `useSupport.test.ts` kiểm response cũ và retry; `views/staff/support.test.ts` kiểm nhận, trả lời, bàn giao và đóng bảng nguồn bằng nút giao diện. Các test dùng model mô phỏng; việc kiểm bot thật sau bàn giao được ghi riêng trong [M5_REPORT.md](M5_REPORT.md).


## Ngữ cảnh nhiều lượt

Đọc `domain/dialogue_state.py` → `services/dialogue_context.py` → `repositories/turns.py`: đối tượng đơn không bị ghi đè bởi một câu hỏi chính sách. Thời gian xác nhận theo tham chiếu, không theo số lượt xã giao. Xem `test_dialogue_memory.py` và hai ca bàn giao cuối `test_staff_support.py` để phân biệt giữ thông tin tham chiếu với tự tiếp tục một tác vụ. Bộ kiểm nguồn/quyền vẫn áp dụng cho mỗi lần đọc mới.
