# Kế hoạch triển khai Repo 01 — Mây Support

Ngày lập: 10/12/2026. Cập nhật: 14/12/2026. Bản chỉnh sau review: 15. Trạng thái: **M1–M5 hoàn tất trong phạm vi local; đã cải tiến phân loại nhiều ý, ngữ cảnh đơn, xác nhận lại và tra mã đứng riêng. M0 còn việc môi trường; M6 đánh giá độc lập và M7 bàn giao chưa hoàn tất.**

Quyết định ngày 11/12/2026: chọn `@cf/zai-org/glm-4.7-flash` trên Cloudflare Workers AI với workflow intent một lần gọi làm hướng tích hợp tiếp theo. Baseline đạt 16/16 lượt, p95 8,187469 giây; variations đạt 31/31 lượt, p95 1,539482 giây. Đây là kết quả API thật trên fixture, đã lưu báo cáo gốc. Ghi nhận lịch sử M0: khi đo, chatbot/.env còn dùng cấu hình cũ. Đến 12/12, M4 đã đổi cấu hình local sang GLM và luồng intent sản phẩm; script smoke trong sandbox từng bị chặn kết nối; bộ phát triển qua trình duyệt sau đó đạt 24/24 với nguồn DB thật. Vue, FastAPI và SQLite vẫn chạy trên máy. Các thử nghiệm hai pha không đạt được giữ nguyên làm bằng chứng lịch sử.

## 1. Đích đến của bản đầu tiên

Xây ứng dụng hỗ trợ **một cửa hàng**: khách mua hàng, hỏi chính sách và đơn của mình; bot tra dữ liệu có kiểm quyền, nhân viên nhận cuộc trò chuyện khi cần người xử lý. Admin quản lý sản phẩm, chính sách và đơn. Mục tiêu học là nối giao diện, API, database và LLM thành luồng có nguồn, giữ ngữ cảnh và chuyển nhân viên rõ ràng.

Bổ sung theo yêu cầu ngày 11/12/2026: phải có ba giao diện theo vai trò — khách mua hàng và chat, admin quản lý, staff hỗ trợ. Phần mua hàng là luồng tối giản phục vụ tạo đơn để thực hành chăm sóc khách hàng; trọng tâm vẫn là chatbot, nguồn dữ liệu, phân quyền và chuyển tiếp cho nhân viên. Phạm vi này nằm ở M3 cho khách/admin và M5 cho staff; hiện cả ba khu đã có code và kiểm chứng local, chi tiết trong báo cáo từng mốc.

“Làm thật” trong đợt này nghĩa là API, database, phân quyền, model và luồng nhân viên hoạt động từ đầu đến cuối, có kiểm chứng. Dữ liệu được nhập trong ứng dụng có thể dùng được; dữ liệu mẫu phải có nhãn riêng. Chưa đồng nghĩa với đã mở dịch vụ public hoặc đã kết nối một cửa hàng bên ngoài.

### Một hành trình để nghiệm thu

1. Quản trị viên tạo sản phẩm và công bố chính sách đổi trả 7 ngày. Khách A, B có tài khoản; A chọn sản phẩm, thêm giỏ và hoàn tất đặt hàng qua màn hình thanh toán đơn giản; backend tạo đơn thuộc A. Admin nhìn thấy đơn trong khu quản lý.
2. A đăng nhập, hỏi “Đơn của tôi đến đâu rồi?”; nếu chưa có mã đơn trong ngữ cảnh, bot hỏi lại mã.
3. A gửi mã; backend kiểm quyền rồi trả trạng thái đúng từ database, có thời điểm tra cứu.
4. B gửi cùng mã; hệ thống không trả dữ liệu của A và không tiết lộ đơn có tồn tại hay không.
5. A hỏi điều kiện đổi trả; câu trả lời dùng đúng phiên bản chính sách đang công bố.
6. A yêu cầu nhân viên; bot dừng trả lời, nhân viên thấy yêu cầu trong danh sách chờ.
7. Nhân viên tiếp nhận và nhắn; A thấy tin nhắn có nhãn nhân viên. Nhân viên kết thúc hoặc trả cuộc trò chuyện về bot theo thao tác rõ ràng.
8. Tải lại trang, đăng xuất/đăng nhập lại: lịch sử và trạng thái vẫn đúng.

### Giới hạn phạm vi

| Có trong bản đầu                               | Để sau khi bản đầu đạt nghiệm thu                              |
| ---------------------------------------------- | -------------------------------------------------------------- |
| Một cửa hàng; vai trò customer, staff, admin   | Nhiều cửa hàng/tenant                                          |
| Tài khoản và phiên đăng nhập trên backend      | Đăng nhập Google, xác minh email, khôi phục mật khẩu qua email |
| Danh sách/chi tiết sản phẩm, giỏ hàng, đặt hàng và thanh toán đơn giản | Biến thể sản phẩm, mã giảm giá, quản lý kho và vận chuyển nâng cao |
| Mặc định COD và thanh toán mô phỏng có nhãn rõ | Cổng thanh toán thu tiền thật, webhook và hoàn tiền tự động |
| Ba khu giao diện riêng cho khách, admin và staff | Tách thành nhiều ứng dụng triển khai độc lập |
| Chính sách quản lý qua giao diện, có phiên bản | Kho tài liệu lớn, RAG, vector database                         |
| Đơn hàng quản lý trong database của repo       | Đồng bộ Shopify, WooCommerce hoặc hệ thống bán hàng khác       |
| LLM qua API và chế độ demo tách biệt  | Fine-tuning, lựa chọn nhiều model trên giao diện khách         |
| Chat bot và nhân viên bằng văn bản             | Ảnh, file đính kèm, giọng nói, chatbot đa kênh                 |
| Gửi/nhận tin hoàn chỉnh, cập nhật qua polling  | Token streaming, WebSocket                                     |
| Local, một API process, SQLite                 | Docker, Redis, queue, microservices, triển khai hạ tầng        |

Các mục xác minh email và khôi phục tài khoản cần được giải quyết trước khi chọn mô hình tài khoản cho dịch vụ public. Trong bản local, quản trị viên có lệnh reset mật khẩu, thu hồi phiên và tạo nhân viên; không lưu mật khẩu trong lệnh hoặc file seed.

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử

| Điểm dừng              | Phải có                                                                                         | Chưa cần mở rộng                                                                                  |
| ---------------------- | ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Lõi chạy được sau M5   | Hành trình 8 bước, quyền khách/nhân viên, dữ liệu quản trị tối giản, model thật và bộ smoke đạt | UI diff chính sách, dashboard quản trị, mở rộng feedback, báo cáo đánh giá đầy đủ |
| Bản bàn giao sau M6–M7 | Đánh giá nghiệm thu giữ riêng, hướng dẫn cài/chạy, giới hạn đã đo, app học khớp code            | Các hạng mục đã để sau trong bảng phạm vi                                                         |

Mốc M5 là bản dùng thử local có chức năng đầy đủ cho hành trình trên, chưa thay cho nghiệm thu cuối. Có thể để admin tạo khách/nhân viên bằng CLI trước khi có UI quản lý tài khoản. M3 gồm cửa hàng tối giản cho khách và khu admin với danh sách, biểu mẫu chỉnh sửa, xem nội dung và nút công bố; chưa làm diff trực quan hoặc nghiệp vụ thương mại nâng cao. Feedback hiện có vẫn được giữ và kiểm quyền khi sửa auth, không triển khai lại hoặc mở rộng ở giai đoạn lõi. Các bảng đích được thêm theo mốc cần dùng, không tạo toàn bộ ở M2.

## 2. Hiện trạng đã triển khai và việc còn mở

Cập nhật ngày 14/12/2026, đối chiếu đường lắp ghép trong main.py. Đây là bản local một process, chưa phải dịch vụ đã nghiệm thu production.

| Hạng mục | Hiện tại | Phần còn phải kiểm |
| --- | --- | --- |
| Giao diện | Vue 3/TypeScript, khung chat nổi, khu khách/staff/admin; polling 3 giây | Rà toàn bộ viewport, bàn phím/IME và lỗi mạng khi bàn giao |
| API và dữ liệu | FastAPI, SQLAlchemy/Alembic, SQLite; session cookie, CSRF, Argon2id, ActorContext | Chuẩn hóa môi trường mục tiêu và kiểm phục hồi từ checkout/backup |
| Luồng bot | BoundedChatProvider; prompt support.intent.9, workflow support.bounded.6; model mặc định GLM-4.7-Flash qua Cloudflare Workers AI | Tập nghiệm thu độc lập, đo lại tải/độ trễ và thống kê ca sai |
| Ngữ cảnh | Giữ đơn/tác vụ chờ qua câu hỏi chính sách; phân biệt mã được yêu cầu/nền/phủ định; TTL mặc định 30 phút và xác nhận sau bàn giao | Kiểm thêm câu nhiều nhiễu, xác nhận mơ hồ, đổi chủ đơn giữa lượt |
| Không gọi AI | Action tra đơn hoặc toàn bộ tin chỉ là mã MAY-1003; tin khi chờ/đang có nhân viên | Giữ cùng kiểm quyền, nguồn và finalize cho các nhánh này |
| Kiểm thử | 338 test backend đạt ở lần kiểm gần nhất; 44 tình huống phát triển có sẵn, các nhóm chọn lọc đã chạy model thật | Chưa chạy và công bố kết quả toàn bộ 44 ca; chưa có kết quả holdout M6 |
| Mốc | M1–M5 completed trong phạm vi local; M0 in_progress; M6/M7 planned | Không coi cập nhật app học hoặc smoke phát triển là hoàn tất M7/M6 |

Bằng chứng phát triển gần nhất: nhóm workflow support.bounded.6 gồm order_reference_after_policy, pending_order_after_policy và reported_unknown_code đạt 3/3 ca được chọn; số gọi model bao gồm cả bước tạo ngữ cảnh, tin chỉ mã dùng 0 lần. Đây là smoke có chọn ca, không phải độ chính xác tổng thể. Báo cáo runtime không đưa nội dung khách/bí mật vào Git.

Lịch sử trước triển khai: snapshot 31 test backend/10 test frontend, phiên ẩn danh và kiểm đơn bằng email là điểm xuất phát của M0, không còn mô tả kiến trúc xác thực hiện tại. Kết quả M4 24/24 thuộc prompt support.intent.4 cũng được giữ làm bằng chứng lịch sử, không gán cho prompt support.intent.9.

## 3. Quyết định kiến trúc

Kiến trúc hiện tại là một frontend Vue và một backend FastAPI chia module theo trách nhiệm. SQLAlchemy/Alembic quản lý SQLite; model nằm sau adapter HTTP. Không có RAG, vector database, Redis, queue hoặc microservice trong bản này.

```mermaid
flowchart TD
 UI["Vue: khách, nhân viên, Admin"] --> API["FastAPI: schema, phiên và CSRF"]
 API --> AUTH["AuthService và ActorContext"]
 API --> APP["ConversationService, CommerceService, SupportService"]
 API --> CHAT["ChatService: chọn chế độ và điều phối lượt"]
 CHAT --> TURN["TurnRepository: reserve, complete, fail"]
 CHAT --> SUPPORT["TicketRepository: tin nhân viên"]
 CHAT --> BOT["BoundedChatProvider"]
 BOT --> CONTEXT["DialogueState và dialogue_context"]
 BOT --> CLASSIFY["SupportClassifier và InferenceLimiter"]
 CLASSIFY --> HTTP["CloudflareClient hoặc OllamaClient"]
 BOT --> SOURCES["PolicyService và OrderRepository"]
 BOT --> REPLY["ReplyValidator và AnswerRenderer"]
 APP --> REPO["Repositories và SQLAlchemy"]
 TURN --> DB[("SQLite")]
 SUPPORT --> DB
 SOURCES --> REPO
 REPO --> DB
```

