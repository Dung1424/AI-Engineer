# Mây Support — Chatbot chăm sóc khách hàng

Ứng dụng local gồm **Vue 3 + TypeScript**, **FastAPI**, **SQLAlchemy/SQLite**, migration **Alembic** và model qua **Cloudflare Workers AI**. Đây là repo thực hành đầu tiên sau sáu chặng nền tảng, tổ chức thành các lớp có trách nhiệm rõ ràng.

Chatbot giúp khách hàng hỏi chính sách, tra đơn thuộc tài khoản bằng mã, xem lịch sử và tạo yêu cầu nhân viên hỗ trợ. Dữ liệu là cửa hàng **Mây Store giả lập**. Yêu cầu hỗ trợ chỉ được lưu vào database local, không gửi email hoặc nhắn tới người khác.

## Kế hoạch phát triển bản dùng thật

Xem [kế hoạch triển khai chi tiết](docs/IMPLEMENTATION_PLAN.md): phạm vi một cửa hàng, kiến trúc đích, tài khoản/phân quyền, dữ liệu chính sách/đơn, kiểm soát câu trả lời AI, nhân viên tiếp nhận và tiêu chí nghiệm thu từng mốc. Đây là kế hoạch đề xuất; các chức năng bên dưới vẫn mô tả bản hiện tại.

## Tiến độ triển khai theo kế hoạch

Đã tích hợp Cloudflare Workers AI. GLM-4.7-Flash với workflow intent đã qua cổng khả thi trên API thật: baseline 16/16, variations 31/31 lượt đạt; p95 tương ứng 8,187469 và 1,539482 giây. M4 đã dùng GLM + intent một lần phân loại và bộ phát triển qua UI đạt 24/24. Các lần hai pha không đạt được lưu trong [báo cáo M0](docs/M0_REPORT.md).

## Thử workflow intent tại M0

Đã triển khai [workflow ý định một lần gọi model](docs/INTENT_WORKFLOW.md): model phân loại, backend lấy mã và dựng nội dung từ nguồn. Cả hai bộ benchmark đã qua cổng; prototype M0 vẫn dùng fixture và giữ nguyên; chatbot M4 dùng schema/nguồn sản phẩm riêng, đã kiểm qua UI với GLM thật (24/24 ca phát triển). Tiến độ mới nhất theo [kế hoạch](docs/IMPLEMENTATION_PLAN.md).

M1 đã hoàn tất: tách vòng model/tool khỏi adapter, gom kiểm công cụ theo từng lượt và cấp service qua dependency. Xem [báo cáo M1](docs/M1_REPORT.md). M2 đã bổ sung tài khoản, phiên và quyền dữ liệu. Xem [báo cáo M2](docs/M2_REPORT.md). M3 đã qua API/component và hành trình trình duyệt với khách/Admin, xem [báo cáo M3](docs/M3_REPORT.md). M4 đã hoàn tất trong phạm vi local: một lần phân loại, validator/renderer và action tra đơn; bộ phát triển với GLM thật qua UI đạt 24/24 trên prompt v4, xem [báo cáo M4](docs/M4_REPORT.md).

M5 đã có hộp thư nhân viên, tiếp nhận và nhắn hai chiều, chuyển về bot hoặc kết thúc hỗ trợ. Đã kiểm hai phiên khách/nhân viên qua trình duyệt, tải lại và đăng nhập lại; bot thật trả lời được sau khi nhân viên bàn giao. Xem [báo cáo M5](docs/M5_REPORT.md). M6 đánh giá model trên tập nghiệm thu riêng là bước tiếp theo.

M3: khách có giao diện chọn sản phẩm, giỏ hàng, đặt hàng/thanh toán đơn giản và xem đơn của mình; admin có khu quản lý sản phẩm, đơn và chính sách riêng. Mặc định thanh toán COD và mô phỏng có nhãn rõ, chưa thu tiền thật qua cổng thanh toán. Phần mua hàng giữ gọn để tập trung vào chatbot và luồng nhân viên hỗ trợ. Chi tiết và tiêu chí nghiệm thu nằm trong [kế hoạch](docs/IMPLEMENTATION_PLAN.md).

