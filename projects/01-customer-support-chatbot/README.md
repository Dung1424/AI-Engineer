# Mây Support — Chatbot chăm sóc khách hàng

Ứng dụng local gồm **Vue 3 + TypeScript**, **FastAPI**, **SQLAlchemy/SQLite**, migration **Alembic** và model qua **Cloudflare Workers AI**. Đây là repo thực hành đầu tiên sau sáu chặng nền tảng, tổ chức thành các lớp có trách nhiệm rõ ràng.

Chatbot giúp khách hàng hỏi chính sách, tra đơn bằng mã + email, xem lịch sử và tạo yêu cầu nhân viên hỗ trợ. Dữ liệu là cửa hàng **Mây Store giả lập**. Yêu cầu hỗ trợ chỉ được lưu vào database local, không gửi email hoặc nhắn tới người khác.

## Kế hoạch phát triển bản dùng thật

Xem [kế hoạch triển khai chi tiết](docs/IMPLEMENTATION_PLAN.md): phạm vi một cửa hàng, kiến trúc đích, tài khoản/phân quyền, dữ liệu chính sách/đơn, kiểm soát câu trả lời AI, nhân viên tiếp nhận và tiêu chí nghiệm thu từng mốc. Đây là kế hoạch đề xuất; các chức năng bên dưới vẫn mô tả bản hiện tại.

## Tiến độ triển khai theo kế hoạch

Đã tích hợp Cloudflare Workers AI. GLM-4.7-Flash với workflow intent đã qua cổng khả thi trên API thật: baseline 16/16, variations 31/31 lượt đạt; p95 tương ứng 8,187469 và 1,539482 giây. Chọn cấu hình này cho hướng tích hợp tiếp theo. Chatbot/.env vẫn giữ cấu hình cũ. Các lần hai pha không đạt được lưu trong [báo cáo M0](docs/M0_REPORT.md).

## Thử workflow intent tại M0

Đã triển khai [workflow ý định một lần gọi model](docs/INTENT_WORKFLOW.md): model phân loại, backend lấy mã và dựng nội dung từ nguồn. Cả hai bộ benchmark đã qua cổng; hiện vẫn chỉ nối fixture, chưa thay chatbot trên cổng 5174 hoặc nghiệm thu toàn bộ M0/M4. Bước tiếp theo là M1 theo [kế hoạch](docs/IMPLEMENTATION_PLAN.md).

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

Gửi câu đầu hoặc bấm **Bắt đầu trò chuyện**; ứng dụng tự tạo hội thoại theo cấu hình backend. Giao diện không còn hộp chọn model, nút thử luồng mẫu, thẻ điền đơn mẫu hoặc hướng dẫn cấu hình model. Chính sách và nguồn đối chiếu vẫn mở được trong khung thông tin.

Cấu hình mặc định là Cloudflare, chỉ quản lý ở backend. Thiếu cấu hình hoặc provider lỗi sẽ trả lỗi rõ ràng, không tự chuyển sang câu trả lời mẫu. Hội thoại demo/Ollama đã lưu vẫn giữ provider và có nhãn riêng; tạo hội thoại mới để dùng trợ lý hiện tại. Adapter cũ và benchmark được giữ phục vụ kiểm thử/đối chiếu khi sang M1. Xem [MODEL_SETUP.md](docs/MODEL_SETUP.md).

## Thử toàn bộ luồng trong vài phút

1. Đảm bảo backend đã cấu hình Cloudflare, mở app và hỏi “Chính sách đổi trả thế nào?”. Mở nguồn bên dưới câu trả lời để đọc dữ liệu tool đã dùng.
2. Hỏi “Kiểm tra đơn MAY-1001, email linh@example.com.”. Kết quả mẫu là **Đang giao hàng**, tổng **289.000đ**. Thiếu email phải hỏi lại; email sai phải trả chưa tìm được thông tin khớp.
3. Đánh giá câu trả lời, đổi tên hội thoại, tải lại trang và mở lịch sử. Dữ liệu được lưu vào SQLite, không chỉ trong bộ nhớ frontend.
4. Chọn **Nhờ nhân viên hỗ trợ**: app lưu ticket local và tạm dừng bot; chọn **Quay lại chatbot** để tiếp tục.

Thông tin mẫu còn lại là `MAY-1002`, `nam@example.com`. Đây là fixture công khai của repo, không phải thông tin khách hàng thật.

## Kiến trúc và cách đọc

| Thư mục | Việc chính |
| --- | --- |
| `backend/src/support_chat/api` | Route HTTP, phiên trình duyệt, chuẩn hóa request metadata |
| `backend/src/support_chat/domain` | Schema, giá trị trao đổi và lỗi nghiệp vụ |
| `backend/src/support_chat/services` | Điều phối chat và công cụ nghiệp vụ |
| `backend/src/support_chat/repositories` | ORM, truy vấn, transaction và lưu lượt trả lời |
| `backend/src/support_chat/providers` | Client HTTP Cloudflare, provider điều phối tool, prompt chung, adapter Ollama cũ và demo |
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

Repo có session scope, migration, idempotency và ranh giới transaction để học cấu trúc ứng dụng nghiêm túc. Phiên trình duyệt ẩn danh chưa thay thế đăng nhập khách hàng; tra đơn bằng email chưa phải xác thực quyền xem đơn thực tế. Đây là ứng dụng local một cửa hàng, chưa là dịch vụ đa tenant hoặc hệ thống tổng đài production.