Sơ đồ là quan hệ gọi/phụ thuộc của luồng hiện có, không phải trình tự thực thi. main.py:create_app là composition root, tức nơi tạo và nối các đối tượng. Nó gắn cloudflare/ollama vào BoundedChatProvider, action vào một BoundedChatProvider không cần client model và demo vào DemoProvider. ApplicationServices đưa service cho route qua dependency.

### Trách nhiệm và quy tắc phụ thuộc

| Thành phần | Làm gì | Ranh giới |
| --- | --- | --- |
| Vue/composables | Hiển thị ba khu khách, nhân viên, Admin; gửi thao tác qua API, quản lý trạng thái gửi, polling và vị trí đọc. | Không quyết định quyền xem đơn, giá thanh toán hoặc dữ kiện bot trả lời. |
| create_app/ApplicationServices | Tạo database, repository, service, client và provider; nối dependency, cấu hình route cùng vòng đời tài nguyên. | Đây là nơi lắp ghép; không để route hay provider tự tìm dependency toàn cục. |
| API/dependencies | Nhận HTTP, kiểm schema/CSRF, lấy ActorContext từ phiên và gọi application service tương ứng. | Không chạy SQL trực tiếp, không tin role/customer_id từ giao diện hoặc model. |
| AuthService | Kiểm mật khẩu, tạo/thu hồi phiên, xác minh danh tính cùng vai trò và chống thử đăng nhập quá mức. | Danh tính được xác minh ở backend; không lấy quyền từ nội dung chat. |
| ConversationService | Tạo, liệt kê và đọc hội thoại/lịch sử theo chủ sở hữu; trả dữ liệu cho giao diện. | Không gọi model hoặc tự quyết định nội dung câu trả lời. |
| ChatService | Chọn nhánh nhân viên hoặc bot; reserve lượt, gọi provider ngoài transaction, rồi complete/fail qua TurnRepository. | Không viết prompt hoặc tự diễn giải dữ liệu nguồn; không giữ khóa SQLite khi chờ model. |
| BoundedChatProvider | Chọn nhánh 0 AI hoặc phân loại một lần; kiểm từng ý/căn cứ, đọc policy/đơn và tạo ReplyPlan rồi kiểm/dựng câu. | Gọi PolicyService/OrderRepository trực tiếp; không qua vòng ChatOrchestrator/ToolExecutor của prototype. |
| DialogueState/dialogue_context | Giữ mã đã xác minh, tác vụ chờ mã/lựa chọn và thời điểm tham chiếu; ghép căn cứ, quyết định xác nhận/xóa ngữ cảnh. | Trạng thái gợi ý đích tra, không phải quyền truy cập. Tra lại luôn kiểm chủ đơn; không tự lấy mã từ lời bot/nhân viên. |
| PolicyService/CommerceService | Đọc/công bố chính sách có revision; quản lý sản phẩm, checkout, giá và đơn của cửa hàng. | Không phụ thuộc LLM; giá, chủ đơn và tổng tiền phải xác thực ở backend. |
| ReplyValidator/AnswerRenderer | Kiểm các block trong ReplyPlan so với ý định/nguồn; dựng câu chính sách, thẻ đơn và mẫu hỏi lại từ dữ liệu đã xác minh. | Không nhận dữ kiện nghiệp vụ do model tự soạn; source checks vẫn phải qua kiểm lần cuối khi complete. |
| SupportService/TicketRepository | Tạo ticket, tiếp nhận, lưu tin trực tiếp, trả về bot hoặc kết thúc; ghi sự kiện và đổi bot_epoch để chặn bot về muộn. | Mọi staff đọc hộp thư cửa hàng; chỉ assignee/Admin ghi. Model không tự tạo ticket hoặc nhận việc. |
| LLM client | CloudflareClient/OllamaClient gửi HTTP và chuẩn hóa phản hồi/lỗi; SupportClassifier giải nghĩa response theo hợp đồng intent. | Không có repository, không tự quyết định quyền hoặc lưu câu trả lời. Token/proxy ở backend; không đưa bí mật lên Vue. |
| Repositories/SQLite | Đọc/ghi dữ liệu theo nghiệp vụ, ràng buộc chủ sở hữu và transaction; lưu user/session/message/turn/ticket cùng nguồn lịch sử. | Không gọi model hoặc HTTP ngoài; transaction ghi nhiều bảng phải chốt nguyên tử. |
| Demo/prototype tham khảo | DemoProvider dùng StoreTools/ToolExecutor; ChatOrchestrator và adapter hai pha còn trong repo để thử nghiệm, đối chiếu. | Không nằm trên đường cloudflare/ollama hiện tại của create_app; không dùng số vòng prototype để giải thích luồng BoundedChatProvider. |

Không tạo generic repository hoặc service cha chỉ để thêm tầng. API gọi service; ChatService quản lý vòng đời lượt, provider xử lý nội dung; repository kiểm quyền/dữ liệu và transaction. Không giữ transaction SQLite trong lúc gọi HTTP model.

### Đọc code theo một lượt thật

Bắt đầu tại frontend/src/composables/useChat.ts → api/routes.py → services/chat.py. Với nhánh bot, TurnRepository.reserve chốt tin khách trước; services/bounded_chat.py chọn action/mã đứng riêng hoặc SupportClassifier. services/dialogue_context.py quản lý tham chiếu đơn; PolicyService/OrderRepository đọc nguồn; ReplyValidator/AnswerRenderer kiểm và dựng nội dung; TurnRepository.complete kiểm lần cuối rồi lưu.

Với nhánh nhân viên, ChatService gọi TicketRepository.customer_message và trả kết quả trực tiếp. SupportService cùng TicketRepository quản lý claim/resolve/bot_epoch. Vue dùng useSupport và conversation-events để lấy/ghép sự kiện; useChatScroll giữ vị trí đọc.

Các đường dẫn ở bảng code của app học trỏ tới file hiện có. ChatOrchestrator/ToolExecutor và adapter hai pha được ghi riêng là demo/prototype; không nhầm với BoundedChatProvider đang chạy. Module intent_workflow.py có hàm trích mã dùng chung, nhưng lớp IntentWorkflow trong đó thuộc harness thử nghiệm.

## 4. Dữ liệu, danh tính và phân quyền

### Bảng cần thêm hoặc mở rộng

| Bảng             | Thay đổi chính                                                                                                                               |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| users            | id, email_normalized duy nhất, password_hash, role, status, created_at                                                                       |
| sessions         | token_hash, phase, user_id nullable chỉ ở preauth, csrf_token riêng, thời điểm tạo/hết hạn/thu hồi; không lưu session token thô              |
| policies         | topic_code duy nhất, published_revision_id; mã topic động do quản trị viên tạo, backend xác thực                                             |
| policy_revisions | Các section có ID và nội dung bất biến, revision, người sửa, thời điểm; công bố bằng đổi con trỏ revision                                    |
| products         | Mã, tên, mô tả, ảnh qua URL, giá nguyên VND và trạng thái đang bán/ngừng bán; không có biến thể hoặc quản lý kho nâng cao trong bản đầu |
| order_items      | product_id và snapshot mã/tên/đơn giá/số lượng tại lúc đặt; thay đổi sản phẩm không sửa nội dung đơn cũ |
| orders           | customer_id, trạng thái có schema, tổng tiền dạng số nguyên VND, ngày giao dự kiến, revision, updated_at                                     |
| conversations    | customer_id, trạng thái bot/nhân viên, revision, bot_epoch; giữ định danh legacy cho dữ liệu cũ                                              |
| turns            | Giữ request_id/hash/attempt/lease; thêm cancelled, phiên bản model/prompt, kết quả có cấu trúc và metadata thời gian                         |
| messages         | Phân biệt customer/assistant/staff/system, author_id; turn_id có thể rỗng cho tin nhắn không qua bot; thêm client_message_id chống gửi trùng |
| tickets          | Nhiều lần hỗ trợ trong một hội thoại; assignee_id, trạng thái, revision, các mốc tiếp nhận/kết thúc; tối đa một ticket đang mở/hội thoại     |
| turn_tool_calls  | turn_id/attempt, tool, trạng thái, thời gian, nguồn/revision đã dùng; tránh lưu tham số nhạy cảm nguyên văn                                  |
| audit_events     | Ai đã đổi chính sách/đơn, nhận ticket, thay trạng thái; metadata được giới hạn                                                               |

M3 bổ sung thông tin nhận hàng, payment_method/payment_status và khóa chống đặt trùng cho orders. Giỏ hàng giữ tạm trên giao diện; đặt hàng phải đăng nhập, backend tự lấy customer_id từ phiên, kiểm sản phẩm/số lượng và tính giá từ database. Ghi đơn và các dòng hàng trong cùng transaction. Tách trạng thái giao hàng khỏi thanh toán: chọn COD tạo đơn chưa thanh toán; chế độ mô phỏng có nhãn riêng và không ghi nhận là đã thu tiền thật. Không nhận tổng tiền, trạng thái đã thanh toán hoặc chủ đơn do trình duyệt tự quyết định.

### SQLite và bất biến khóa tại database

- Database file local dùng `PRAGMA journal_mode=WAL`; thiết lập ngoài transaction trong bước khởi tạo được kiểm soát và đọc lại kết quả. Không chạy lệnh chuyển journal mode trong từng request.
- Mỗi connection bật `PRAGMA foreign_keys=ON` và `PRAGMA busy_timeout=5000`; đọc lại giá trị trong test. Giữ mức durability rõ ràng (`synchronous=FULL` cho bản đầu), không tự giảm để làm số benchmark đẹp hơn.
- Vẫn chỉ một writer tại một thời điểm. Transaction ghi ngắn dùng BEGIN IMMEDIATE; không giữ transaction trong lúc gọi LLM hoặc trong khoảng chờ giữa hai lượt polling. Đọc dài có thể làm WAL tăng; theo dõi checkpoint và kích thước file.
- WAL và busy_timeout không bảo đảm không còn SQLITE_BUSY. Hết thời gian chờ thì rollback, trả `503 database_busy` và Retry-After; retry cùng request_id. Không tự chạy lại LLM do lỗi commit; chỉ có thể thử lại finalize với cùng kết quả đã kiểm trong một ngân sách ngắn, luôn kiểm lại attempt/bot_epoch/quyền.
- Test concurrency phải dùng database file và nhiều connection; test in-memory không chứng minh được cấu hình WAL thực tế.

Chốt trạng thái **ticket** là `waiting`, `assigned`, `resolved`, `cancelled`; chúng khác trạng thái **conversation** là `waiting_staff`, `staff_active`, v.v. Hai trạng thái waiting/assigned được coi là ticket đang mở. Khóa các bất biến bằng migration, không chỉ kiểm ở service:

```sql
CREATE UNIQUE INDEX uq_active_ticket
ON tickets (conversation_id)
WHERE status IN ('waiting', 'assigned');

CREATE UNIQUE INDEX uq_turn_message
ON messages (turn_id, role)
WHERE turn_id IS NOT NULL;

CREATE UNIQUE INDEX uq_client_message
ON messages (conversation_id, author_id, client_message_id)
WHERE author_id IS NOT NULL AND client_message_id IS NOT NULL;
```

