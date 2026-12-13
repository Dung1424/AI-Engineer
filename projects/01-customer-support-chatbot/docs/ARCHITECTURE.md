# Kiến trúc và luồng xử lý

## Tách lớp để biết phải sửa ở đâu

`main.py` là composition root: đọc Settings, tạo engine/session factory, ghép repository, tool và provider, đăng ký routes/middleware rồi quản lý đóng tài nguyên. Những file còn lại không tự import instance `app` để tìm dependency.

Route nhận schema Pydantic và `RequestContext` của phiên, gọi ConversationService, SupportService hoặc ChatService qua dependency FastAPI. `api/dependencies.py` là điểm duy nhất lấy bundle service từ app.state; các service dùng chung trong process, còn ActorContext từ phiên đăng nhập, request_id và bộ đếm tool thuộc từng request/lượt. Repository tự mở session/transaction nên không giữ DB session sống suốt request model.

```mermaid
flowchart TD
    UI["Vue: hội thoại và nguồn"] --> API["FastAPI: route và dependency"]
    API --> CHAT["ChatService"]
    API --> APP["ConversationService và SupportService"]
    CHAT --> TURN["TurnRepository"]
    APP --> CONV["ConversationRepository"]
    CHAT --> ORCH["BoundedChatProvider: intent và ReplyPlan"]
    CHAT --> DEMO["DemoProvider tham chiếu"]
    ORCH --> CLIENT["LLMClient: Cloudflare hoặc Ollama"]
    ORCH --> EXEC["ToolExecutor theo lượt"]
    DEMO --> EXEC
    EXEC --> TOOLS["StoreTools: schema và nguồn"]
    TOOLS --> ORDER["OrderRepository"]
    TURN --> DB[("SQLite")]
    CONV --> DB
    ORDER --> DB
```

ChatProvider.reply giữ giao ước BotReply với ChatService. main.py ghép trực tiếp ChatOrchestrator với CloudflareClient/OllamaClient. CloudflareProvider/OllamaProvider là lớp tương thích mỏng cho script/test cũ; vòng model/tool không còn trong adapter. LLMClient.complete chỉ gửi/nhận message chuẩn, ánh xạ envelope và lỗi; OllamaClient tự chuyển message chuẩn sang giao thức native. Demo dùng cùng ToolExecutor nhưng không gọi LLM. SystemService trả thông tin công khai/readiness; composition root đóng HTTP client và engine khi dừng.

`services/chat_workflow.py` giữ system prompt có phiên bản `support.native.1` và ngân sách gọi model/timeout. Nội dung prompt được giữ nguyên từ baseline. Bộ đếm tool, số tra đơn và sources được tạo mới mỗi lượt; không nằm trên singleton dùng chung. Intent vẫn là prototype riêng đã benchmark, chưa thay đường chat này.

## Một lần gửi tin nhắn đi qua đâu?

1. UI tạo hội thoại bằng `{}` theo provider mặc định của backend khi chưa có hội thoại; không có bộ chọn model hoặc demo. UI sinh `request_id` và gửi content. FastAPI kiểm kiểu strict, độ dài và trường dư; middleware gán request ID của HTTP, giới hạn body và tìm scope phiên.
2. Repository mở transaction SQLite `BEGIN IMMEDIATE`, kiểm owner, key, trạng thái hội thoại và lượt đang chạy. Nó lưu turn/user message rồi commit.
3. ChatService gọi ChatOrchestrator **sau khi transaction đã đóng**. HTTP chậm không giữ writer lock database.
4. Client Cloudflare/Ollama trả đề xuất tool về orchestrator; ToolExecutor kiểm ngân sách/định danh, StoreTools kiểm allowlist và schema. Tool tra đơn chỉ dùng mã đã có trong lời khách; OrderRepository kiểm customer_id từ ActorContext và phiên còn hiệu lực. Tool result trả vào vòng chat; tối đa 4 lượt model và 6 tool calls, kể cả đề xuất bị từ chối. Vòng model cuối không được đọc thêm nguồn vì không còn lượt chốt trả lời.
5. Repository mở transaction mới, kiểm attempt token còn hiện hành, lưu assistant message + nguồn + trạng thái completed cùng lần commit.
6. UI đọc lại detail và danh sách. Nguồn được render từ output tool; nội dung model được Vue escape dưới dạng text.

```mermaid
flowchart TD
    A["Reserve turn và user message"] --> B["Commit, thả khóa DB"]
    B --> C["Gọi model và tool"]
    C --> D{"Kết quả hợp lệ?"}
    D -->|Có| E["Kiểm attempt token, lưu reply và completed"]
    D -->|Không| F["Lưu failed và mã lỗi"]
    F --> G["Retry cùng request_id"]
    G --> A
```