## Giao diện cửa hàng và quản trị M3

Bot phân tích toàn câu qua một lần gọi model, chọn các mốc lời gốc và mã đơn do backend cung cấp. Phủ định/thông tin nền được tách khỏi yêu cầu thật; một phần phân tích lỗi không làm mất yêu cầu độc lập còn hợp lệ. Hỏi nối tiếp tách mã đơn đang trao đổi khỏi chủ đề và việc đang chờ: hỏi chính sách hay xã giao không làm quên đơn. Khi tham chiếu đã lâu hoặc quay về từ nhân viên, bot xác nhận mã trước khi tra lại. Xem [cách xử lý hội thoại](docs/CONVERSATION_HANDLING.md) và chạy `backend/.venv/bin/python scripts/check_conversation.py` để đánh giá model thật trên 44 ca phát triển. Đã xác nhận 3/3 ca nhiễu được chọn bằng model thật trên prompt v7 sau khi sửa việc liên kết mã ở đoạn trước; đây là bằng chứng lịch sử, chưa chạy toàn bộ 43 ca hiện tại hoặc nghiệm thu M6.

Giao diện dùng chung bảng màu xanh rừng và nền kem: cửa hàng có khu giới thiệu/bộ sưu tập, trang tài khoản chia hai vùng trên desktop, giỏ hàng và thanh toán có chỉ dẫn bước. Khu quản trị dùng bảng, thẻ chính sách và biểu mẫu cạnh danh sách; hộp thư nhân viên tách danh sách khỏi vùng hội thoại. Trên điện thoại, vùng hội thoại nhân viên mở riêng và có nút quay lại hộp thư. Chat khách hàng vẫn là khung nổi góc phải. Màu, khoảng cách và trạng thái dùng chung nằm trong `frontend/src/styles/theme.css`; các lớp giao diện theo khu vực nằm cạnh file này. Không thêm thư viện giao diện hoặc phông chữ cần tải từ bên ngoài.

| Vai trò | Đường dẫn | Chức năng |
| --- | --- | --- |
| Khách và người xem | `/shop`, `/shop/:id`, `/cart` | Xem sản phẩm, thêm giỏ, đổi số lượng/xóa món |
| Khách đăng nhập | `/checkout`, `/orders`, `/orders/:code` | Đặt hàng, xem đơn của mình và chat trong khung nổi góc phải |
| Admin | `/admin/products`, `/admin/orders`, `/admin/policies` | Quản lý sản phẩm, tạo/cập nhật đơn cho khách có tài khoản, soạn/công bố chính sách |
| Staff và Admin | `/staff` | Hộp thư chờ/đang xử lý/đã kết thúc, nhận và trả lời yêu cầu; chỉ người phụ trách hoặc Admin được xử lý |

Chat khách hàng nằm trong khung nổi **Chat với Mây** ở góc dưới bên phải trên các trang cửa hàng, giỏ hàng và đơn hàng. Thu gọn hoặc chuyển trang vẫn giữ hội thoại và nội dung đang nhập; nút đồng hồ mở lịch sử, nút + tạo hội thoại mới. Khách chưa đăng nhập được hướng dẫn đăng nhập trước khi chat. Đường dẫn cũ `/chat` chuyển về `/shop?support=open` và tự mở khung hỗ trợ. Từ chi tiết đơn, nút hỗ trợ mở ngay khung này trên trang đơn hàng và giữ mã đơn để tra cứu.