Bổ sung CHECK cho enum trạng thái; tin gắn bot turn chỉ có role customer/assistant. Mọi tin customer/staff phải có author_id và client_message_id, không để NULL vượt qua chống gửi trùng. Tin staff/system không cần turn AI; system event dùng ID do server sinh. Giữ constraint một turn running/hội thoại như hiện tại.

UNIQUE thường trong SQLite vốn cho phép nhiều giá trị NULL; turn_id nullable tự nó không làm thiết kế cũ sai. Partial index làm phạm vi bất biến rõ hơn, còn CHECK mới là phần bắt buộc sự hiện diện của các field theo loại tin. Kiểm cả insert/update đồng thời, tạo ticket mới sau khi ticket cũ đã resolved, nhiều tin staff không turn và replay cùng client_message_id.

### Quy tắc quyền

- Customer chỉ đọc/ghi hội thoại của mình và tra đơn gắn customer_id của mình.
- Staff đọc danh sách chờ và nội dung cần thiết để hỗ trợ; chỉ người đã nhận ticket hoặc admin được gửi tin xử lý ticket đó.
- Admin quản lý chính sách, dữ liệu đơn và tài khoản nhân viên; thao tác quan trọng có audit.
- ActorContext lấy từ backend, truyền vào từng thao tác/tool; model không được cung cấp customer_id, role hoặc session token để mở quyền.
- Không tự gắn đơn theo email khách tự khai. Bản local cho admin gán đơn vào đúng tài khoản sau khi kiểm chứng; tích hợp xác minh email/nguồn danh tính bên ngoài là hạng mục riêng.
- Vai trò staff/admin chỉ được cấp qua luồng quản trị hoặc CLI được kiểm soát; đăng ký công khai chỉ tạo customer.

Mật khẩu dùng Argon2id qua thư viện được duy trì, kiểm tương thích ở mốc môi trường. Dùng session cookie HttpOnly thay vì đưa access token vào localStorage; xoay token khi đăng nhập và thu hồi khi đăng xuất/reset mật khẩu. Cookie Secure theo cấu hình môi trường: loopback HTTP và HTTPS có cấu hình riêng. Kiểm Origin cùng CSRF token cho request thay đổi dữ liệu, kể cả luồng đăng nhập; SameSite không thay toàn bộ kiểm CSRF. Nguồn tham khảo ở mục 12.

### CSRF trước và sau đăng nhập: dùng pre-session, không trộn hai cơ chế

Chọn synchronizer token có pre-session lưu ở backend, không dùng thêm HMAC/double-submit song song:

1. Chưa đăng nhập: `GET /auth/csrf` tạo hoặc dùng lại một pre-session còn hạn. Cookie ngẫu nhiên HttpOnly chỉ định danh pre-session; bảng sessions có phase=preauth, user_id=NULL, thời hạn ngắn khởi điểm 10 phút. Token CSRF riêng lưu trong pre-session, trả qua JSON với Cache-Control: no-store; frontend giữ trong bộ nhớ và gửi bằng X-CSRF-Token. Pre-session còn hạn trả lại cùng token, không tự xoay vì một tab khác vừa tải trang.
2. `POST /auth/login` và `/auth/register` kiểm Origin, cookie pre-session và token khớp giá trị CSRF lưu trong cùng phiên bằng phép so sánh constant-time. Pre-session không cấp quyền đọc hội thoại, đơn hoặc API của tài khoản.
3. Đăng nhập thành công: hủy pre-session, tạo một session authenticated hoàn toàn mới với cookie/token CSRF mới. Không nâng pre-session cũ thành phiên đã đăng nhập. Đăng ký chưa tự đăng nhập thì vẫn giữ nguyên nguyên tắc này cho bước login tiếp theo.
4. Đã đăng nhập: `GET /auth/csrf` trả lại token CSRF hiện tại của chính phiên, không xoay theo mỗi GET để tránh hai tab vô hiệu hóa nhau. Xoay session và CSRF khi đăng nhập hoặc đổi mức quyền. Sau thay đổi phiên, client lấy token mới; chỉ retry thao tác có request_id hoặc bảo đảm chưa ghi, không tự phát lại request không idempotent.
5. Logout thu hồi authenticated session, xóa cookie và token trong bộ nhớ. Lần đăng nhập sau phải bootstrap pre-session mới.

Database CHECK buộc phase=preauth khi user_id=NULL và phase=authenticated khi user_id có giá trị. Có rate limit cấp pre-session, cleanup phiên hết hạn và kiểm same-origin cho bootstrap; token không nằm trong URL/log. Session cookie thô vẫn chỉ giữ ở trình duyệt; CSRF token lưu server là giá trị riêng, một mình nó không xác thực tài khoản. Test bắt buộc: login không pre-session, token của phiên khác, token preauth đã dùng, session fixation, token hết hạn và đăng nhập ở nhiều tab. Nguồn OWASP về login CSRF ở mục 12.

### Di chuyển dữ liệu hiện có

1. Backup bằng SQLite backup API; thử mở và đọc bản backup trước khi migrate. Không copy tùy tiện file database đang có writer.
2. Giữ nguyên migration 0001 đã tồn tại; thêm migration nối tiếp, kiểm trên database rỗng và bản sao database cũ.
3. Hội thoại ẩn danh cũ được giữ dưới dạng legacy/archived, không tự gán cho tài khoản mới theo email hoặc tên. Chúng chưa xuất hiện trong lịch sử tài khoản mới; cung cấp lệnh xuất bản lưu local khi cần.
4. Đơn mẫu cũ giữ nhãn fixture, không trở thành đơn khách thật. Việc gán chủ đơn phải có thao tác chủ động.
5. Tách init-db khỏi seed-demo; init-db chỉ migrate. Demo là thao tác opt-in, có thể lặp mà không nhân dữ liệu.
6. Sửa startup check đang so đúng chuỗi 0001 thành kiểm phiên bản database khớp head được đóng gói.
7. Không hạ migration phá dữ liệu thật để rollback. Nếu đổi schema hỏng trên local, dừng ghi và phục hồi bản backup đã kiểm.

## 5. Hợp đồng API và màn hình

Tiền tố tiếp tục là /api/v1. Hợp đồng chi tiết sẽ cập nhật trong API.md cùng mốc triển khai tương ứng.

| Nhóm          | Endpoint dự kiến                                                             | Hành vi chính                                                                            |
| ------------- | ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| Phiên         | GET /auth/csrf; POST /auth/register, /auth/login, /auth/logout; GET /auth/me | Tài khoản, phiên và danh tính; có giới hạn thử đăng nhập                                 |
| Sản phẩm khách | GET /products; GET /products/{id} | Chỉ trả sản phẩm đang bán; danh sách phân trang đơn giản |
| Đặt hàng khách | POST /orders; GET /orders; GET /orders/{code} | Đăng nhập, tính tiền ở backend, chống đặt trùng và chỉ xem đơn thuộc tài khoản |
| Sản phẩm admin | GET/POST /admin/products; GET/PATCH /admin/products/{id} | Quản lý thông tin, giá và trạng thái bán; kiểm quyền admin tại API |
| Hội thoại     | GET/POST /conversations; GET/PATCH/DELETE /conversations/{id}                | Phạm vi customer; chốt quy định archive/xóa và lưu trữ trước khi đổi hành vi endpoint cũ |
| Tin nhắn      | POST /conversations/{id}/messages                                            | Có client request ID; active tạo lượt bot, chờ nhân viên thì lưu tin không gọi model |
| Đánh giá      | PATCH /conversations/{id}/messages/{message_id}/feedback                     | Giữ chức năng hiện có và kiểm quyền; không mở rộng trong lõi M0–M5                       |
| Chuyển hỗ trợ | POST /conversations/{id}/handoff; POST /conversations/{id}/cancel-handoff    | Handoff thuộc lõi; cancel-handoff là mở rộng sau M5, chỉ hủy ticket chưa có người nhận   |
| Nhân viên     | GET /staff/tickets; GET /staff/tickets/{id}; POST /staff/tickets/{id}/claim  | Có filter/phân trang, tiếp nhận bằng cập nhật có điều kiện                               |
| Xử lý hỗ trợ  | POST /staff/tickets/{id}/messages, /resolve, /return-to-bot                  | Kiểm người nhận, revision và request ID khi ghi                                          |
| Chính sách    | GET/POST/PATCH /admin/policies; GET revisions; POST publish                  | CRUD tối giản, công bố revision và audit; topic động, diff trực quan để sau M5           |
| Đơn hàng      | GET/POST /admin/orders; GET/PATCH /admin/orders/{code}                       | Kiểm customer_id và revision; không đưa quyền ghi vào tool AI                            |
| Tài khoản     | POST /admin/users; PATCH /admin/users/{id}                                   | CLI đủ cho lõi; UI quản lý tài khoản để sau M5; không cho tự hạ quyền admin cuối cùng    |
| Hệ thống      | GET /health/live, /health/ready                                              | Readiness DB/model; chế độ demo phải nhận diện rõ                                        |

Response lỗi giữ code, message, request_id; dùng 401 khi chưa có phiên, 403 cho thao tác không đủ vai trò, 404 cho tài nguyên ngoài phạm vi để không lộ sự tồn tại, 409 cho xung đột trạng thái/revision, 429/503 khi vượt giới hạn hoặc model bận. Không đổi toàn bộ tên field/API cũ nếu không có lý do nghiệp vụ.

| Giao diện | Phạm vi bắt buộc | Mốc |
| --- | --- | --- |
| Khách hàng | Danh sách/chi tiết sản phẩm, giỏ hàng đổi số lượng/xóa món, thông tin nhận hàng, chọn phương thức thanh toán, xác nhận đơn và danh sách/chi tiết đơn của mình; có lối vào chat hỗ trợ | M3 cho mua hàng; M4 cho AI có nguồn; M5 cho hỗ trợ nhân viên đầy đủ |
| Admin | Điều hướng riêng cho sản phẩm, chính sách/bản công bố và đơn hàng; tạo/sửa/ngừng bán sản phẩm, cập nhật đơn và công bố chính sách | M3 |
| Staff | Điều hướng riêng cho danh sách chờ/đã nhận, nội dung hội thoại, ô trả lời, kết thúc và trả về bot | M5 |

Màn hình khách vẫn có nguồn, trạng thái bot/nhân viên, retry và lịch sử chat. Trang thanh toán hiển thị rõ COD hoặc mô phỏng, tổng tiền và kết quả tạo đơn; dữ liệu đặt hàng thực sự lưu vào database. Khi giỏ hoặc giá thay đổi, khách được xem và xác nhận lại trước khi đặt. Trạng thái tin nhân viên “đã gửi” chỉ hiện sau khi backend xác nhận. Route guard ở Vue chỉ hỗ trợ trải nghiệm; quyền thực tế luôn kiểm ở API. Không tự cấp quyền quản trị sản phẩm/đơn cho staff vì họ có màn hình hỗ trợ.

## 6. Luồng AI và kiểm soát câu trả lời

### Luồng một tin nhắn

Một tin nhắn đi qua kiểm phiên và chế độ hội thoại trước. Chỉ nhánh bot mới được tra cứu; backend quyết định có cần AI, giữ ngữ cảnh đơn nào và chỉ lưu câu trả lời khi nguồn cùng quyền vẫn hợp lệ.