Không stream token ở bản này: một response hoàn chỉnh giúp thấy rõ lúc nào reply được xác nhận và lưu. Giao diện hiển thị trạng thái chờ; đóng tab không đồng nghĩa backend đã hủy HTTP request tới model.

## Gửi trùng, cạnh tranh và process bị ngắt

`UNIQUE(conversation_id, request_id)` định danh một yêu cầu logic. Cùng key/cùng content đã completed trả lại assistant message cũ, `replayed=true`. Cùng key nhưng content khác báo 409. Request thất bại có thể thử lại cùng key, không tạo thêm user message.

Một partial unique index giới hạn mỗi hội thoại một turn running. Writer lock chỉ giữ trong reserve/finalize; hội thoại khác vẫn có thể ghi khi model đang chờ. Trong một hội thoại, gửi lượt bot mới và xóa bị chặn khi có turn running còn hiệu lực. Handoff chủ động hủy turn đang chạy, tăng bot_epoch và ghi system event cùng transaction. Đổi tên không thay nội dung hay trạng thái lượt đang chạy.

Lease mặc định 150 giây cho phép phục hồi khi process chết, thay vì kẹt running mãi. Khi lease hết, retry/new request có thể thay thế lượt cũ. Attempt token mới bảo vệ bước finalize: kết quả muộn của attempt cũ bị từ chối. Lease không là cơ chế hard kill tiến trình model và chưa là distributed lock cho hệ nhiều máy.

Nếu crash sau nhận kết quả model nhưng trước commit, retry có thể gọi model lần nữa. Ứng dụng bảo vệ một cặp message đã commit, không hứa một lần gọi model duy nhất. Tool hiện chỉ đọc, nên không phát sinh hoàn tiền/gửi email khi gọi lại.

## Phiên, dữ liệu và ranh giới quyền

M2 dùng pre-session và authenticated session lưu trong bảng sessions. Cookie ngẫu nhiên 256-bit chỉ giữ ở trình duyệt; DB giữ SHA256 và CSRF riêng. ActorContext do backend tạo, không nhận role/customer_id từ body hoặc model. Mọi truy cập hội thoại/tin nhắn/ticket/feedback kiểm customer_id; tool đơn chỉ nhận order_code và đọc trong phạm vi tài khoản. Thu hồi phiên/đổi chủ đơn được kiểm lại trước finalize.

Cookie HttpOnly/SameSite=Strict, Secure cấu hình theo HTTP loopback hoặc HTTPS. Mọi request ghi cần Origin và CSRF khớp phiên, kể cả login/register. Giao diện giữ CSRF trong bộ nhớ và hủy view/polling khi đổi tài khoản. Chi tiết handshake, migration, giới hạn và CLI trong [M2_REPORT.md](M2_REPORT.md).

Tool không nhận URL provider, đường dẫn file, SQL hoặc code từ model. Hai tool cho phép là đọc chính sách và tra đơn; lookup chỉ một lần mỗi lượt để hạn chế dò thông tin. Các nguồn đã dùng được lưu riêng khỏi model text, nhưng chưa có bộ kiểm chứng mọi câu model nói đều được nguồn hỗ trợ.

Ticket được tạo từ thao tác người dùng trên UI; model không có tool tự phê duyệt, hoàn tiền hoặc tự gửi yêu cầu tới người khác. Handoff chuyển conversation sang waiting_staff; khách vẫn gửi được tin nhưng không gọi model. Staff claim chuyển staff_active. Người nhận hoặc Admin nhắn/kết thúc/chuyển về bot; khách chỉ tự resume khi đang chờ hoặc đã kết thúc. Các lần hỗ trợ được lưu thành ticket riêng.

## Database và thay đổi schema

Alembic `0001` đóng băng schema khởi tạo; không import metadata hiện hành để tạo bảng trong migration cũ. Lệnh init-db áp dụng migration và bật WAL; seed-demo là thao tác riêng. Server yêu cầu database đã migrate, không chạy create_all trong request.

Bảng conversations lưu owner/provider/status; turns lưu idempotency, lease, attempt và kết quả; messages lưu nội dung/rating; orders giữ fixture; tickets giữ yêu cầu local. Foreign keys có ON DELETE CASCADE; SQLite bật foreign_keys, busy_timeout và synchronous=FULL ở từng connection; WAL được bật khi init-db. Xóa hội thoại là xóa thật trong local DB, nên UI hỏi xác nhận.