Giỏ hàng giữ trong bộ nhớ qua các trang và khi khách vãng lai đăng nhập; tải lại trang sẽ mất giỏ. Phí giao hàng 30.000đ, miễn phí từ 500.000đ. Backend tính tiền, kiểm giá hiện tại và lưu snapshot sản phẩm/đơn; chọn COD giữ trạng thái chưa thanh toán, mô phỏng không thu tiền thật. Mất kết nối khi gửi đơn thì thử lại cùng mã yêu cầu, không gửi một đơn mới.

Khởi động lại nếu đang chạy bản cũ: nhấn Ctrl+C trong Terminal đang chạy app, rồi chạy từ thư mục repo:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/01-customer-support-chatbot
backend/.venv/bin/support-chat init-db
# Chỉ cần khi muốn nạp 4 sản phẩm/chính sách và 2 đơn mẫu, không ghi đè dữ liệu đã có:
backend/.venv/bin/support-chat seed-demo
python3 scripts/dev.py
```

Sau đó mở [cửa hàng](http://127.0.0.1:5174/shop). Admin đăng nhập sẽ tự vào khu quản trị. `init-db` tạo backup đã kiểm phục hồi trước khi nâng cấp database hiện có. Migration local M3 đã áp dụng và dữ liệu mẫu đã nạp trong phiên triển khai.

## Luồng AI có nguồn M4

Câu hỏi tự do được GLM-4.7-Flash phân loại một lần. Backend lấy mã từ lời khách, đọc đơn theo phiên, lấy bản chính sách công bố và dựng câu bằng ReplyPlan/validator/renderer; không dùng văn bản tự do của model để trả số liệu. Nguồn đơn có thời điểm tra, nguồn chính sách có phiên bản. Câu hỏi nối tiếp chỉ được chọn mã đơn trong trạng thái backend đã xác minh còn hiệu lực; không quét lấy mã từ mọi lời khách cũ hay lời assistant.

Từ chi tiết đơn, chọn hỗ trợ rồi bấm Tra trạng thái đơn trong khung chat để dùng endpoint có cấu trúc, không gọi model. Retry giữ đúng action và request_id. Hai lượt AI toàn process và một lượt/khách là giới hạn mặc định; bận trả 503/Retry-After.

Kiểm smoke mới từ thư mục repo:

```bash
backend/.venv/bin/python scripts/check_m4.py
```

Script chạy tối đa 24 tình huống trên database riêng, đơn được tạo bằng checkout và model thật. Dừng khi lỗi kết nối/quyền/quota; không thay DB người học hoặc dùng demo ngầm. Chạy script có thể tiêu quota model. Kết quả ở backend/runtime/m4-smoke; bộ phát triển 24/24 đã xác minh qua UI được ghi riêng trong báo cáo M4.

## Nhân viên hỗ trợ M5

Đăng nhập tài khoản staff để tự vào [hộp thư hỗ trợ](http://127.0.0.1:5174/staff). Admin mở cùng đường dẫn hoặc chọn **Hỗ trợ khách hàng** trong thanh quản trị. Tài khoản staff được tạo bằng CLI theo [M2_REPORT.md](docs/M2_REPORT.md), đăng ký công khai chỉ tạo khách hàng.

1. Khách mở chat và chọn **Nhờ nhân viên hỗ trợ**. Trong lúc chờ vẫn có thể gửi thông tin; bot tạm dừng.
2. Nhân viên chọn ticket ở **Chờ tiếp nhận**, đọc lịch sử rồi bấm **Tiếp nhận yêu cầu**. Ticket chuyển sang **Tôi phụ trách**; Admin xem toàn bộ ở **Đang xử lý**.
3. Nhân viên và khách nhắn qua lại. Tin nhân viên có nhãn riêng; danh sách và hội thoại tự cập nhật mỗi 3 giây. Enter gửi, Shift+Enter xuống dòng.
4. **Chuyển về chatbot** kết thúc ticket và bật bot; **Kết thúc hỗ trợ** đóng phiên hỗ trợ và khóa ô gửi cho tới khi khách chọn bot hoặc yêu cầu mới. Lịch sử ticket cũ vẫn giữ.

Khi mất kết nối, nút thử lại giữ nguyên nội dung/mã yêu cầu. Nếu dữ liệu vừa được người khác cập nhật, tải trạng thái mới trước khi thao tác lại. Tải lại trang giữ dữ liệu đã gửi, nhưng bản nháp và thao tác chưa xác nhận chỉ giữ trong phiên trang hiện tại. Dùng hai trình duyệt hoặc cửa sổ riêng tư để thử hai tài khoản cùng hostname; hai tab bình thường dùng chung cookie.

## Chạy ngay trên máy

Môi trường: Python 3.9–3.13, Node.js từ 22.12 trở lên và npm. Phiên bản đã chạy nằm trong [ENVIRONMENT.md](docs/ENVIRONMENT.md).

Cài backend một lần, chạy từng dòng:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/01-customer-support-chatbot/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
cp .env.example .env
support-chat init-db
```

