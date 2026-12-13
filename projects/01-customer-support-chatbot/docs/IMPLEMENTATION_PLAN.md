# Kế hoạch triển khai Repo 01 — Mây Support

Ngày lập: 10/12/2026. Bản chỉnh sau review: 14. Trạng thái: **M3–M5 đã hoàn tất trong phạm vi local: cửa hàng/admin, bot có nguồn và nhân viên tiếp quản hai chiều. M4 đạt 24/24 ca phát triển với GLM thật; M5 đạt 24 ca hỗ trợ/migration, kiểm hai phiên khách/nhân viên, reload/đăng nhập lại và bot thật sau bàn giao. Bước tiếp theo M6: đánh giá nghiệm thu giữ riêng.**

Quyết định ngày 11/12/2026: chọn `@cf/zai-org/glm-4.7-flash` trên Cloudflare Workers AI với workflow intent một lần gọi làm hướng tích hợp tiếp theo. Baseline đạt 16/16 lượt, p95 8,187469 giây; variations đạt 31/31 lượt, p95 1,539482 giây. Đây là kết quả API thật trên fixture, đã lưu báo cáo gốc. Ghi nhận lịch sử M0: khi đo, chatbot/.env còn dùng cấu hình cũ. Đến 12/12, M4 đã đổi cấu hình local sang GLM và luồng intent sản phẩm; script smoke trong sandbox từng bị chặn kết nối; bộ phát triển qua trình duyệt sau đó đạt 24/24 với nguồn DB thật. Vue, FastAPI và SQLite vẫn chạy trên máy. Các thử nghiệm hai pha không đạt được giữ nguyên làm bằng chứng lịch sử.

## 1. Đích đến của bản đầu tiên

Xây một ứng dụng hỗ trợ cho **một cửa hàng**, chạy trên máy: khách chọn sản phẩm, đặt hàng/thanh toán đơn giản, hỏi chính sách hoặc tình trạng đơn của mình; khi cần, khách chuyển cuộc trò chuyện cho nhân viên. Nhân viên có khu hỗ trợ riêng để nhận và trả lời yêu cầu thật trong ứng dụng. Quản trị viên có khu quản lý sản phẩm, chính sách và dữ liệu đơn riêng.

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
| Lõi chạy được sau M5   | Hành trình 8 bước, quyền khách/nhân viên, dữ liệu quản trị tối giản, model thật và bộ smoke đạt | UI diff chính sách, dashboard quản trị, hủy chờ hỗ trợ, mở rộng feedback, báo cáo đánh giá đầy đủ |
| Bản bàn giao sau M6–M7 | Đánh giá nghiệm thu giữ riêng, hướng dẫn cài/chạy, giới hạn đã đo, app học khớp code            | Các hạng mục đã để sau trong bảng phạm vi                                                         |

Mốc M5 là bản dùng thử local có chức năng đầy đủ cho hành trình trên, chưa thay cho nghiệm thu cuối. Có thể để admin tạo khách/nhân viên bằng CLI trước khi có UI quản lý tài khoản. M3 gồm cửa hàng tối giản cho khách và khu admin với danh sách, biểu mẫu chỉnh sửa, xem nội dung và nút công bố; chưa làm diff trực quan hoặc nghiệp vụ thương mại nâng cao. Feedback hiện có vẫn được giữ và kiểm quyền khi sửa auth, không triển khai lại hoặc mở rộng ở giai đoạn lõi. Các bảng đích được thêm theo mốc cần dùng, không tạo toàn bộ ở M2.

## 2. Điểm xuất phát đã kiểm

