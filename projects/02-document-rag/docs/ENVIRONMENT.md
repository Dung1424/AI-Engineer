# Môi trường

Python >=3.9,<3.14; Node phù hợp Vite 7 (Node 20.19+ hoặc 22.12+). Vue 3, FastAPI, SQLAlchemy 2, Alembic, NumPy, scikit-learn 1.6.1 (adapter đối chứng), pypdf, Argon2id và httpx.

Backend cần cài -e '.[dev]' trong .venv, frontend npm ci. Không cần tải model vào máy khi dùng Cloudflare. Mạng được backend gọi; tránh cấu hình model URL qua request.

Port repo 2: API 8011, UI 5175. App học riêng 5176. Chạy python3 scripts/dev.py tại repo 2 để chạy cả hai server; script không tự kill process khác.

Runtime SQLite/backup/model bundle/log và .env không đưa vào Git. DB mặc định backend/runtime/rag.sqlite3. Dữ liệu có trước migration 0002 được giữ và sao lưu; kho ẩn danh không tự gán cho người đăng ký.

Cookie Secure=false chỉ dành HTTP local. Dùng HTTPS và bật Secure khi triển khai, đồng thời thay allowlist Origin/TrustedHost, bổ sung vận hành và đánh giá trước dùng thực tế diện rộng.
