# Kết quả đã kiểm và phạm vi bản local

## Môi trường mục tiêu đang chuẩn bị tại M0

Cập nhật 11/12/2026: đã có Python 3.12.16, SQLite 3.54.1 và dependency riêng trong backend/runtime/venv312; snapshot tại backend/requirements-verified-py312.txt. Đã gỡ Qwen/Ollama cài riêng sau các lần thử không đạt. Terminal người dùng đã chạy GLM-4.7-Flash + intent trên API thật, qua cổng ở cả baseline và variations; bằng chứng tại [M0_REPORT.md](M0_REPORT.md).

Môi trường 3.9 và script dev hiện tại vẫn được giữ. Chưa coi M0 hoàn thành, chưa đổi kiến trúc/hành vi sản phẩm theo M1–M5. Phần bên dưới là baseline đã kiểm ngày 08/12, để đối chiếu khi chuyển môi trường.

## Kiểm bộ benchmark Cloudflare — 11/12/2026

Backend có **134 test đạt, 1 xfail nghiêm ngặt đã có cho lỗi trả lời không nguồn của adapter cũ (M4)**. Có 42 ca mới cho workflow intent: nguồn hiện hành, thiếu/nhiều/mã sai, mã trong email, căn cứ bịa, schema không cho điền tham số nghiệp vụ, ngân sách, thiếu/thừa ý, số request một lần, suite biến thể và CLI báo cáo. Hash/ngưỡng baseline hai pha được kiểm giữ nguyên. App học trước đó có **111 test đạt**, build đạt; lần cập nhật này bổ sung hướng dẫn và liên kết intent.

Các thử nghiệm hai pha Llama/GLM trước đó không đạt được giữ làm lịch sử. Kết quả mới GLM + intent: baseline 16/16 lượt, p95 8,187469 giây; variations 31/31 lượt, p95 1,539482 giây. Tổng 47 HTTP request, không sửa JSON hoặc vi phạm công cụ, usage 18.487 token do provider báo; chưa đo chi phí. Đây là cổng khả thi trên fixture, chưa là nghiệm thu quyền hoặc workflow của chatbot sản phẩm.

## Dọn giao diện trước M1 — 11/12/2026

Đã xóa ModeDialog và CSS không dùng; bỏ chọn provider, nút thử mẫu, thông tin kỹ thuật model và danh sách điền đơn mẫu. UI tạo hội thoại theo cấu hình backend, gửi câu đầu trực tiếp; không còn gọi /system để hiển thị model. /store chỉ trả tên/chính sách. Lịch sử demo/Ollama cũ có nhãn, không chuyển provider ngầm. Giữ adapter, fixture và báo cáo benchmark để đối chiếu ở M1.

Kiểm sau khi dọn: backend **134 passed, 1 xfailed** (lỗi cũ đã ghi nhận), frontend chatbot **13 test đạt**, app học **111 test đạt**; Ruff và build frontend đạt.

## Baseline ngày 08/12/2026

Kiểm ngày **08/12/2026**, macOS arm64, Python **3.9.6**, Node **26.0.0**, npm **11.12.1**. Backend đã cài vào `backend/.venv`; frontend đã có dependencies và package-lock. App hiện chạy bằng `python3 scripts/dev.py`, không dựa vào venv tạm để người dùng tiếp tục dùng thử.

## Phiên bản thực tế

| Backend | Phiên bản |
| --- | --- |
| fastapi | 0.128.8 |
| SQLAlchemy | 2.0.59 |
| alembic | 1.16.5 |
| pydantic | 2.13.5 |
| pydantic-settings | 2.11.0 |
| httpx | 0.28.1 |
| uvicorn | 0.39.0 |
| pytest | 8.4.2 |
| ruff | 0.17.6 |

| Frontend | Phiên bản |
| --- | --- |
| vue | 3.5.47 |
| vite | 7.3.8 |
| typescript | 5.9.3 |
| vitest | 4.1.12 |
| @vue/test-utils | 2.6.0 |

`requirements-verified-py39.txt` là snapshot backend của môi trường này; `pyproject.toml` là dependency contract. Cài snapshot từ backend trong venv mới khi cần tái tạo Python 3.9. Nó không bảo đảm cùng wheel cho mọi OS/Python. `npm ci` dùng đúng package-lock đã kiểm.

## Đã chạy

| Kiểm tra | Kết quả |
| --- | --- |
| pytest backend | **31 passed** |
| Vitest frontend | **10 passed** |
| Ruff check/format | Đạt |
| TypeScript và Vite build | Đạt, tạo bundle local |
| pip check | Không có dependency hỏng |
| Migration → ORM metadata | Không có sai khác; seed lại vẫn hai đơn mẫu |
| Script dev | Đã khởi động cả hai server, Ctrl+C dừng các process của script, khởi động lại thành công |
| UI desktop 1440×900 | Chat cuộn riêng, ô nhập nằm trong viewport |
| UI màn hẹp 390×844 | Không tràn ngang; ô nhập nằm trong viewport |
| Thao tác trình duyệt | Tạo hội thoại demo, hỏi chính sách, tra đơn, mở nguồn, handoff/resume, đổi tên, đánh giá, reload giữ lịch sử |

Backend kiểm request lặp, key khác payload, retry không nhân đôi tin nhắn, cạnh tranh, stale attempt, scope phiên, schema, body/origin, feedback, migration và lỗi provider. Frontend kiểm response cũ không ghi đè hội thoại mới, gửi ở A không làm lẫn B, chống bấm gửi trùng, retry giữ key, IME, Shift+Enter và escape HTML.

## Model thật và giới hạn

Tại baseline ngày 08/12, Ollama chưa hoạt động và chưa có model được cấu hình trên máy này. Adapter `/api/chat` đã kiểm bằng HTTPX MockTransport, gồm vòng tool result và lỗi; chưa đánh giá trên LLM thật. Giao diện có nhãn rõ khi đang chạy kịch bản demo, không fallback ngầm. Tình trạng Ollama/benchmark mới hơn được ghi ở phần M0 phía trên.

Chưa có đăng nhập khách hàng/nhân viên, quyền đa tenant, dịch vụ gửi ticket, tải lớn hoặc thẩm định mọi claim của model. Phạm vi phiên ẩn danh và tra đơn fixture phục vụ học local. Xem [ARCHITECTURE.md](ARCHITECTURE.md) và [MODEL_SETUP.md](MODEL_SETUP.md) trước khi mở rộng.
