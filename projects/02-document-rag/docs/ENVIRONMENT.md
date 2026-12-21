# Môi trường

Python >=3.9,<3.14; Node phù hợp Vite 7 (Node 20.19+ hoặc 22.12+). Vue 3, FastAPI, SQLAlchemy 2, Alembic, NumPy, scikit-learn 1.6.1 (adapter đối chứng), pypdf và httpx.

Backend cần cài `-e '.[dev]'` trong `.venv`, frontend `npm ci`. Không cần tải model vào máy khi dùng Cloudflare. Mạng được backend gọi; tránh cấu hình model URL qua request.

Port repo 2: API 8011, UI 5175. Chạy `python3 scripts/dev.py` tại repo 2 để chạy cả hai server; script không tự kill process khác.

Runtime SQLite/backup/model bundle/log và `.env` không đưa vào Git. DB mặc định `backend/runtime/rag.sqlite3` dùng chung một workspace cục bộ `local-workspace`. Dữ liệu có trước migration 0002 được giữ và sao lưu trước khi nâng schema.

Ứng dụng mặc định phục vụ HTTP local với allowlist `RAG_ALLOWED_ORIGINS` và `RAG_ALLOWED_HOSTS` cho `127.0.0.1`/`localhost`.