Cấu hình này dành cho một máy và SQLite. Nếu chuyển PostgreSQL, cần thay khóa/partial index tương ứng và kiểm lại concurrency, không chỉ đổi URL rồi tuyên bố đã hỗ trợ.

## Các giới hạn được đặt rõ

| Giới hạn | Giá trị mặc định | Ý nghĩa |
| --- | ---: | --- |
| Tin nhắn người dùng | 2000 ký tự | Chặn input quá dài |
| Body HTTP ghi | 16384 bytes | Middleware chặn khi đọc stream body |
| Một hội thoại | 100 lượt | Giữ lượng dữ liệu trả detail có giới hạn |
| Context lịch sử | 10 cặp, 16000 ký tự | Chỉ cặp completed, ưu tiên gần nhất |
| Vòng model | 4 | Chặn agent loop vô hạn |
| Tool calls | 6, lookup tối đa 1 | Giới hạn quyền thực thi và dò đơn |
| Timeout | 45 giây | Kiểm thời gian giữa lượt và timeout HTTP từng lần gọi |

Timeout HTTP theo phase/hoạt động không là hard wall-clock deadline cho mọi trường hợp blocking. Đã có benchmark API trên fixture tại M0; chưa có worker, queue, durable token stream hoặc kiểm tải/tự scale; bản local giúp thấy ranh giới nghiệp vụ trước khi thêm vận hành.


## Cửa hàng và quản trị M3

`api/commerce_routes.py` nhận schema riêng trong `domain/commerce_schemas.py`, gọi CommerceService và PolicyService qua dependency. CommerceRepository giữ transaction ngắn, kiểm lại ActorContext/vai trò trước thao tác. Checkout lấy giá từ products, lưu Order/OrderItem/CheckoutRequest cùng transaction; snapshot tên/giá không thay khi admin sửa sản phẩm. Request key gắn với customer_id và hash nội dung, khóa writer SQLite bảo vệ hai request đồng thời. Tổng tiền mới là số nguyên VND; trường total dạng chuỗi được giữ để tương thích tool và lịch sử M2.

PolicyRepository chỉ thêm PolicyRevision, không sửa nội dung revision đã lưu. Policy giữ con trỏ số phiên bản công bố và revision để kiểm xung đột chỉnh sửa. PolicyService là nguồn dùng chung cho StoreTools và SystemService; dữ liệu fixture chỉ nằm trong sample_policies.py/seed-demo. Runtime không đọc chính sách từ hằng số. Kiểm ngữ nghĩa toàn bộ câu model và ngăn finalize nguồn chính sách vừa đổi vẫn thuộc M4.

Vue dùng ba bố cục: StoreNav với trang shop/cart/checkout/orders và đường sang chat; AdminLayout với products/orders/policies; SupportView tại /staff có inbox và hội thoại riêng cho staff/Admin. useCart giữ state trong bộ nhớ và xóa khi logout/đổi người, giữ giỏ khách vãng lai khi đăng nhập. Checkout giữ payload/request_id khi kết quả chưa rõ, khóa sửa và gửi lại đúng nội dung. Focus chỉ kiểm phiên và quyền, không chuyển admin đang nhập về account. Giỏ không được lưu qua reload trong bản này.

Phí giao hàng cố định trong bản local: 30.000đ, miễn từ 500.000đ. Chỉnh câu chữ chính sách không tự thay quy tắc tính phí; nếu thay mức phí phải đồng bộ nghiệp vụ checkout, chính sách và kiểm thử. COD chỉ tạo đơn chưa thanh toán; demo chỉ mô phỏng, không có cổng thu tiền/webhook. Các giới hạn và kết quả nghiệm thu hiện tại ở M3_REPORT.md.


## Luồng sản phẩm M4 và phần tham chiếu

Từ 12/12, main.py ghép BoundedChatProvider cho Cloudflare/Ollama. Các mô tả native ChatOrchestrator/ToolExecutor ở trên là đường tham chiếu M1; prototype IntentClassifier/IntentWorkflow M0 cũng giữ riêng, không sửa benchmark/hash cũ. Schema sản phẩm là domain/support_intents.py; SupportClassifier gửi danh mục công khai và tối đa bốn lời khách trước, không gửi nội dung nguồn hoặc dữ liệu đơn trở lại model. Lời assistant không là nguồn mã đơn.