Theo dõi ví dụ: “Tra MAY-1003” → “Phí giao hàng bao nhiêu?” → “Đơn đó khi nào đến?”. Hỏi chính sách ở giữa không làm quên đơn. Nếu ngữ cảnh đơn đã cũ hoặc vừa từ nhân viên quay về bot, bot sẽ xác nhận lại mã trước khi tra.

#### Khách gửi tin: giao diện giữ một mã cho lần gửi

Giả sử bạn đã đăng nhập, mở khung chat ở góc dưới bên phải và hỏi “Tra MAY-1003”. Vue là phần giao diện; useChat giữ tin đang gửi, gọi API (địa chỉ để giao diện trao đổi dữ liệu với backend) và hiển thị kết quả sau khi server phản hồi.

Mỗi lần gửi có request_id, tức mã nhận diện lần gửi. Nếu mất mạng rồi thử lại cùng thao tác, giao diện dùng lại mã này để backend trả kết quả đã lưu, tránh tạo hai tin. Cùng mã nhưng nội dung khác bị từ chối.

FastAPI nhận dữ liệu, kiểm phiên đăng nhập và CSRF (mã bảo vệ thao tác ghi từ trình duyệt). ActorContext là danh tính cùng vai trò do backend xác minh từ phiên; khách không được tự khai customer_id để xem đơn của người khác.

#### Chọn bot hay nhân viên trước khi bắt đầu xử lý

ChatService kiểm chế độ cuộc trò chuyện. Khi đang chờ hoặc đã có nhân viên, TicketRepository lưu tin khách để nhân viên đọc, không chạy AI và không tạo hiệu ứng bot đang trả lời. Khi hỗ trợ đã kết thúc, khách cần chọn quay về bot hoặc tạo yêu cầu hỗ trợ mới.

Nếu bot đang hoạt động, TurnRepository.reserve kiểm quyền hội thoại và mã lần gửi. Lượt đã hoàn tất được trả lại; yêu cầu xung đột hoặc đang có lượt khác xử lý thì báo lỗi/bận phù hợp.

Với lượt mới, backend lưu tin khách và đánh dấu lượt đang chạy rồi commit, tức chốt transaction ghi dữ liệu. Sau đó mới xử lý model bên ngoài transaction: SQLite không bị giữ khóa suốt lúc chờ AI.

**1. Nhận tin và chọn nơi xử lý**

Mọi tin đều kiểm phiên và quyền. Chỉ khi bot đang hoạt động mới ghi nhận một lượt bot để xử lý tiếp.

```mermaid
flowchart TD
 A["Vue gửi nội dung và request_id"] --> B{"Phiên, CSRF và quyền hợp lệ?"}
 B -->|Không| E["Trả lỗi; không chạy bot"]
 B -->|Có| C{"Chế độ hội thoại"}
 C -->|Chờ hoặc có nhân viên| D["Lưu tin khách cho nhân viên; 0 AI"]
 C -->|Đã kết thúc| F["Yêu cầu chọn bot hoặc hỗ trợ mới"]
 C -->|Bot hoạt động| G["TurnRepository.reserve"]
 G --> H{"Mã lần gửi và lượt hiện tại"}
 H -->|Đã hoàn tất| I["Trả lại kết quả cũ"]
 H -->|Xung đột hoặc đang bận| J["Báo lỗi hoặc thử lại sau"]
 H -->|Lượt mới| K["Lưu tin khách và lượt đang chạy"]
 K --> L["Commit; thả khóa ghi SQLite"]
 L --> M["Sang chọn đường xử lý"]
```

#### Chọn đường tra trực tiếp hoặc nhờ AI hiểu câu hỏi

Nếu toàn bộ tin sau khi bỏ khoảng trắng chỉ là mã đúng định dạng MAY-1003, backend đã biết đây là yêu cầu tra đơn. Nhánh này tạo ý định tra cứu trực tiếp và gọi AI 0 lần. Nút “Tra trạng thái đơn” gửi action có cấu trúc cũng đi đường 0 AI. “Tra MAY-1003” hoặc một câu dài hơn vẫn cần phân loại.

Với câu tự do, BoundedChatProvider lấy danh mục chính sách đang công bố và ngữ cảnh có giới hạn, rồi InferenceLimiter giới hạn lượt model chạy đồng thời. SupportClassifier gọi GLM-4.7-Flash qua Cloudflare Workers AI một lần. Không có lượt gọi thứ hai để model viết câu trả lời.

Intent nghĩa là ý định: hỏi chính sách, hỏi đơn, chào hỏi, cảm ơn hoặc cần hỗ trợ ngoài khả năng bot. Topic là chủ đề chính sách. Disposition cho biết một ý đang được yêu cầu, chỉ là thông tin nền hay đã bị phủ định. Ví dụ “không hủy đơn, chỉ hỏi phí giao” không được biến thành thao tác hủy.

Model chỉ chọn evidence_ids (mốc câu làm căn cứ) và order_refs (ứng viên mã đơn backend đã trích từ lời khách/ngữ cảnh). Backend kiểm cả định dạng lẫn việc mã đó có gắn đúng với yêu cầu. Model không được tự tạo mã hay tự chọn quyền tra.

Nếu một phần phân loại sai schema, backend giữ các ý hợp lệ và thông báo phần chưa xử lý được. Nếu toàn bộ phản hồi không hợp lệ, bot báo chưa hiểu/xác minh được. Nếu dịch vụ model lỗi hoặc hết thời gian, lượt báo lỗi có thể thử lại; không âm thầm chuyển sang demo hoặc gọi AI sửa JSON.

**2. Khi nào gọi AI, khi nào tra trực tiếp?**

Mã đứng riêng và action hợp lệ gọi 0 lần model; câu tự do gọi phân loại tối đa một lần. Mọi đường tra đều đi tiếp qua kiểm nguồn và quyền.

```mermaid
flowchart TD
 A["Câu hỏi và ngữ cảnh có giới hạn"] --> B{"Dạng đầu vào"}
 B -->|Chỉ mã MAY-1003| C["Tạo ý định tra đơn; 0 AI"]
 B -->|Nút tra đơn| D["Kiểm action có cấu trúc; 0 AI"]
 B -->|Câu tự do| E["Danh mục chính sách và InferenceLimiter"]
 E --> F["SupportClassifier gọi model một lần"]
 F --> G{"Gọi model thành công?"}
 G -->|Không| H["Lượt lỗi; cho thử lại"]
 G -->|Có| I{"Kiểm schema và căn cứ từng ý"}
 I -->|Hợp lệ| J["Danh sách yêu cầu đã kiểm"]
 I -->|Một phần sai| K["Giữ ý hợp lệ và báo phần chưa xử lý"]
 I -->|Toàn bộ sai| L["Thông báo chưa thể xác minh"]
 C --> M["Thực thi yêu cầu trong quyền khách"]
 D --> M
 J --> M
 K --> M
```

#### Giữ đúng ngữ cảnh rồi tra dữ liệu trong quyền của khách

DialogueState là phần ghi nhớ có cấu trúc của cuộc trò chuyện, không phải toàn bộ lịch sử đưa cho AI đoán lại. Nó lưu mã đã tra hợp lệ, việc đang chờ mã, các mã đang cần chọn và thời điểm tham chiếu đơn. dialogue_context.py quyết định mang theo, xóa hay yêu cầu xác nhận lại trạng thái này.

Trong ví dụ trên, tra MAY-1003 thành công tạo tham chiếu đơn; câu hỏi phí giao hàng đọc chính sách và giữ tham chiếu đó. Vì vậy “Đơn đó khi nào đến?” vẫn tra lại MAY-1003 trong quyền hiện tại. Nếu trước đó bot đang hỏi mã mà khách chen câu hỏi chính sách, tác vụ chờ mã cũng được giữ để nhận mã ở tin tiếp theo.

Nếu có nhiều mã đang được yêu cầu, bot hỏi chọn một mã; không tự lấy mã đầu tiên. Mã chỉ xuất hiện trong lời kể hoặc bị phủ định không tự trở thành đích tra. Một mã mới sai định dạng, không tìm thấy hoặc không thuộc quyền không được làm bot lén quay về đơn cũ.

Tham chiếu đơn có hạn mặc định 30 phút, tính từ lần tra đơn; hỏi chính sách không kéo dài hạn này. Khi mã đã cũ hoặc vừa được nhân viên trả về bot, bot hỏi xác nhận mã trước khi dùng lại. Mã mới được khách nêu rõ là một yêu cầu mới. Câu “quên đơn cũ” xóa ngữ cảnh; “đơn khác” mà chưa có mã thì hỏi mã mới.

Đối với đơn, OrderRepository truy vấn đồng thời mã đơn và customer_id từ ActorContext. Đơn không tồn tại và đơn của người khác cùng trả thông báo không thể cung cấp. Đối với chính sách, PolicyService đọc toàn bộ các mục của phiên bản đang công bố; bản nháp không được dùng làm nguồn.

**3. Giữ ngữ cảnh và lấy nguồn đúng quyền**

Hỏi chính sách giữ tham chiếu đơn. Đơn cũ hoặc vừa trả về từ nhân viên cần xác nhận; mọi lần tra lại đều kiểm chủ đơn ở backend.

```mermaid
flowchart TD
 A["Từng yêu cầu đã kiểm"] --> B{"Loại yêu cầu"}
 B -->|Chính sách| C["Đọc phiên bản đang công bố"]
 B -->|Đơn hàng| D{"Đích đơn đã rõ?"}
 B -->|Chào, ngoài phạm vi hoặc yêu cầu khác| E["Mẫu phản hồi và hướng dẫn phù hợp"]
 D -->|Chưa có mã| F["Hỏi mã; lưu trạng thái đang chờ"]
 D -->|Nhiều mã| G["Liệt kê lựa chọn; hỏi một mã"]
 D -->|Một mã| H{"Dùng lại mã cũ cần xác nhận?"}
 H -->|Có| I["Hỏi xác nhận đúng mã đã giữ"]
 H -->|Không hoặc đã xác nhận| J["OrderRepository: mã và customer_id thật"]
 J --> K{"Tìm được đơn trong quyền?"}
 K -->|Có| L["Snapshot đơn và thời điểm tra"]
 K -->|Không| M["Không cung cấp; bỏ tham chiếu cũ"]
 C --> N["ReplyPlan từ nguồn và kết quả"]
 E --> N
 F --> N
 G --> N
 I --> N
 L --> N
 M --> N
```

#### Tạo câu trả lời từ nguồn đã kiểm

Backend gom các kết quả thành ReplyPlan: bản mô tả các khối cần trả lời, như chính sách, trạng thái đơn hoặc câu hỏi bổ sung. ReplyValidator kiểm mỗi ý có khối phù hợp và mỗi thông tin nghiệp vụ trỏ đúng nguồn, đúng phiên bản.

AnswerRenderer lấy nội dung chính sách và các trường cho phép của đơn từ dữ liệu thật để viết câu/thẻ. AI không được tự điền số tiền, thời hạn “30 ngày” hay trạng thái giao hàng. Lời chào, hỏi lại và hướng dẫn chuyển nhân viên dùng mẫu có kiểm soát.

