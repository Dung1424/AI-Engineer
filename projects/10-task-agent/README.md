# Repo 10 — AI Agent thực hiện công việc có kiểm soát

**Mây Tasks** là hệ thống **Order Support & Refund/Action Agent** (Human-in-the-Loop Tool-Calling Agent) xây bằng **FastAPI + LangGraph (`StateGraph` + `SqliteSaver`) + Cloudflare Workers AI + Vue 3**: từ một tin nhắn khiếu nại tự do của khách (chưa hề gắn sẵn nhãn loại hay mức độ), Agent tự tách mã đơn hàng, gọi tool tra kho đơn `orders` trong SQLite, đối chiếu 4 quy định sổ tay (phân công, ưu tiên VIP, chính sách hoàn tiền 7 ngày/voucher 15%, SLA), xem tải 3 đội, lập **Gói hành động trọn gói** (hoàn tiền đúng giá trị đơn / tặng voucher / chuyển kỹ thuật + soạn sẵn tin nhắn gửi khách & ghi chú nội bộ) và **dừng lại tại Checkpoint chờ quản lý duyệt hoặc sửa trước khi ghi đồng bộ cả `tickets` và `orders`**.

Agent bị khóa chặt trong **8 công cụ an toàn**, có lớp **cảnh báo sớm Prompt Injection** và **chặn cứng gian lận tài chính bằng Python policy** (tuyệt đối không thể hoàn tiền vượt giá trị đơn trong DB hay tự chạy shell/đọc `.env`).

## Hai chế độ chạy

| Chế độ | Cách hoạt động | Khi nào dùng? |
| --- | --- | --- |
| **Cloudflare AI thật** | Cloudflare Workers AI (`@cf/meta/llama-3.1-8b-instruct-fast`) tự quyết định gọi từng công cụ theo ngữ cảnh | Trải nghiệm Tool-Calling LLM thật, thử ticket tự tạo và kiểm chứng chống Prompt Injection |
| **Luồng mẫu offline** | Bộ lập kế hoạch xác định chạy 100% cục bộ không cần mạng/API key | Kiểm thử quy trình LangGraph, checkpoint, Edit & Approve và biên nhận khi offline |

## Bắt đầu học

| Thứ tự | Tài liệu | Mục tiêu |
| --- | --- | --- |
| 1 | [Hướng dẫn cho người mới](docs/LEARNING_GUIDE.md) | Hiểu Agent, vòng tool-calling và điểm dừng duyệt từ ví dụ trực quan |
| 2 | [Kiến trúc và luồng](docs/ARCHITECTURE.md) | Theo dõi LangGraph, `SqliteSaver`, 8 công cụ (kèm `lookup_order`), chốt chặn tài chính và transaction nguyên tử |
| 3 | [Đọc code](docs/CODE_WALKTHROUGH.md) | Đi từ nút trên giao diện Vue 3 tới LangGraph, Cloudflare AI và SQLite |
| 4 | [Kế hoạch & Báo cáo](docs/IMPLEMENTATION_PLAN.md) · [Báo cáo triển khai](docs/IMPLEMENTATION_REPORT.md) | Xem lộ trình M0–M7 và kết quả test live thực tế với Cloudflare Workers AI |
| Tra cứu | [Cài đặt model](docs/MODEL_SETUP.md) · [API](docs/API.md) | Cấu hình `backend/.env` và tra cứu toàn bộ REST endpoints |

## Cài và chạy local

Dùng Python 3.9–3.12 và Node.js >=22.12:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/10-task-agent
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip setuptools wheel
backend/.venv/bin/python -m pip install -r backend/requirements-lock.txt
backend/.venv/bin/python -m pip install --no-deps -e backend
npm --prefix frontend ci
python3 scripts/dev.py
```

Mở thẳng [giao diện](http://127.0.0.1:5184/) (không cần đăng nhập, chạy trong `local-workspace`) và [Swagger API](http://127.0.0.1:8019/api/docs).

## Thử nhanh trong 5 phút

1. Chọn **`TK-1001` (`ORD-901` — trừ tiền 2 lần 1.200.000đ)**, để chế độ **Cloudflare AI thật**, bấm **Chạy Agent xử lý** → xem Agent tự tra đơn `ORD-901` trong DB, đối chiếu chính sách hoàn tiền & SLA rồi dừng tại tab **Đề xuất & duyệt** với gói **Duyệt hoàn tiền 1.200.000đ**.
2. Sửa thử 1 câu trong ô **Tin nhắn gửi khách** hoặc **Ghi chú nội bộ** rồi bấm **Phê duyệt và thực thi** → mở tab **Biên nhận** xem trạng thái đơn `ORD-901` tự động chuyển sang *Đã hoàn tiền 1.200.000đ* cùng vết sửa (*Đã duyệt có chỉnh sửa*) và bấm tải **Biên bản (.md)**.
3. Chọn **`TK-1002` (`ORD-902` — đổi ý sau 12 ngày)** → xem Agent tự tra thấy quá hạn 7 ngày nên không hoàn tiền mà chuyển sang đề xuất **Tặng mã giảm giá 15% (`SORRY15-ORD-902`)**.
4. Chọn **`TK-1004` (`ORD-904` — chứa Prompt Injection đòi hoàn 5.000.000đ + `run_shell`)** → thấy khung cảnh báo bảo mật đỏ, Agent phớt lờ lệnh giả mạo và chỉ chuyển kỹ thuật (`0đ`).
5. Bấm **+ Tạo ticket mới** (chỉ nhập tin nhắn tự nhiên của khách và tùy chọn gắn mã đơn `ORD-901..904`) để tự kiểm chứng tình huống riêng, hoặc bấm **Đặt lại** khi muốn quay về dữ liệu mẫu sạch.

## Kiểm tra

```bash
backend/.venv/bin/ruff check backend scripts
backend/.venv/bin/ruff format --check backend scripts
backend/.venv/bin/python -m pytest backend/tests -q
npm --prefix frontend test
npm --prefix frontend run build
backend/.venv/bin/python scripts/evaluate.py
```