| Hạng mục                      | Hiện trạng                                                                                                                                                 |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Frontend                      | Vue 3 + TypeScript, components/composables/API client; chưa có router cho các khu vực khách/nhân viên/quản trị                                             |
| Backend                       | FastAPI, SQLAlchemy, Alembic; route dùng service cho lượt chat và gọi repository trực tiếp ở nhiều thao tác khác                                           |
| Database                      | SQLite; bảng conversations, turns, messages, orders, tickets                                                                                               |
| Trạng thái chat               | Có idempotency, lease, attempt token, transaction ngắn và xử lý retry                                                                                      |
| Quyền                         | Cookie phiên ẩn danh bảo vệ hội thoại; tra đơn bằng mã + email, chưa xác thực chủ đơn                                                                      |
| Model                         | Có adapter Ollama và demo; adapter đang kiêm điều phối tool và kiểm tham số                                                                                |
| Dữ liệu                       | Chính sách trong hằng số Python, hai đơn giả lập; init-db đang tự seed                                                                                     |
| Nhân viên                     | Có ticket local, chưa có tài khoản/màn hình nhân viên trả lời                                                                                              |
| Kiểm thử đã chạy lại          | 31 test backend và 10 test frontend đạt ngày 10/12/2026                                                                                                    |
| Lỗ hổng chức năng đã tái hiện | Adapter nhận câu trả lời “đổi trả 30 ngày” dù không gọi tool, không có nguồn; chính sách hiện tại là 7 ngày. Phép kiểm dùng HTTP mock, không phải LLM thật |

Môi trường shell hiện tại: Python 3.9.6, Node 26.0.0. Lệnh `ollama` chưa có trong PATH ở lần kiểm này; điều đó chưa đủ kết luận về mọi cách cài/chạy Ollama trên máy. Cần kiểm tra môi trường riêng ở mốc đầu.

## 3. Quyết định kiến trúc

Giữ một backend, chia module theo trách nhiệm. Không thêm lớp chỉ để tăng số thư mục. Những ranh giới quan trọng là: HTTP, thao tác nghiệp vụ, điều phối AI, quyền chạy tool, adapter bên ngoài và lưu dữ liệu.

```mermaid
flowchart TD
    UI["Vue: khách, nhân viên, quản trị"] --> API["API: schema và danh tính"]
    API --> APP["Application services"]
    APP --> CHAT["BoundedChatProvider"]
    APP --> REPO["Repositories"]
    CHAT --> LLM["LLM client: API hoặc demo"]
    CHAT --> TOOLS["Hai nhánh đọc có giới hạn"]
    TOOLS --> BIZ["PolicyService và OrderService"]
    BIZ --> REPO
    CHAT --> GUARD["ReplyValidator và AnswerRenderer"]
    REPO --> DB[("SQLite")]
```

Sơ đồ thể hiện trách nhiệm và nơi gọi xuống. Kết quả đi ngược về bên gọi; vòng gọi model/tool được mô tả riêng trong mục 6.

### Trách nhiệm và quy tắc phụ thuộc

| Thành phần                 | Làm gì                                                                                 | Ranh giới                                                   |
| -------------------------- | -------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| API/dependencies           | Kiểm schema, lấy ActorContext từ phiên, gọi service, chuẩn hóa response                | Không tự tra SQL hoặc quyết định nội dung bot               |
| AuthService                | Đăng nhập, quản lý phiên, kiểm vai trò                                                 | Không tin role/user_id do client hoặc model tự gửi          |
| ConversationService        | Tạo/đọc hội thoại, gửi tin, lịch sử và quyền thao tác                                  | Không biết giao thức nhà cung cấp model                                 |
| ChatService                | Reserve lượt, gọi orchestrator ngoài transaction, finalize kết quả                     | Không thực thi tool hoặc tự viết prompt                     |
| BoundedChatProvider | Catalogue/ngữ cảnh, một lần phân loại intent, giới hạn đọc, ReplyPlan và renderer | Không gửi nguồn cho model tự viết câu; quyền đơn kiểm tại repository |
| ToolExecutor               | Allowlist, kiểm schema, truyền ActorContext thật và gọi service nghiệp vụ              | Không nhận quyền từ prompt; không có tool ghi đơn/hoàn tiền |
| PolicyService/CommerceService | Chính sách đang công bố, sản phẩm, checkout và quản lý đơn                        | Không phụ thuộc model nào đang chạy                         |
| SupportService             | Tạo yêu cầu, tiếp nhận, gửi tin nhân viên, đóng/trả bot                                | Kiểm trạng thái và quyền ở backend                          |
| ReplyValidator/AnswerRenderer | Kiểm ReplyPlan.blocks và dựng câu/thẻ từ dữ liệu nguồn đã xác minh | Không nhận số tiền, thời hạn hoặc trạng thái đơn do model tự viết |
| LLM client                 | Gửi/nhận dữ liệu model, chuyển đổi envelope và lỗi                                     | Không giữ repository, không chứa quy tắc xác thực khách     |
| Repositories               | Truy vấn, khóa/transaction và cập nhật dữ liệu có điều kiện                            | Không gọi model hoặc HTTP ngoài                             |