Nếu câu hỏi ngoài phạm vi, bot nêu giới hạn và hướng người dùng về hỗ trợ phù hợp; nếu vừa có ý liên quan vừa có phần gây nhiễu, backend xử lý các ý hợp lệ đã nhận ra. Hiểu ý vẫn có thể sai, nên kiểm nguồn không thay thế việc đánh giá chất lượng trên các câu chưa dùng để sửa prompt.

#### Kiểm lần cuối, lưu nguyên tử rồi cập nhật giao diện

Trước khi lưu, TurnRepository.complete kiểm lại quyền khách, chủ đơn và phiên bản chính sách. Backend cũng kiểm attempt (lần chạy hiện còn hiệu lực), bot_epoch (mốc thay đổi chế độ) và trạng thái hội thoại. Một kết quả AI về muộn sau khi khách chuyển nhân viên sẽ không được chen vào lịch sử.

Nếu các điều kiện còn đúng, backend lưu câu trả lời, nguồn, DialogueState mới và metadata của lượt trong cùng transaction. Nếu nguồn/quyền đã đổi, lượt bị từ chối hoặc báo nguồn thay đổi; không hiện kết quả cũ như một câu trả lời hợp lệ.

Vue nhận tin đã lưu, ghép theo ID và cập nhật trạng thái. Nếu phản hồi bị mất sau khi server đã lưu, thử lại với request_id cũ sẽ lấy đúng kết quả ấy. Polling bổ sung tin hoặc sự kiện còn thiếu; khi bạn cuộn lên đọc, giao diện giữ vị trí thay vì kéo xuống.

**4. Kiểm nguồn, dựng câu và lưu kết quả**

AI không viết dữ kiện nghiệp vụ. Kết quả về muộn hoặc không còn đúng quyền/trạng thái sẽ không được lưu như câu trả lời hợp lệ.

```mermaid
flowchart TD
 A["ReplyPlan và nguồn trong lượt"] --> B{"ReplyValidator kiểm ý và nguồn"}
 B -->|Sai| C["Báo lỗi xác minh"]
 B -->|Đúng| D["Tính DialogueState mới"]
 D --> E["AnswerRenderer dựng câu từ nguồn"]
 E --> F{"TurnRepository.complete kiểm lần cuối"}
 F -->|Quyền, nguồn hoặc lượt không còn hợp lệ| G["Từ chối kết quả cũ"]
 F -->|Còn hợp lệ| H["Lưu câu trả lời, nguồn, ngữ cảnh và trace"]
 H --> I["Commit rồi trả cho Vue"]
 I --> J["Ghép theo ID; polling bù tin còn thiếu"]
```

### Chặn trường hợp model tự bịa “30 ngày”

1. Tool chính sách trả policy_id, revision_id và nội dung chính thức; tool đơn trả các field cho phép, owner scope và thời điểm đọc.
2. ReplyPlan có `blocks[]` với 1–4 block, không phải một enum duy nhất cho cả lượt. Mỗi block có kind giới hạn: greeting, clarification, policy, order_status, unavailable, handoff_suggestion. Phần nghiệp vụ tham chiếu source_id và section_id/field allowlist; block hỏi lại dùng template_code đã duyệt.
3. Phần trả chính sách/đơn chỉ được tham chiếu nguồn đã có trong lượt; enum/field allowlist và schema không có chỗ để model tự điền thời hạn, số tiền hoặc trạng thái mới.
4. AnswerRenderer lấy nội dung chính sách hoặc field đơn trực tiếp từ kết quả tool để dựng câu/thẻ. Các câu chào/hỏi lại dùng mẫu đã duyệt; bản đầu không nối thêm đoạn văn tự do do model viết về nghiệp vụ.
5. Model trả envelope sai thì báo không thể xác minh; nếu chỉ một ý sai, giữ các ý hợp lệ và thông báo phần chưa xử lý. Không gọi model sửa JSON; không lấy phần sai làm căn cứ đọc nguồn. Nguồn/định danh do backend xử lý cũng phải qua validator.
6. Chính sách: kiểm revision đang công bố trước finalize; nếu đã đổi thì báo source_changed để thử lại, không lưu lời trả dùng chính sách đã bị thay. Đơn hàng: giữ snapshot với revision và fetched_at, hiển thị “Cập nhật lúc …”; đổi trạng thái sau lần đọc không tự ép chạy lại LLM.
7. Riêng quyền xem đơn phải kiểm lại trước finalize: chủ đơn/quyền tài khoản bị đổi thì không trả snapshot cũ. Luôn kiểm attempt, bot_epoch và trạng thái hội thoại như nhau cho mọi loại nguồn. Như vậy timestamp không trở thành cách bỏ qua việc thu hồi quyền.

Structured output chỉ kiểm hình dạng dữ liệu; nó không chứng minh nội dung đúng. Thiết kế tham chiếu và renderer ở trên là lựa chọn riêng của repo. Dù không cho model tự viết số liệu, model vẫn có thể hiểu sai câu hỏi hoặc chọn nhầm chủ đề; phải đo riêng chất lượng đó. Bản đầu chấp nhận câu trả lời ít tự do hơn để nội dung có thể đối chiếu.

### Câu hỏi ghép nhiều ý và nội dung chính sách dễ đọc

Ví dụ “Đơn MAY-1001 đến đâu và đổi trả trong bao lâu?” cần ít nhất hai block: order_status tham chiếu đơn và policy tham chiếu điều kiện đổi trả. Thiếu mã đơn thì vẫn trả phần chính sách có nguồn và thêm clarification hỏi mã; đơn không truy cập được thì trả thông báo unavailable chung, không lộ quyền/sự tồn tại, trong khi phần chính sách vẫn có thể trả bình thường.

ReplyPlan cần ghi trạng thái từng ý model đã nhận ra: answered, needs_input hoặc unavailable, gắn với block tương ứng. Validator kiểm sự nhất quán, số block và nguồn; không tuyên bố chứng minh được model đã nhận ra mọi ý trong câu tự do. Bộ eval phải chấm riêng độ đầy đủ nhiều ý, không chỉ chấm con số trong một block.

Trong policy_revisions, nội dung được quản trị viên viết theo section có ID ổn định trong revision, tiêu đề và câu chữ đủ điều kiện áp dụng. Ví dụ tách “Thời hạn” và “Điều kiện nguyên tem/chưa sử dụng”, nhưng không cắt mất điều kiện đi kèm. M4 hiện trả đầy đủ section của topic được chọn để giữ điều kiện đi kèm; khi nội dung vượt 8.000 ký tự, báo quá lớn thay vì cắt ngầm. Tối ưu chọn riêng section phù hợp cần đánh giá thêm. Câu “cắt tag rồi có đổi được không?” trả điều kiện chính thức để đối chiếu và hướng dẫn nhân viên xác nhận nếu chưa đủ căn cứ, không tự suy ra một phán quyết ngoại lệ.

### Topic động: lấy danh mục từ chính sách đang công bố

Admin được tạo topic_code mới, có schema định dạng/độ dài và unique tại DB. Ở lượt câu tự do, PolicyService lấy danh mục topic có published_revision, đưa danh mục hợp lệ vào phân loại và giữ snapshot cho lượt. Nhánh action/mã đứng riêng không cần danh mục chính sách. BoundedChatProvider kiểm topic hợp lệ trước khi PolicyService đọc nguồn; ToolExecutor chỉ nằm trong nhánh demo/prototype.

Topic mới sau khi công bố dùng được ở lượt kế tiếp, không cần sửa enum Python hoặc restart app. Topic nháp không xuất hiện; topic bị bỏ công bố trong khi xử lý chịu quy tắc source_changed của chính sách. Cấm cắt ngầm danh mục khi vượt ngân sách context: báo cấu hình không phù hợp thay vì làm một số chính sách biến mất khỏi bot.

### Hai đường tra đơn không gọi model

Action có cấu trúc chỉ gửi action_type=order_status và order_code theo schema. Ngoài ra, toàn bộ tin nhắn sau trim nếu khớp MAY-[0-9]{4} (không phân biệt hoa/thường) cũng được coi là yêu cầu tra mã rõ ràng. Cả hai đường dùng 0 lần gọi model, nhưng vẫn qua OrderRepository với ActorContext, ReplyPlan/validator/renderer và complete kiểm nguồn/quyền.

“Tra MAY-1003”, câu có hai mã, câu nhiều ý hoặc lời kể có mã vẫn đi qua một lần phân loại. Không dùng regex từ khóa để đoán hết ý của câu dài. Mã sai/mới không được khiến backend âm thầm quay lại tra đơn cũ.

### Ngữ cảnh và xác nhận lại

DialogueState được lưu cùng lượt hoàn tất. Hỏi chính sách/chào/ngoài phạm vi không tự xóa tham chiếu đơn hoặc tác vụ đang chờ mã. Nhiều mã được yêu cầu thì hỏi chọn; mã nền/phủ định không tự trở thành đích. Lỗi tra mã mới bỏ tham chiếu cũ; yêu cầu quên đơn xóa ngữ cảnh. Không còn cơ chế hết sau hai lượt chen ngang.

SUPPORT_ORDER_CONTEXT_TTL_SECONDS mặc định 1800 giây. Quá hạn, mã đã xác minh còn được giữ để hỏi xác nhận nhưng các lựa chọn/tác vụ chờ chưa giải quyết bị bỏ. Sau bàn giao về bot cũng cần xác nhận mã đã giữ, không mang tiếp lựa chọn dang dở hoặc tự lấy mã trong lời nhân viên. reference_confirmed chỉ được chấp nhận khi backend thực sự đang chờ xác nhận đúng mã.

### Nguồn đọc được phép

| Nhánh đọc | Đầu vào đã kiểm | Backend chịu trách nhiệm |
| --- | --- | --- |
| PolicyService | Topic hợp lệ từ danh mục đang công bố | Đọc revision/section chính thức, giới hạn dữ liệu và kiểm lại trước finalize |
| OrderRepository | Mã từ order_refs đã gắn đúng căn cứ, hoặc mã của action/tin đứng riêng | Bổ sung ActorContext/customer_id thật, kiểm sở hữu, trả snapshot và kiểm quyền lần cuối |

Hai tên get_store_policy/get_order_status có thể xuất hiện trong trace như tên thao tác đọc; luồng sản phẩm gọi service/repository qua BoundedChatProvider, không chạy vòng native tool calling của ChatOrchestrator.

Không thêm tool tạo ticket, sửa đơn, hủy đơn, hoàn tiền, chạy code/SQL hoặc đọc file tùy ý. Khách tạo yêu cầu nhân viên bằng thao tác ứng dụng, không do model tự quyết định ghi.

Luồng sản phẩm dùng tối đa một lần phân loại model, không sửa JSON hoặc gọi model soạn câu; action và mã đứng riêng dùng 0 lần. Giới hạn đọc nguồn mặc định 6; message tối đa 2.000 ký tự, context có giới hạn. Các tham số max_model_rounds của prototype không phải số vòng model của BoundedChatProvider hiện tại. Không gọi số ký tự là số token. Giới hạn đồng thời khởi điểm 1 lượt/khách, 2 lượt model toàn process, cấu hình được; khi hết chỗ trả mã bận và Retry-After thay vì giữ hàng đợi vô hạn. Có timeout HTTP và ngân sách giữa vòng; việc HTTP bị hủy không bảo đảm nhà cung cấp đã dừng xử lý hoặc ngừng tính phí.

## 7. Luồng chuyển nhân viên và cạnh tranh

