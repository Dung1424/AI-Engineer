# Mây Support — Chatbot chăm sóc khách hàng

Ứng dụng local gồm **Vue 3 + TypeScript**, **FastAPI**, **SQLAlchemy/SQLite**, migration **Alembic** và adapter **Ollama**. Đây là repo thực hành đầu tiên sau sáu chặng nền tảng, tổ chức thành các lớp có trách nhiệm rõ ràng.

Chatbot giúp khách hàng hỏi chính sách, tra đơn bằng mã + email, xem lịch sử và tạo yêu cầu nhân viên hỗ trợ. Dữ liệu là cửa hàng **Mây Store giả lập**. Yêu cầu hỗ trợ chỉ được lưu vào database local, không gửi email hoặc nhắn tới người khác.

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

## Chọn chế độ rõ ràng

| Chế độ | Thực sự chạy gì? | Khi nào dùng? |
| --- | --- | --- |
| **Model local qua Ollama** | LLM thật đề xuất tool; app kiểm và thực thi | Đã cài Ollama, tải model có tool calling và cấu hình tên model |
| **Thử luồng mẫu** | Kịch bản cố định đi qua cùng tool/service/database | Thử chức năng khi chưa có model; không được coi là đánh giá LLM |

Mặc định cấu hình là Ollama. Thiếu model hoặc provider lỗi sẽ trả lỗi rõ ràng, **không tự chuyển sang câu trả lời mẫu**. Mỗi hội thoại cố định một chế độ; tạo hội thoại mới để đổi chế độ. Xem [MODEL_SETUP.md](docs/MODEL_SETUP.md).

## Thử toàn bộ luồng trong vài phút

1. Chọn **Thử luồng mẫu trước**, tạo hội thoại và hỏi “Chính sách đổi trả thế nào?”. Mở nguồn bên dưới câu trả lời để đọc dữ liệu tool đã dùng.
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
| `backend/src/support_chat/providers` | Hợp đồng provider, Ollama và kịch bản demo |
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