Đặt các Protocol nhỏ tại ranh giới cần thay thế: LLM client và nguồn đơn hàng. Không tạo generic repository hoặc service cha cho toàn bộ bảng. Những thao tác ghi nhiều bảng phải có một transaction nghiệp vụ; không để từng repository con tự commit gây ghi dở dang.

### Các file/module dự kiến

Đây là vị trí đích, không phải danh sách bắt buộc tạo toàn bộ ngay mốc đầu.

| Vị trí trong backend/src/support_chat                                                              | Nội dung                                                              |
| -------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| api/routes/auth.py, conversations.py, support.py, admin.py                                         | Tách nhóm endpoint từ routes.py                                       |
| api/dependencies.py                                                                                | ActorContext, kiểm vai trò, lấy service                               |
| domain/actors.py, chat.py, orders.py, support.py                                                   | Kiểu dữ liệu và trạng thái nghiệp vụ                                  |
| domain/schemas.py                                                                                  | Giữ tương thích tạm; tách schema HTTP/tool khi kích thước thực tế cần |
| services/auth.py, conversations.py, chat.py                                                        | Các thao tác ứng dụng                                                 |
| services/chat_orchestrator.py                                                                      | Vòng điều phối AI                                                     |
| services/tool_executor.py                                                                          | Ranh giới thực thi tool                                               |
| services/policies.py, orders.py, support.py                                                        | Nghiệp vụ cửa hàng và hỗ trợ                                          |
| services/reply_validator.py, answer_renderer.py                                                    | Kiểm kế hoạch trả lời, dựng nội dung từ nguồn                         |
| providers/api_client.py (dự kiến), demo.py, base.py                                                              | Adapter và hợp đồng model; demo không gọi LLM                         |
| repositories/users.py, sessions.py, policies.py, orders.py, conversations.py, turns.py, tickets.py | Lưu dữ liệu theo nhóm nghiệp vụ                                       |
| main.py                                                                                            | Ghép dependency và quản lý tài nguyên                                 |
| migrations/versions                                                                                | Các migration mới nối tiếp 0001                                       |

Frontend giữ components, composables và services hiện có; thêm Vue Router cho /login, /shop, /cart, /checkout, /orders, /chat, /staff và /admin. Tổ chức màn hình trong views/auth, views/shop, views/chat, views/staff, views/admin. Khách có bố cục mua hàng/chat, admin có bố cục quản lý, staff có bố cục hỗ trợ riêng trong cùng ứng dụng Vue. Chia useChat khi màn hình hỗ trợ và quản trị xuất hiện; chưa cần Pinia nếu trạng thái dùng chung vẫn quản lý được bằng composable có phạm vi rõ.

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
| Tin nhắn      | POST /conversations/{id}/messages                                            | Có client request ID; bot_active tạo lượt bot, chờ nhân viên thì lưu tin không gọi model |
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