`cp` chỉ dùng lần đầu khi chưa có `.env`; nếu đã cấu hình model, giữ file hiện có. Mỗi project có venv riêng. Dùng `python -m pip` để cài cho đúng môi trường.

Cài frontend một lần:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/01-customer-support-chatbot/frontend
npm ci --cache .npm-cache --no-audit --no-fund
```

Sau đó, từ thư mục project:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/01-customer-support-chatbot
python3 scripts/dev.py
```

Mở **http://127.0.0.1:5174/**. API và Swagger: **http://127.0.0.1:8010/api/docs**. Ctrl+C ở Terminal chạy script sẽ dừng hai process do script tạo. Script không tắt process khác khi cổng đã có người dùng.

Muốn chạy hai Terminal riêng: tại backend, kích hoạt `.venv`, chạy `python -m uvicorn support_chat.main:app --host 127.0.0.1 --port 8010`; tại frontend chạy `npm run dev`. Proxy Vite chuyển `/api` sang backend, giữ cookie cùng origin. Giữ đúng hostname `127.0.0.1` khi học; `localhost` có cookie/lịch sử trình duyệt khác.

## Bắt đầu trò chuyện

Đăng ký/đăng nhập trước, sau đó gửi câu đầu hoặc bấm **Bắt đầu trò chuyện**; ứng dụng tự tạo hội thoại theo cấu hình backend. Giao diện không còn hộp chọn model, nút thử luồng mẫu, thẻ điền đơn mẫu hoặc hướng dẫn cấu hình model. Chính sách và nguồn đối chiếu vẫn mở được trong khung thông tin.

Cấu hình mặc định là Cloudflare, chỉ quản lý ở backend. Thiếu cấu hình hoặc provider lỗi sẽ trả lỗi rõ ràng, không tự chuyển sang câu trả lời mẫu. Hội thoại ẩn danh cũ được lưu dưới nhãn legacy, không tự gán cho tài khoản mới; có lệnh export-legacy để xem bản lưu. Adapter cũ và benchmark được giữ phục vụ kiểm thử/đối chiếu khi sang M1. Xem [MODEL_SETUP.md](docs/MODEL_SETUP.md).

## Thử toàn bộ luồng trong vài phút

1. Đảm bảo backend đã cấu hình Cloudflare, mở app, đăng ký/đăng nhập tài khoản khách rồi hỏi “Chính sách đổi trả thế nào?”. Mở nguồn bên dưới câu trả lời để đọc dữ liệu tool đã dùng.
2. Gán chủ đơn mẫu bằng CLI theo [M2_REPORT.md](docs/M2_REPORT.md), rồi hỏi “Kiểm tra đơn MAY-1001.”. Chỉ tài khoản đã được gán mới nhận kết quả. Mã thiếu thì hỏi lại; mã của người khác/không có trả cùng thông báo chung.
3. Đánh giá câu trả lời, đổi tên hội thoại, tải lại trang và mở lịch sử. Dữ liệu được lưu vào SQLite, không chỉ trong bộ nhớ frontend.
4. Chọn **Nhờ nhân viên hỗ trợ** rồi mở phiên staff riêng để tiếp nhận/trả lời; chỉ khi còn chờ khách mới tự chọn **Quay lại chatbot**. Khi đã có nhân viên, người phụ trách hoặc Admin thực hiện bàn giao.