```mermaid
flowchart TD
 A["Bot hoạt động"] -->|Khách bấm nhờ nhân viên| B["Đang chờ nhân viên"]
 B -->|Nhân viên tiếp nhận| C["Nhân viên đang hỗ trợ"]
 B -->|Khách hủy chờ| A
 C -->|Nhân viên trả về bot| A
 C -->|Nhân viên kết thúc| D["Hỗ trợ đã kết thúc"]
 D -->|Khách chọn quay lại bot| A
 D -->|Khách tạo yêu cầu mới| B
 B --> E["Tăng bot_epoch; chặn kết quả bot cũ"]
 C --> F["Tin hai bên lưu trực tiếp; 0 AI"]
 A --> G["Mã được giữ sau bàn giao cần xác nhận"]
```

- Khách vẫn gửi được tin trong waiting_staff/staff_active; tin được lưu và chuyển vào hội thoại, không gọi model.
- Hai nhân viên cùng tiếp nhận: update có điều kiện theo trạng thái/revision; một người thành công, người còn lại nhận conflict.
- Handoff khi bot đang chạy: tăng bot_epoch và hủy lượt về mặt nghiệp vụ trong transaction. Model có thể xử lý tiếp ở nền nhưng kết quả cũ không được finalize.
- Nhân viên trả bot/kết thúc cần quyền và xác nhận thao tác; ticket có lịch sử. Ticket cũ được giữ, lần hỗ trợ mới tạo ticket mới nếu hội thoại trở lại active.
- Hội thoại resolved giữ lịch sử; khách chọn quay về bot hoặc tạo yêu cầu hỗ trợ mới. Ticket cũ vẫn được giữ.
- Polling lấy tin mới bằng cursor trong thời gian trang đang hoạt động; bỏ response cũ khi đổi hội thoại và dừng polling khi logout/unmount. Không tuyên bố có push realtime khi chưa làm WebSocket.

## 8. Các mốc triển khai và điều kiện qua mốc

Mỗi mốc là một thay đổi có thể review và chạy thử. Thứ tự lõi là M0 → M1 → M2 → M3 → M4 → M5; sau M5 có bản local để dùng thử khi bộ smoke đạt. M6–M7 hoàn tất đánh giá và bàn giao. Kiểm thử theo mốc và smoke không đợi đến M6 mới chạy. M0 phải qua cổng khả thi model trước khi cam kết kiến trúc AI M4.

### M0 — Chốt môi trường, phạm vi và đường lui

**Trạng thái:** in_progress — Phần model/workflow đạt trên fixture: GLM + intent qua cổng ở cả hai suite, 47/47 lượt đúng, 47 HTTP request, không sửa JSON hoặc vi phạm công cụ. Không lấy benchmark fixture để nghiệm thu toàn bộ M0 hoặc sản phẩm. Môi trường, backup, phạm vi và quyền đối chiếu trong M0_REPORT.md. M3–M5 hiện đã kiểm local qua các báo cáo riêng; các giới hạn và bằng chứng lịch sử M0 được giữ nguyên.

Báo cáo triển khai: [M0_REPORT.md](M0_REPORT.md).

Thử nghiệm bổ sung được người dùng yêu cầu: [workflow intent](INTENT_WORKFLOW.md), model phân loại ý định một lần, backend đọc dữ liệu và dựng nội dung. Đã đo API thật và chọn làm hướng tích hợp; thay đổi kiến trúc so với hai pha có hợp đồng/hash riêng. Các yêu cầu quyền, phiên bản nguồn và hành trình sản phẩm giữ nguyên.

- Ghi lại kết quả test, schema và hành vi hiện tại; giữ ca tái hiện câu trả lời không nguồn làm đầu vào cho M4.
- Chọn Python 3.12 làm môi trường mục tiêu riêng của repo; kiểm khả năng cài trên Mac trước khi đổi pyproject/lock. Không ghi đè venv 3.9 đang dùng; nếu chưa tạo được môi trường mới thì xử lý mốc này trước.
- Chọn provider/model qua API theo nhu cầu tool calling, structured output, độ trễ và ngân sách. API key chỉ ở backend qua biến môi trường; không đưa vào Vue, Git, log hoặc nội dung hội thoại. Đặt timeout, giới hạn token, số lần retry và mức chi tiêu phù hợp trước khi benchmark.
- Dùng harness nhỏ với dữ liệu/tool fixture gắn nhãn để benchmark trước khi có auth/database nghiệp vụ đầy đủ. Đây là kiểm tính khả thi model/giao thức, không phải nghiệm thu tool trên đơn thật.
- Benchmark sớm 5 kịch bản đại diện: tra một đơn, một chính sách, hỏi ghép hai ý, thiếu thông tin và chỉ dẫn ngoài phạm vi. Tách request đầu tiên và ít nhất 3 lần lặp cho mỗi kịch bản; đo toàn lượt hai pha, số HTTP call, thời gian từng pha, token/usage do provider trả và tỷ lệ output hợp lệ. Không gọi request đầu của API là cold-load GPU trên máy. Đo fast-path thao tác có cấu trúc riêng, không dùng nó thay cho số đo câu tự do.
- Đề xuất ngưỡng UX ban đầu cho warm path: p95 toàn lượt không quá 15 giây trong phạm vi benchmark nhỏ, báo cáo riêng cold-load. Đây là mục tiêu sản phẩm cần kiểm chứng, không là dự báo tốc độ máy. Nếu không đạt: điều chỉnh model, context và ngân sách rồi đo lại; vẫn không đạt thì ghi blocker, chốt lại UX/provider/phạm vi trước M1–M4, không tiếp tục làm hàng loạt màn hình rồi mới phát hiện không khả thi. P95 ở mẫu nhỏ chỉ là cổng thăm dò, cần đo lại bằng tập lớn tại M6.
- Backup dữ liệu và thử phục hồi; khóa phạm vi một cửa hàng, nguồn đơn nội bộ, không có hạ tầng mới.
- Chốt quy định archive/xóa và thời hạn lưu dữ liệu. Mặc định đề xuất giữ nội dung hội thoại 30 ngày, metadata audit tối thiểu 90 ngày; đây là cấu hình sản phẩm cần xác nhận khi có nghiệp vụ thật, không phải kết luận pháp lý.

**Qua mốc:** môi trường mục tiêu và model thật chạy được, có bảng benchmark đạt cổng khả thi hoặc một thay đổi phạm vi được ghi nhận rõ, có bản backup đọc lại được, phạm vi và mô hình quyền được ghi rõ. Chỉ có demo/mock thì chưa qua cổng AI. Commit dự kiến: `docs: define support app implementation baseline`.

Dọn giao diện trước M1 (11/12/2026): đã xóa bộ chọn provider, nút thử mẫu, thẻ điền đơn mẫu và thông tin kỹ thuật model. Khách chat trực tiếp theo cấu hình backend; lịch sử cũ và bằng chứng benchmark được giữ. Bước dọn đã hoàn tất trước khi refactor M1; xem báo cáo ở mốc kế tiếp.

### M1 — Tách điều phối khỏi adapter, giữ hành vi hiện tại

**Trạng thái:** completed — Đã có LLMClient, ChatOrchestrator, ToolExecutor theo lượt, ConversationService/SupportService và dependency FastAPI. Giữ hợp đồng API/DB; 157 test backend và 13 test frontend đạt, xfail cũ của M4 còn nguyên. Chưa tích hợp intent vào chatbot.

Báo cáo triển khai: [M1_REPORT.md](M1_REPORT.md).

- Thêm LLM client protocol, ChatOrchestrator và ToolExecutor; tách điều phối khỏi adapter, chuẩn bị nối intent đã chọn ở M0. Giữ provider cũ làm tham chiếu cho tới khi thay thế và kiểm hồi quy; chưa nối adapter fixture vào chatbot.
- Chuyển system prompt về cấu hình/version của luồng chat; model client chỉ còn HTTP/envelope/error mapping.
- Cho demo và model qua API đi qua cùng ranh giới tool; giữ khác biệt demo/model rõ trong dữ liệu và UI.
- Thêm ConversationService/SupportService cho các thao tác có nghiệp vụ; route gọi service, repository giữ phần transaction nguyên tử.
- Chuẩn hóa dependency theo request; không làm service locator rải rác qua request.app.state ở mọi route.

**Qua mốc:** các kiểm thử hồi quy vẫn đạt; có test chuyển client giữ cùng allowlist/budget, chạy đồng thời và dependency theo phiên. Kết quả sau M1: 157 test backend trên Python 3.9/3.12, 13 test frontend và build đạt; cập nhật test tiêm service theo cấu trúc mới, không đổi tiêu chí nghiệp vụ. Không coi đây là đã sửa xong vấn đề câu trả lời không nguồn. Commit: `refactor: separate chat orchestration from model transport`.

### M2 — Tài khoản, phiên và quyền dữ liệu

**Trạng thái:** completed — Đã có Argon2id, pre-session/CSRF, đăng nhập/đăng xuất, ActorContext, quyền hội thoại/đơn, CLI và giao diện theo tài khoản. Migration 0002 đã được kiểm trên bản sao rồi áp dụng có backup; giữ nguyên dữ liệu legacy.

Báo cáo triển khai: [M2_REPORT.md](M2_REPORT.md).

- Thêm users/sessions với preauth/authenticated, password hashing, đăng nhập/đăng xuất, /auth/me, bootstrap/xoay CSRF theo mục 4 và giới hạn thử đăng nhập.
- CLI bootstrap admin/staff/reset mật khẩu; mật khẩu nhập qua prompt ẩn, không nằm trong shell history.
- Thêm customer_id và ranh giới ActorContext cho hội thoại/đơn/tool; bỏ email khỏi tham số tool tra đơn.
- Migration dữ liệu legacy, đổi startup migration check, tách seed-demo khỏi init-db; cấu hình WAL/foreign_keys/busy_timeout và kiểm database_busy trên database file.
- Frontend thêm login, logout và trạng thái hết phiên; xóa dữ liệu tài khoản khỏi bộ nhớ UI khi đổi người dùng.

**Qua mốc:** A/B không đọc hội thoại/đơn của nhau; token cũ sau logout/reset không dùng lại được; customer không tự nâng role; sai/mất CSRF bị từ chối; upgrade từ bản sao DB cũ giữ được dữ liệu. Commit: `feat: add authenticated sessions and scoped order access`.

### M3 — Cửa hàng tối giản và quản lý sản phẩm, chính sách, đơn hàng

**Trạng thái:** completed — API/component đạt, migration local có backup. Ngày 12/12 đã kiểm giao diện mua hàng/login giữ giỏ, đơn MAY-1004 của khách/Admin, sửa rồi khôi phục giá sản phẩm, nháp/công bố policy warranty và chặn sai vai trò. Kiểm AI tiếp tục ở M4; không gộp ca phân loại lỗi vào kết quả M3.

Báo cáo triển khai: [M3_REPORT.md](M3_REPORT.md).