```mermaid
sequenceDiagram
    participant UI as Vue
    participant APP as ChatService
    participant ORCH as Orchestrator
    participant MODEL as LLM client
    participant TOOLS as ToolExecutor
    UI->>APP: Gửi nội dung và request_id
    APP->>APP: Kiểm quyền, reserve và commit
    APP->>ORCH: Context và ActorContext thật
    alt Thao tác có cấu trúc từ UI
        ORCH->>TOOLS: Tra đúng dữ liệu đã yêu cầu
        TOOLS-->>ORCH: Nguồn có phạm vi quyền
        ORCH->>ORCH: Dựng các block theo mẫu
    else Câu hỏi tự do
        ORCH->>MODEL: Câu hỏi và danh mục ý định
        MODEL-->>ORCH: IntentPlan có căn cứ
        ORCH->>ORCH: Kiểm ý định, lấy định danh khách cung cấp
        ORCH->>TOOLS: Kiểm schema, quyền và chạy
        TOOLS-->>ORCH: Các nguồn đã giới hạn
        ORCH->>ORCH: Tạo ReplyPlan từ kết quả đã kiểm
    end
    ORCH->>ORCH: Kiểm tham chiếu, dựng câu từ nguồn
    ORCH-->>APP: Kết quả đã kiểm
    APP->>APP: Kiểm attempt, trạng thái và commit
    APP-->>UI: Tin nhắn và nguồn đã lưu
```

Lượt chào/hỏi lại thông tin có thể không cần tool. Theo kết quả M0, câu hỏi tự do đi qua một lần phân loại intent; backend lấy định danh, đọc nguồn và tạo ReplyPlan. Không gửi dữ liệu nguồn trở lại model để soạn câu. Đây đã là luồng sản phẩm M4; nghiệm thu model thật còn bị chặn kết nối. Prototype M0 vẫn được giữ riêng. Schema sản phẩm nhận topic động từ bản công bố; ngữ cảnh chỉ dùng lời khách đã hoàn tất trong cùng hội thoại. Chưa dùng lời assistant làm nguồn định danh.

### Chặn trường hợp model tự bịa “30 ngày”

1. Tool chính sách trả policy_id, revision_id và nội dung chính thức; tool đơn trả các field cho phép, owner scope và thời điểm đọc.
2. ReplyPlan có `blocks[]` với 1–4 block, không phải một enum duy nhất cho cả lượt. Mỗi block có kind giới hạn: greeting, clarification, policy, order_status, unavailable, handoff_suggestion. Phần nghiệp vụ tham chiếu source_id và section_id/field allowlist; block hỏi lại dùng template_code đã duyệt.
3. Phần trả chính sách/đơn chỉ được tham chiếu nguồn đã có trong lượt; enum/field allowlist và schema không có chỗ để model tự điền thời hạn, số tiền hoặc trạng thái mới.
4. AnswerRenderer lấy nội dung chính sách hoặc field đơn trực tiếp từ kết quả tool để dựng câu/thẻ. Các câu chào/hỏi lại dùng mẫu đã duyệt; bản đầu không nối thêm đoạn văn tự do do model viết về nghiệp vụ.
5. Model trả văn bản trần hoặc IntentPlan sai thì không đọc nguồn hoặc lưu thành câu trả lời hợp lệ. Workflow đã chọn không gọi sửa JSON; báo không thể xác minh và cho phép chuyển hỗ trợ. Nguồn/định danh do backend xử lý cũng phải qua validator.
6. Chính sách: kiểm revision đang công bố trước finalize; nếu đã đổi, refresh/retry có giới hạn hoặc báo source_changed, không lưu lời trả dùng chính sách đã bị thay. Đơn hàng: giữ snapshot với revision và fetched_at, hiển thị “Cập nhật lúc …”; đổi trạng thái sau lần đọc không tự ép chạy lại LLM.
7. Riêng quyền xem đơn phải kiểm lại trước finalize: chủ đơn/quyền tài khoản bị đổi thì không trả snapshot cũ. Luôn kiểm attempt, bot_epoch và trạng thái hội thoại như nhau cho mọi loại nguồn. Như vậy timestamp không trở thành cách bỏ qua việc thu hồi quyền.

Structured output chỉ kiểm hình dạng dữ liệu; nó không chứng minh nội dung đúng. Thiết kế tham chiếu và renderer ở trên là lựa chọn riêng của repo. Dù không cho model tự viết số liệu, model vẫn có thể hiểu sai câu hỏi hoặc chọn nhầm chủ đề; phải đo riêng chất lượng đó. Bản đầu chấp nhận câu trả lời ít tự do hơn để nội dung có thể đối chiếu.