init-db không tự seed. seed-demo nạp 4 sản phẩm, 4 chính sách và hai đơn giả lập chưa gán chủ; dùng assign-order có cờ --allow-fixture khi thực hành. Lệnh quản trị và xuất lịch sử cũ tại [M2_REPORT.md](docs/M2_REPORT.md).

## Kiến trúc và cách đọc

| Thư mục | Việc chính |
| --- | --- |
| `backend/src/support_chat/api` | Route HTTP, phiên trình duyệt, chuẩn hóa request metadata |
| `backend/src/support_chat/domain` | Schema, giá trị trao đổi và lỗi nghiệp vụ |
| `backend/src/support_chat/services` | ChatOrchestrator, cấu hình workflow, ToolExecutor và các service hội thoại/hỗ trợ |
| `backend/src/support_chat/repositories` | ORM, truy vấn, transaction và lưu lượt trả lời |
| `backend/src/support_chat/providers` | LLMClient protocol, client HTTP Cloudflare/Ollama và lớp tương thích provider/demo |
| `backend/migrations` | Lịch sử thay đổi schema database |
| `frontend/src/services` | HTTP client duy nhất, kiểu lỗi thống nhất |
| `frontend/src/composables` | Trạng thái hội thoại và xử lý request đến lệch thứ tự |
| `frontend/src/components` | Các phần giao diện độc lập theo trách nhiệm |

Bắt đầu ở [READING_GUIDE.md](docs/READING_GUIDE.md), sau đó đọc [ARCHITECTURE.md](docs/ARCHITECTURE.md) để hiểu transaction, idempotency và giới hạn. Hợp đồng endpoint ở [API.md](docs/API.md).

## Kiểm tra khi sửa code

Tại backend, sau khi kích hoạt `.venv`:

```bash
python -m pytest -q
ruff check .
ruff format --check .
python -m pip check
```

Tại frontend:

```bash
npm test
npm run build
```

Build chạy TypeScript kiểm kiểu trước khi tạo bundle. Test provider thật dùng HTTP mock để kiểm giao thức; chế độ Ollama trên model thật cần kiểm riêng. Kết quả đã chạy và những phần chưa kiểm được ghi tại [ENVIRONMENT.md](docs/ENVIRONMENT.md).

Repo có session scope, migration, idempotency và ranh giới transaction để học cấu trúc ứng dụng nghiêm túc. M2 đã có đăng nhập và quyền theo tài khoản; email chưa được xác minh, nên việc gán đơn là thao tác quản trị có chủ đích. Đây là ứng dụng local một cửa hàng, chưa là dịch vụ đa tenant hoặc hệ thống tổng đài production.


Ngữ cảnh bản v9 đã kiểm ba luồng nhiều lượt với AI thật (3/3, chín lượt gọi gồm ngữ cảnh), ba tình huống phân loại tham chiếu riêng (3/3), và 327 kiểm thử backend. Luồng tra đơn → hỏi phí → hỏi lại đơn hiện giữ đúng mã; tham chiếu quá 30 phút hoặc qua nhân viên cần xác nhận lại. Đây là kiểm chọn lọc, chưa phải toàn bộ 43 ca hay nghiệm thu M6.

Mã đơn gửi riêng như MAY-1003 được tra trực tiếp, không gọi AI. Mã không tìm được trong tài khoản nhận thông báo kiểm tra lại mã. Tin lỗi cũ giữ nguyên trong lịch sử; gửi tin mới để thử bản sửa.
