# Kết quả đã kiểm và phạm vi bản local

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

Ollama chưa hoạt động và chưa có model được cấu hình trên máy này. Adapter `/api/chat` đã kiểm bằng HTTPX MockTransport, gồm vòng tool result và lỗi; chưa đánh giá trên LLM thật. Giao diện có nhãn rõ khi đang chạy kịch bản demo, không fallback ngầm.

Chưa có đăng nhập khách hàng/nhân viên, quyền đa tenant, dịch vụ gửi ticket, tải lớn hoặc thẩm định mọi claim của model. Phạm vi phiên ẩn danh và tra đơn fixture phục vụ học local. Xem [ARCHITECTURE.md](ARCHITECTURE.md) và [MODEL_SETUP.md](MODEL_SETUP.md) trước khi mở rộng.