BoundedChatProvider kiểm tham chiếu đoạn lời gốc/mã ứng viên, topic thuộc catalogue đang công bố, intent không trùng và ngân sách trước khi đọc đơn. Hai nhánh được phép là chính sách công bố và đơn theo ActorContext. Backend tự tạo ReplyPlan; ReplyValidator kiểm từng ý, trạng thái, source/section/field; AnswerRenderer chỉ dùng dữ liệu nguồn/mẫu cố định. Mọi section của topic hiện được giữ để không bỏ điều kiện áp dụng. Quá ngân sách catalogue hoặc câu trả lời báo lỗi, không cắt ngầm.

InferenceLimiter dùng chung cho hai provider, không chờ hàng đợi; mặc định hai lượt model trong process và một lượt/khách. Deadline kiểm trước/sau phân loại và giữa các lần đọc, ngoài HTTP timeout; không khẳng định đây là hard cancellation ở nhà cung cấp. Action tra đơn là schema riêng, không cho kèm câu tự do và không chiếm lượt model.

Migration 0004 thêm reply_plan_json/trace_json/action_json vào turns và bot_epoch vào conversations. Finalize kiểm attempt, trạng thái và epoch; kiểm lại phiên/chủ đơn, cùng revision công bố của mọi policy source. Đơn đổi trạng thái vẫn giữ snapshot/fetched_at đã đọc; mất quyền thì chặn. Source_changed lưu turn failed, retry cùng key chứ không tự gọi model lại. Trace gồm metadata/số đo đã lọc, không có mật khẩu, cookie, prompt hoặc nội dung chat.

## Tiếp nhận và polling M5

**Bổ sung hiện hành 13/12:** bot dùng `support.intent.9` / `support.bounded.6`. Model chọn evidence_ids/order_refs từ dữ liệu backend, phân biệt yêu cầu thật với phủ định và thông tin nền. Backend gắn thêm vị trí mã đã chọn vào căn cứ khi mã được nhắc ở đoạn trước, không buộc câu chứa đại từ phải lặp lại mã. Từng ý được kiểm độc lập; lỗi một ý giữ các ý khác (`classification_status=partial`), vỏ JSON hỏng dẫn tới thông báo lỗi xử lý (`processing_fallback`). `dialogue_state` tách đối tượng đơn, việc chờ mã/chọn mã và chủ đề chính sách. Hỏi chính sách/xã giao không xóa đơn. TTL riêng mặc định 30 phút yêu cầu xác nhận mã cũ, không bắt nhập lại từ đầu. Qua bot_epoch chỉ giữ tham chiếu tối thiểu để xác nhận; tác vụ cũ không tiếp tục. Hai trường bắt buộc reset_order_context/reference_confirmed mô tả cập nhật; backend kiểm ràng buộc xác nhận, quyền và nguồn mới. Không gọi model lần hai. Chi tiết và giới hạn bằng chứng trong [CONVERSATION_HANDLING.md](CONVERSATION_HANDLING.md).

`api/support_routes.py` → `SupportService` → `TicketRepository` là đường hỗ trợ. Mọi lệnh ghi kiểm lại phiên/vai trò và dùng BEGIN IMMEDIATE; cạnh tranh claim được kiểm trong khóa writer. Message/resolve yêu cầu đúng assignee hoặc Admin, ticket revision và trạng thái hội thoại. `support_operations` lưu fingerprint/kết quả theo actor_id + request_id để replay sau mất kết nối, kể cả ticket đã đóng. Kết quả cũ không được làm lùi revision trên UI.

Migration 0005 bỏ unique ticket theo conversation để giữ lịch sử, thay bằng partial unique index cho waiting/assigned. CHECK bảo vệ role/author/turn/client_message_id của tin; sequence và client message có khóa unique. Tin staff/system không tạo Turn. `append_message` cấp sequence và tăng message_cursor trong cùng transaction; events đọc snapshot gồm metadata và các tin sau cursor, còn turn_updates phản ánh cancellation của các tin cũ.

`useSupport` poll inbox/events mỗi 3 giây, giữ key/payload cho thao tác chưa rõ kết quả. `useChat` dùng cùng cách ghép events. Version lựa chọn bỏ response của ticket đã đóng/đổi; cursor và revision chỉ tăng. Bản nháp nhân viên giữ theo ticket trong bộ nhớ; reload mất bản nháp nhưng lịch sử đã commit còn nguyên. Bảng nguồn chỉ dựng khi mở, hiển thị nổi trên khu nhân viên để không chiếm vùng hội thoại. Chi tiết kiểm chứng và giới hạn trong [M5_REPORT.md](M5_REPORT.md).

Mã đơn đứng riêng được đọc trực tiếp theo quyền; câu ghép và mã sai định dạng vẫn qua phân loại. Không có fallback âm thầm khi AI lỗi.