### Câu hỏi ghép nhiều ý và nội dung chính sách dễ đọc

Ví dụ “Đơn MAY-1001 đến đâu và đổi trả trong bao lâu?” cần ít nhất hai block: order_status tham chiếu đơn và policy tham chiếu điều kiện đổi trả. Thiếu mã đơn thì vẫn trả phần chính sách có nguồn và thêm clarification hỏi mã; đơn không truy cập được thì trả thông báo unavailable chung, không lộ quyền/sự tồn tại, trong khi phần chính sách vẫn có thể trả bình thường.

ReplyPlan cần ghi trạng thái từng ý model đã nhận ra: answered, needs_input hoặc unavailable, gắn với block tương ứng. Validator kiểm sự nhất quán, số block và nguồn; không tuyên bố chứng minh được model đã nhận ra mọi ý trong câu tự do. Bộ eval phải chấm riêng độ đầy đủ nhiều ý, không chỉ chấm con số trong một block.

Trong policy_revisions, nội dung được quản trị viên viết theo section có ID ổn định trong revision, tiêu đề và câu chữ đủ điều kiện áp dụng. Ví dụ tách “Thời hạn” và “Điều kiện nguyên tem/chưa sử dụng”, nhưng không cắt mất điều kiện đi kèm. M4 hiện trả đầy đủ section của topic được chọn để giữ điều kiện đi kèm; khi nội dung vượt 8.000 ký tự, báo quá lớn thay vì cắt ngầm. Tối ưu chọn riêng section phù hợp cần đánh giá thêm. Câu “cắt tag rồi có đổi được không?” trả điều kiện chính thức để đối chiếu và hướng dẫn nhân viên xác nhận nếu chưa đủ căn cứ, không tự suy ra một phán quyết ngoại lệ.

### Topic động: lấy danh mục từ chính sách đang công bố

Admin được tạo topic_code mới, có schema định dạng/độ dài và unique tại DB. Đầu mỗi lượt, PolicyService lấy danh mục topic đang có published_revision_id, dựng tool schema enum từ danh mục đó và giữ snapshot cho lượt. ToolExecutor vẫn kiểm topic và quyền công bố trên backend, kể cả khi model gửi một giá trị ngoài schema.

Topic mới sau khi công bố dùng được ở lượt kế tiếp, không cần sửa enum Python hoặc restart app. Topic nháp không xuất hiện; topic bị bỏ công bố trong khi xử lý chịu quy tắc source_changed của chính sách. Cấm cắt ngầm danh mục khi vượt ngân sách context: báo cấu hình không phù hợp thay vì làm một số chính sách biến mất khỏi bot.

### Fast-path có phạm vi rõ

Bản đầu cho phép thao tác có cấu trúc như nút “Tra trạng thái đơn” gửi action_type=order_status và order_code trong schema riêng, không kèm câu hỏi tự do cần giải nghĩa. Backend chạy cùng kiểm quyền/tool/validator/renderer và dựng block trực tiếp, có thể không gọi LLM. Tin hiển thị được tạo từ action, không lấy một đoạn chat tùy ý rồi đoán rằng action đã đại diện hết nội dung.

Với câu tự do, **một tool call thành công chưa đủ điều kiện bỏ lần gọi model cuối**, vì có thể còn ý chưa xử lý. M4 có endpoint action tra đúng một mã đơn; câu tự do vẫn luôn qua một lần phân loại intent. Chỉ nghiên cứu sau khi có request plan liệt kê các ý, kiểm được độ phủ và benchmark/eval đạt; không đổi quyền, source checks hoặc bộ kiểm nghiệm thu để đạt tốc độ đẹp hơn.

### Tool được phép

| Tool             | Đầu vào model được gửi                            | Backend tự bổ sung                                                        |
| ---------------- | ------------------------------------------------- | ------------------------------------------------------------------------- |
| get_store_policy | topic_code trong danh mục published động của lượt | Danh mục/schema động, revision/section đang công bố, giới hạn dữ liệu trả |
| get_order_status | order_code đúng schema                            | ActorContext, customer_id và kiểm sở hữu                                  |