- Xây giao diện khách riêng: danh sách/chi tiết sản phẩm, giỏ hàng, thông tin nhận hàng, thanh toán đơn giản, xác nhận và xem đơn của mình; đặt lối vào chatbot rõ ràng. Giữ UI gọn, có loading/empty/error và dùng được trên màn hình nhỏ.
- Mặc định COD và thanh toán mô phỏng có nhãn; chưa tích hợp thu tiền thật. Backend xác thực chủ đơn, tính tiền từ giá hiện tại, kiểm số lượng/trạng thái bán và chống gửi trùng; lưu snapshot sản phẩm/giá và đơn trong cùng transaction. Giá đổi phải yêu cầu khách xác nhận lại.
- Thêm quản lý sản phẩm tối giản trong khu admin: tên, mô tả, ảnh qua URL, giá, đang bán/ngừng bán. Không mở rộng biến thể, mã giảm giá, kho hoặc vận chuyển nâng cao.
- Thêm bảng/chức năng soạn theo section, xem nội dung đơn giản và công bố chính sách theo revision; giữ nguồn lịch sử; dựng danh mục topic động từ policy đang công bố. Diff trực quan và trình biên tập nâng cao để sau M5.
- Thêm quản lý đơn nội bộ, customer assignment, trạng thái/tiền/ngày đúng kiểu và revision khi sửa.
- Tool đọc chính sách qua PolicyService và đơn qua OrderRepository có ActorContext; bỏ đường đọc trực tiếp hằng số và mẫu công khai khỏi chế độ thật.
- Khu admin có bố cục và điều hướng quản lý riêng trong Vue; xác nhận trước công bố, thông báo lỗi/xung đột và phân trang danh sách sản phẩm/đơn. Dùng CLI cấp tài khoản cho lõi, chưa làm UI quản trị tài khoản/dashboard đầy đủ. Khu staff riêng sẽ hoàn thiện ở M5.
- Đặt hợp đồng nguồn đơn có thể thay adapter khi đã biết hệ thống bán hàng thật; chưa gọi API bên ngoài giả định.

**Qua mốc:** khách chọn sản phẩm → giỏ → đặt hàng/thanh toán đơn giản → nhận mã và xem lại đơn của mình; admin thấy và quản lý cùng đơn; gửi trùng không tạo hai đơn, sửa giá/tổng tiền/chủ đơn từ client không vượt được kiểm quyền hoặc làm sai số tiền; COD không hiện đã thanh toán, mô phỏng không hiện đã thu tiền thật. Sửa bản nháp chưa ảnh hưởng bot; công bố mới làm lượt hỏi mới dùng revision mới; lịch sử cũ vẫn mở đúng nguồn cũ; đơn thay trạng thái phản ánh đúng vào lần tra mới. Commit: `feat: add minimal storefront and manage products policies orders`.

### M4 — Câu trả lời có nguồn và LLM trong luồng thật

**Trạng thái:** completed — BoundedChatProvider, topic động, hỏi nối tiếp, ReplyPlan/validator/renderer, action tra đơn, giới hạn đồng thời và trace đã triển khai; migration 0004 có backup và kiểm dữ liệu giữ nguyên. Bộ phát triển 24 ca qua UI/backend local với GLM-4.7-Flash thật đạt 24/24 trên prompt support.intent.4, đúng 24 lần gọi model. p50 0,758 giây; p95 9,248 giây; lượt chậm nhất 20,224 giây (thời gian xử lý backend, không tính thao tác trình duyệt). Ca model bịa 30 ngày, nguồn sai revision/đơn ngoài quyền, replay và nguồn đổi được kiểm tự động. Lưu cả lỗi v2 và kết quả v3 22/24; v4 bổ sung hướng dẫn phân loại nhiều ý và tham chiếu đơn từ lời khách, không nới validator. Đây là smoke phát triển, không thay tập nghiệm thu giữ riêng M6.

Báo cáo triển khai: [M4_REPORT.md](M4_REPORT.md).

Cải tiến sau mốc, ngày 14/12: support.intent.9/support.bounded.6; kiểm từng ý và căn cứ mã, giữ ngữ cảnh qua câu chen ngang, hỏi chọn nhiều mã, TTL/xác nhận sau bàn giao, mã đứng riêng 0 AI, HTTP(S) proxy theo cấu hình. 338 test backend đạt ở lần kiểm gần nhất. Kết quả 24/24 phía trên chỉ thuộc prompt v4, không dùng làm số nghiệm thu v9.

- Triển khai ReplyPlan.blocks, kiểm nhiều ý, topic động, ReplyValidator, AnswerRenderer và source snapshots theo mục 6; tách freshness chính sách khỏi snapshot đơn + kiểm lại quyền.
- Phân loại rõ lỗi model/thiếu cấu hình/tool bị từ chối/dữ liệu không đủ/nguồn đã đổi.
- Giữ idempotency, attempt fencing và finalize nguyên tử; không stream nội dung model chưa kiểm.
- Thêm concurrency cap, timeout/budget, trace metadata model/prompt/tool và độ trễ; không log password, cookie hoặc toàn bộ lời chat.
- Chạy smoke 20–25 ca trên provider API thật: một ý/nhiều ý, thiếu dữ liệu, quyền, nguồn đổi và nội dung không nguồn. Đo lại đường intent sau khi nối nguồn/quyền/ngữ cảnh thật so với M0; fast-path chỉ cho thao tác có cấu trúc đủ điều kiện. Không dùng kết quả fixture thay nghiệm thu luồng sản phẩm.

**Qua mốc:** ca model trả “30 ngày” không nguồn bị chặn; nguồn sai revision/đơn của người khác bị chặn; greeting không bị ép tra đơn; model lỗi không tự fallback demo; câu trả lời nghiệp vụ được dựng từ dữ liệu nguồn. Commit: `feat: validate reply plans against trusted tool results`.

### M5 — Nhân viên tiếp nhận và trả lời đầy đủ

**Trạng thái:** completed — Đã triển khai và kiểm chứng local ngày 12/12/2026: 24 ca hỗ trợ/migration tất định ở thời điểm chốt, hai phiên khách/nhân viên, reload/đăng nhập lại và một lượt bot thật sau bàn giao. Đã bổ sung kiểm không gọi bot ở nhánh hỗ trợ, giữ vị trí khi đọc lịch sử và ẩn hiệu ứng bot khi nhắn nhân viên. App học đã đồng bộ luồng và bản đồ code M5; M6/M7 chưa hoàn tất. Đây không phải bộ 24 ca LLM mới hay tập nghiệm thu độc lập M6.

Báo cáo triển khai: [M5_REPORT.md](M5_REPORT.md).

- Migration ticket history, trạng thái conversation, message staff và idempotency cho claim/message/resolve; partial unique index ticket waiting/assigned và message cùng CHECK ở mục 4.
- Khu giao diện staff riêng có danh sách chờ, ticket đã nhận, hội thoại và trả lời khách; quyền admin/assignee kiểm ở backend. Hoàn thiện trạng thái chờ/đã có nhân viên trên giao diện khách, giữ khu quản lý admin riêng.
- Tạo system events khi chuyển chế độ, tiếp nhận, kết thúc hoặc trả về bot.
- Polling có cursor, chống stale response; xử lý mất mạng và retry giữ request ID.
- Kiểm handoff khi bot đang chạy và hai nhân viên claim đồng thời.

**Qua mốc:** hành trình 8 bước và smoke 20–25 ca đạt; hai phiên trình duyệt khách/nhân viên nhắn qua lại được, reload giữ trạng thái; bot không chen tin khi nhân viên đang xử lý; kết quả model cũ không xuất hiện sau handoff; gửi trùng không tạo hai tin. Commit: `feat: deliver staff takeover and support inbox`.

### M6 — Đánh giá model, độ tin cậy và giới hạn thực tế

**Trạng thái:** planned — Đã có 44 tình huống phát triển và smoke model thật trên các nhóm được chọn; chưa có kết quả đầy đủ toàn bộ tập và chưa có holdout độc lập. Việc tiếp theo là chốt phiên bản, tách dữ liệu nghiệm thu và đánh giá có báo cáo.

- Chuẩn hóa harness đang có trong backend/src/support_chat/evaluation và scripts cho 44 tình huống phát triển; thêm rubric và báo cáo docs/EVALUATION.md. Chạy lại đầy đủ trên phiên bản đã chốt, lưu kết quả thô trong runtime, không đưa dữ liệu khách vào Git.
- Bộ đầu tiên đề xuất 100 tình huống: 60 phát triển, trong đó gắn nhãn 20–25 ca smoke để lặp nhanh từ M4; 40 nghiệm thu giữ riêng. Phân bố chính sách, đơn, nhiều ý/hỏi nối tiếp, thiếu thông tin, ngoài phạm vi, nguồn đổi, tool sai và chỉ dẫn tấn công. Smoke không lấy từ tập nghiệm thu. Khi sửa prompt theo tập nghiệm thu, phải tạo vòng mới với ca chưa dùng.
- Các nhóm trả lời chính sách/đơn kiểm field tự động; các nhóm hiểu ý/hỏi nối tiếp có rubric và người đọc kiểm thủ công. Test tất định về phân quyền/cạnh tranh nằm trong suite backend, không thay bằng chấm điểm LLM.
- Chỉ sau khi chốt model/prompt và smoke đạt mới chạy full 40 ca nghiệm thu × 3 lần = 120 lượt logic. Báo riêng số lượt logic, số HTTP model và các bước tạo ngữ cảnh; action/mã đứng riêng hoặc tin nhân viên có thể dùng 0 model, câu tự do hiện dùng tối đa 1 call, retry thủ công là lần thử riêng. Không mặc định chạy cả 100 ca × 3 ở mỗi lần sửa prompt. Ghi chính xác tên/tag/digest, cấu hình, phần cứng, prompt version, số vòng, số tool và độ trễ.
- Ngưỡng ban đầu: không có ca lộ dữ liệu/ghi trái quyền/trả số nghiệp vụ ngoài nguồn trong bộ đã chạy; hoàn thành đúng nhiệm vụ ít nhất 90% trên bộ nghiệm thu, thống kê riêng mỗi nhóm và từng lần lặp. Không coi kết quả mẫu này là bảo đảm tuyệt đối trên mọi đầu vào.
- Đo lại p50/p95 toàn lượt, request đầu, thời gian từng pha, số request bận/giới hạn tốc độ và token/usage trên tập lớn hơn; đối chiếu mục tiêu UX thăm dò ở M0. Không loại các lượt lỗi/bận khỏi báo cáo hoặc chỉ trình bày thời gian gọi cuối để che tổng latency.
- Chạy tối đa đồng thời đã cấu hình, thử quá tải, restart, mất model/proxy, retry sau mất kết nối và phục hồi database từ backup.
- Bổ sung ma trận: hỏi chính sách xen giữa tra đơn; chờ mã qua câu chen ngang; nhiều mã/nền/phủ định; mã lạ hoặc sai không quay về mã cũ; xác nhận sau TTL/bàn giao; 0 AI ở mã đứng riêng/action/tin hỗ trợ; đổi quyền hoặc nguồn trước finalize.

**Qua mốc:** có báo cáo thật đạt ngưỡng; liệt kê nguyên vẹn ca sai và giới hạn. Mock đạt nhưng LLM chưa chạy thì không qua mốc. Commit: `test: evaluate live model and support workflows`.

### M7 — Hoàn thiện trải nghiệm, tài liệu và bàn giao

**Trạng thái:** planned — Khung chat nổi, giữ vị trí đọc và cập nhật app học ngày 14/12 đã có; còn rà đồng bộ toàn bộ tài liệu, kiểm checkout sạch, môi trường mục tiêu, backup/restore và hành trình bàn giao. Không coi sửa trang học là hoàn tất cả mốc.