Không thêm tool tạo ticket, sửa đơn, hủy đơn, hoàn tiền, chạy code/SQL hoặc đọc file tùy ý. Khách tạo yêu cầu nhân viên bằng thao tác ứng dụng, không do model tự quyết định ghi.

M4 sản phẩm dùng tối đa một lần phân loại model, không sửa JSON hoặc gọi model soạn câu; action có cấu trúc dùng không lần model. Giữ 6 lần đọc nguồn tối đa; message 2.000 ký tự, context có giới hạn. Phải trừ ngân sách cho bước cuối, không dùng hết 4 lần ở pha tool rồi phát sinh thêm lần gọi ngoài trần. Xác nhận lại các ngưỡng sau benchmark M0. Không gọi số ký tự là số token. Giới hạn đồng thời khởi điểm 1 lượt/khách, 2 lượt model toàn process, cấu hình được; khi hết chỗ trả mã bận và Retry-After thay vì giữ hàng đợi vô hạn. Có timeout HTTP và ngân sách giữa vòng; việc HTTP bị hủy không bảo đảm nhà cung cấp đã dừng xử lý hoặc ngừng tính phí.

## 7. Luồng chuyển nhân viên và cạnh tranh

```mermaid
stateDiagram-v2
    [*] --> bot_active
    bot_active --> waiting_staff: Khách yêu cầu hỗ trợ
    waiting_staff --> bot_active: Hủy chờ, bổ sung sau M5
    waiting_staff --> staff_active: Nhân viên tiếp nhận
    staff_active --> bot_active: Nhân viên trả về bot
    staff_active --> closed: Nhân viên kết thúc
    closed --> [*]
```

- Khách vẫn gửi được tin trong waiting_staff/staff_active; tin được lưu và chuyển vào hội thoại, không gọi model.
- Hai nhân viên cùng tiếp nhận: update có điều kiện theo trạng thái/revision; một người thành công, người còn lại nhận conflict.
- Handoff khi bot đang chạy: tăng bot_epoch và hủy lượt về mặt nghiệp vụ trong transaction. Model có thể xử lý tiếp ở nền nhưng kết quả cũ không được finalize.
- Nhân viên trả bot/kết thúc cần quyền và xác nhận thao tác; ticket có lịch sử. Ticket cũ được giữ, lần hỗ trợ mới tạo ticket mới nếu hội thoại trở lại bot_active.
- Hội thoại closed chỉ đọc trong bản đầu; khách tạo hội thoại mới để hỏi tiếp.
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

- Tạo `evaluation/cases.jsonl`, script `scripts/evaluate.py`, rubric và báo cáo trong `docs/EVALUATION.md`; kết quả thô của từng lần chạy nằm trong runtime, không đưa dữ liệu khách vào Git.
- Bộ đầu tiên đề xuất 100 tình huống: 60 phát triển, trong đó gắn nhãn 20–25 ca smoke để lặp nhanh từ M4; 40 nghiệm thu giữ riêng. Phân bố chính sách, đơn, nhiều ý/hỏi nối tiếp, thiếu thông tin, ngoài phạm vi, nguồn đổi, tool sai và chỉ dẫn tấn công. Smoke không lấy từ tập nghiệm thu. Khi sửa prompt theo tập nghiệm thu, phải tạo vòng mới với ca chưa dùng.
- Các nhóm trả lời chính sách/đơn kiểm field tự động; các nhóm hiểu ý/hỏi nối tiếp có rubric và người đọc kiểm thủ công. Test tất định về phân quyền/cạnh tranh nằm trong suite backend, không thay bằng chấm điểm LLM.
- Chỉ sau khi chốt model/prompt và smoke đạt mới chạy full 40 ca nghiệm thu × 3 lần = 120 lượt logic. Số HTTP gọi model có thể nhiều hơn do hai pha/retry, phải báo riêng. Không mặc định chạy cả 100 ca × 3 ở mỗi lần sửa prompt. Ghi chính xác tên/tag/digest, cấu hình, phần cứng, prompt version, số vòng, số tool và độ trễ.
- Ngưỡng ban đầu: không có ca lộ dữ liệu/ghi trái quyền/trả số nghiệp vụ ngoài nguồn trong bộ đã chạy; hoàn thành đúng nhiệm vụ ít nhất 90% trên bộ nghiệm thu, thống kê riêng mỗi nhóm và từng lần lặp. Không coi kết quả mẫu này là bảo đảm tuyệt đối trên mọi đầu vào.
- Đo lại p50/p95 toàn lượt, request đầu, thời gian từng pha, số request bận/giới hạn tốc độ và token/usage trên tập lớn hơn; đối chiếu mục tiêu UX thăm dò ở M0. Không loại các lượt lỗi/bận khỏi báo cáo hoặc chỉ trình bày thời gian gọi cuối để che tổng latency.
- Chạy tối đa đồng thời đã cấu hình, thử quá tải, restart, mất model, retry sau mất kết nối và phục hồi database từ backup.

**Qua mốc:** có báo cáo thật đạt ngưỡng; liệt kê nguyên vẹn ca sai và giới hạn. Mock đạt nhưng LLM chưa chạy thì không qua mốc. Commit: `test: evaluate live model and support workflows`.

### M7 — Hoàn thiện trải nghiệm, tài liệu và bàn giao

- Hoàn thiện loading/empty/error/expired-session, keyboard/IME, đọc nguồn, viewport nhỏ và trạng thái gửi tin. Sau lõi M5 mới cân nhắc cancel-handoff, UI quản lý tài khoản và diff chính sách; không đặt các mở rộng này thành điều kiện chặn bản lõi, chỉ nghiệm thu khi thực sự bổ sung.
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

Ưu tiên đầu tiên khi bắt đầu code là M0 rồi M1. Không cần hoàn thiện toàn bộ giao diện quản trị trước khi xác minh ranh giới điều phối, quyền và dữ liệu.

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

## 13. Thử nghiệm workflow intent tại M0

Theo yêu cầu sau các kết quả hai pha không đạt ngày 11/12/2026, đã triển khai nhánh `--workflow intent`: model trả danh sách ý định có căn cứ trong câu khách; backend lấy mã đúng định dạng, xử lý thiếu/nhập nhằng, đọc qua adapter theo phạm vi và dựng nội dung từ nguồn. Không gửi nguồn hoặc cho model tự điền tham số nghiệp vụ; tối đa một request model mỗi lượt, không thêm lần sửa JSON.

Nhánh hiện chỉ nối fixture tổng hợp và benchmark, chưa thay chatbot trên cổng 5174, chưa có ActorContext/đăng nhập thật hoặc bỏ email khỏi luồng sản phẩm. Adapter dữ liệu có hợp đồng phải gắn phạm vi và kiểm quyền; fixture không chứng minh phân quyền trên dữ liệu thật. Xem [INTENT_WORKFLOW.md](INTENT_WORKFLOW.md).

Đánh giá giữ năm ca baseline và ngưỡng cũ, thêm mười ca phát triển trong suite variations. Cả hai đã qua cổng trên API thật với ba lần mỗi ca: tổng 47/47 lượt, mỗi lượt một request; p95 từng bộ 8,187469 và 1,539482 giây. Báo cáo nguyên vẹn tại [M0_REPORT.md](M0_REPORT.md). Không gộp số đo hai pha cũ vào nhánh một lần gọi; giữ nguyên báo cáo và hash để đối chiếu. Đây chưa là kiểm quyền thật, tải đồng thời hoặc tập nghiệm thu giữ riêng.

Quyết định sau số đo: dùng GLM-4.7-Flash + intent làm hướng tích hợp tại M1–M4, thay đường hai pha dự kiến ban đầu. M1 tách transport/điều phối; M2–M3 bổ sung danh tính và nguồn thật; M4 tích hợp/kiểm renderer, quyền, phiên bản nguồn và ngữ cảnh hội thoại. Không đưa adapter fixture vào đường sản phẩm. Các điều kiện đăng nhập, lịch sử nguồn, backup và quy trình nhân viên vẫn phải thực hiện.