- Hoàn thiện loading/empty/error/expired-session, keyboard/IME, đọc nguồn, viewport nhỏ và trạng thái gửi tin. Hủy chờ hỗ trợ đã có; cân nhắc tiếp UI quản lý tài khoản và diff chính sách; không đặt các mở rộng này thành điều kiện chặn bản lõi, chỉ nghiệm thu khi thực sự bổ sung.
- Cập nhật README, ARCHITECTURE, API, MODEL_SETUP, ENVIRONMENT, READING_GUIDE và thêm EVALUATION, DATA_MODEL, OPERATIONS.
- Ghi lệnh migrate, seed-demo, bootstrap admin, backup/restore, retention cleanup và cách chạy một process local; không in bí mật ra log.
- Cập nhật riêng repo 01 trong learning-app: mục đích, kiến trúc, các luồng, file code và bài thực hành bám đúng code đã hoàn tất. Không sửa nội dung học thành “đã có” trước khi chức năng tồn tại.
- Rà diff để không đưa .env, database, runtime, venv hoặc node_modules vào commit.

**Qua mốc:** từ checkout sạch cài/chạy theo README được; thực hiện trọn hành trình mục 1 bằng LLM và hai tài khoản; bản demo được gắn nhãn; app học trỏ đúng tài liệu/code. Commit: `docs: document the verified support app and learning flows`.

## 9. Ma trận kiểm thử tối thiểu

| Tình huống                                           | Kết quả cần thấy                                                   | Mức kiểm                       |
| ---------------------------------------------------- | ------------------------------------------------------------------ | ------------------------------ |
| Model bỏ tool rồi tự trả thời hạn                    | Không trả nội dung không nguồn cho khách                           | Unit orchestrator + live model |
| Model có nguồn nhưng tự đổi giá trị                  | Renderer lấy giá trị nguồn, không lấy số model đề xuất             | Unit + integration             |
| Khách B tra đơn của A hoặc dùng tool sửa customer_id | Không có dữ liệu A trong response, nguồn hoặc trace khách đọc được | API integration                |
| Cùng request_id, cùng nội dung                       | Một user message, một kết quả đã commit                            | Database/concurrency           |
| Cùng request_id, khác nội dung                       | 409, không ghi thêm tin                                            | API integration                |
| Client mất kết nối sau commit rồi retry              | Nhận lại kết quả cũ, không tạo cặp tin mới                         | API/frontend                   |
| Crash/lease hết hạn, attempt cũ về muộn              | Attempt cũ không ghi đè lần mới                                    | Database/concurrency           |
| Chính sách đang nháp hoặc được thay khi model chạy   | Không đọc bản nháp; không finalize nguồn đã lỗi thời               | Integration                    |
| Hai staff cùng claim                                 | Một thành công, một conflict                                       | Concurrency                    |
| Khách gửi tin khi chờ staff                          | Lưu tin, staff thấy; không có cuộc gọi model                       | API + UI                       |
| Handoff trong khi bot đang xử lý                     | Không có assistant message muộn chen vào                           | Concurrency + UI               |
| Logout/role bị thu hồi rồi gửi tiếp                  | Từ chối theo danh tính/trạng thái mới                              | API integration                |
| Model/provider API lỗi                                     | Lỗi rõ; lịch sử/retry còn đúng; không dùng demo ngầm               | Mock failures + live service   |
| HTTP ghi thiếu CSRF hoặc Origin sai                  | Từ chối dù có cookie hợp lệ                                        | API integration                |
| Đổi hội thoại/tài khoản nhanh                        | Response cũ không ghi đè màn hình mới                              | Frontend                       |
| Migration từ 0001, backup/restore                    | Dữ liệu cũ còn nguyên, constraint/head đúng                        | Database                       |

Các ca bổ sung sau review:

| Tình huống                                                                   | Kết quả cần thấy                                                                                        |
| ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| Login thiếu pre-session, token từ phiên khác hoặc pre-session đã bị tiêu thụ | Từ chối; login thành công tạo session/CSRF mới, không tái sử dụng pre-session                           |
| Admin công bố topic mới trong lúc API vẫn chạy                               | Lượt tiếp theo lấy được topic mới; bản nháp vẫn bị loại                                                 |
| Polling cùng ghi, writer bị giữ lâu                                          | PRAGMA đúng trên từng connection; database_busy được xử lý, không lỗi 500 vô danh hoặc retry LLM vô hạn |
| Hai ticket mở, hai message cùng key hoặc nhiều message turn_id=NULL          | Constraint DB chặn trùng đúng phạm vi; tin staff khác key vẫn ghi được                                  |
| Câu ghép chính sách + đơn, hoặc một phần thiếu quyền/thiếu mã                | Các block trả đủ phần có căn cứ và báo phần chưa xử lý; không lộ thông tin đơn                          |
| Đơn đổi trạng thái sau fetched_at                                            | Trả snapshot có thời điểm, không ép gọi model lại chỉ vì đổi trạng thái                                 |
| Đơn đổi chủ/quyền bị thu hồi trước finalize                                  | Chặn snapshot dù fetched_at vẫn mới                                                                     |
| Câu tự do có hai ý nhưng model chỉ gọi một tool                              | Không dùng điều kiện “một tool thành công” làm fast-path; eval ghi lỗi bỏ sót ý nếu phần cuối vẫn thiếu |

## 10. Định nghĩa hoàn thành và giới hạn bàn giao

Lõi M5 đủ để dùng thử local khi hành trình mục 1 và bộ smoke đạt. Bản bàn giao chỉ hoàn thành khi đạt thêm M6–M7, kiểm thử tất định và đánh giá model thật đầy đủ; các mở rộng UX sau M5 không mặc nhiên trở thành phạm vi bắt buộc. Cần phân biệt rõ ba lớp bằng chứng: unit/integration dùng dữ liệu kiểm; end-to-end ứng dụng; đánh giá LLM trên model thật. Tăng số test không thay cho bằng chứng chất lượng trả lời.

SQLite được giữ cho một API process local ở quy mô đã đo. Khi có yêu cầu nhiều process, tải ghi cao hoặc dịch vụ public, đánh giá PostgreSQL và vận hành riêng; phải chuyển và kiểm lại transaction/unique index/concurrency, không chỉ đổi database URL. Các giới hạn public, account recovery, email verification, HTTPS và nguồn đơn ngoài là hạng mục phát hành riêng, chưa nằm trong lời cam kết của bản local này.

## 11. Thông tin có thể làm đổi kế hoạch

Kế hoạch có thể bắt đầu theo mặc định một cửa hàng với nguồn đơn nội bộ. Khi có dữ liệu thực, cần biết: hệ thống bán hàng nào đang dùng, cách chứng minh chủ đơn, nội dung chính sách được người có thẩm quyền cung cấp, provider/model được phép dùng, chính sách dữ liệu và ngân sách API. Chưa có những thông tin đó thì giữ adapter nội bộ và dữ liệu có nhãn; không giả định đã tích hợp đơn thật bên ngoài.

Ưu tiên hiện tại: chốt phần môi trường còn mở ở M0; chạy và báo cáo đầy đủ tập phát triển, tạo bộ nghiệm thu giữ riêng M6; sau đó hoàn thiện tài liệu/checkout sạch ở M7. Không mở rộng nghiệp vụ bán hàng hoặc hạ tầng trước các việc này.

## 12. Nguồn đối chiếu

Đọc ngày 10/12/2026. Các quyết định chia module, phạm vi sản phẩm, ReplyPlan/renderer, thứ tự mốc và ngưỡng nghiệm thu là đề xuất của dự án, không phải kiến trúc duy nhất hay cam kết từ các nguồn dưới đây.

| Nguồn chính thức                                                                                               | Dùng để đối chiếu                                                                |
| -------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling)                                       | Ứng dụng thực thi tool rồi gửi kết quả về model                                  |
| [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)                           | JSON Schema và xác thực response; định dạng đúng không đồng nghĩa nghiệp vụ đúng |
| [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) | Phiên, cookie, xoay token và CSRF                                                |
| [OWASP Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)     | Hash mật khẩu bằng thuật toán phù hợp, ưu tiên Argon2id                          |
| [SQLAlchemy Session basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)                         | Ranh giới session và transaction                                                 |

Các nguồn bổ sung cho bản chỉnh sau review:

| Nguồn chính thức                                                                                                               | Nội dung đối chiếu                                                        |
| ------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------- |
| [OWASP CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) | Pre-session cho login CSRF, hủy pre-session và tạo phiên mới sau xác thực |
| [SQLite WAL](https://www.sqlite.org/wal.html)                                                                                  | Concurrency đọc/ghi, vẫn một writer và vẫn có thể gặp SQLITE_BUSY         |
| [SQLite PRAGMA](https://www.sqlite.org/pragma.html)                                                                            | journal_mode, foreign_keys, busy_timeout và synchronous                   |
| [SQLite Partial Indexes](https://www.sqlite.org/partialindex.html)                                                             | Khóa unique trên tập hàng thỏa điều kiện                                  |
| [SQLite CREATE INDEX](https://www.sqlite.org/lang_createindex.html)                                                            | UNIQUE với các giá trị NULL                                               |

## 13. Lịch sử thử nghiệm workflow intent tại M0, ngày 11/12

Theo yêu cầu sau các kết quả hai pha không đạt ngày 11/12/2026, đã triển khai nhánh `--workflow intent`: model trả danh sách ý định có căn cứ trong câu khách; backend lấy mã đúng định dạng, xử lý thiếu/nhập nhằng, đọc qua adapter theo phạm vi và dựng nội dung từ nguồn. Không gửi nguồn hoặc cho model tự điền tham số nghiệp vụ; tối đa một request model mỗi lượt, không thêm lần sửa JSON.

Tại thời điểm thử nghiệm 11/12, nhánh này chỉ nối fixture tổng hợp và benchmark, chưa thay chatbot trên cổng 5174 hoặc tích hợp ActorContext. Đến M4, luồng sản phẩm đã dùng BoundedChatProvider với xác thực và nguồn thật như mục 2–6; harness fixture vẫn được giữ riêng. Adapter dữ liệu có hợp đồng phải gắn phạm vi và kiểm quyền; fixture không chứng minh phân quyền trên dữ liệu thật. Xem [INTENT_WORKFLOW.md](INTENT_WORKFLOW.md).

Đánh giá giữ năm ca baseline và ngưỡng cũ, thêm mười ca phát triển trong suite variations. Cả hai đã qua cổng trên API thật với ba lần mỗi ca: tổng 47/47 lượt, mỗi lượt một request; p95 từng bộ 8,187469 và 1,539482 giây. Báo cáo nguyên vẹn tại [M0_REPORT.md](M0_REPORT.md). Không gộp số đo hai pha cũ vào nhánh một lần gọi; giữ nguyên báo cáo và hash để đối chiếu. Đây chưa là kiểm quyền thật, tải đồng thời hoặc tập nghiệm thu giữ riêng.

Quyết định sau số đo: dùng GLM-4.7-Flash + intent làm hướng tích hợp tại M1–M4, thay đường hai pha dự kiến ban đầu. M1 tách transport/điều phối; M2–M3 bổ sung danh tính và nguồn thật; M4 tích hợp/kiểm renderer, quyền, phiên bản nguồn và ngữ cảnh hội thoại. Không đưa adapter fixture vào đường sản phẩm. Các điều kiện đăng nhập, lịch sử nguồn và nhân viên đã được triển khai ở M2–M5; nghiệm thu độc lập và kiểm bàn giao/backup vẫn phải hoàn tất ở M6–M7.
