# Môi trường và phạm vi đã kiểm

Kiểm ngày **08/12/2026** trên **macOS arm64, Python 3.9.6, Node 26.0.0, npm 11.12.1**. Backend đã cài editable vào `backend/.venv`; frontend có dependencies và lockfile. Hai server chạy từ `python3 scripts/dev.py` trên cổng **8011/5175**.

## Phiên bản thực tế

| Backend | Phiên bản |
| --- | --- |
| FastAPI | 0.128.8 |
| SQLAlchemy | 2.0.59 |
| Alembic | 1.16.5 |
| Pydantic / pydantic-settings | 2.13.5 / 2.11.0 |
| HTTPX / Uvicorn | 0.28.1 / 0.39.0 |
| NumPy / SciPy | 2.0.2 / 1.13.1 |
| scikit-learn | 1.6.1 |
| pypdf | 6.21.4 |
| python-multipart | 0.0.20 |
| pytest / Ruff | 8.4.2 / 0.17.6 |

| Frontend | Phiên bản |
| --- | --- |
| Vue | 3.5.47 |
| Vite | 7.3.8 |
| TypeScript | 5.9.3 |
| Vitest | 4.1.12 |
| @vue/test-utils | 2.6.0 |

[pyproject.toml](../backend/pyproject.toml) là dependency contract. [requirements-verified-py39.txt](../backend/requirements-verified-py39.txt) ghi snapshot môi trường backend đã chạy, cài từ thư mục backend trong venv mới bằng `python -m pip install -r requirements-verified-py39.txt`. Snapshot không bảo đảm mọi wheel chạy được trên OS/Python khác. Frontend dùng `npm ci` để cài theo [package-lock.json](../frontend/package-lock.json).

## Kiểm tra tự động

| Kiểm tra | Kết quả |
| --- | --- |
| pytest backend | **40 passed** |
| Vitest frontend | **13 passed** |
| Ruff check và format | Đạt |
| TypeScript và Vite build | Đạt |
| pip check | Không có dependency hỏng |
| Migration → ORM | Không có sai khác schema trong bài kiểm |
| Script dev | Khởi động hai server, Ctrl+C dừng các process của script, khởi động lại và health check đạt |
| Đánh giá baseline | 10 câu test; Recall@3 1.00, quyết định trả lời/từ chối 0.70 |

Backend kiểm file/encoding/PDF, chunk offset, trùng nội dung, giới hạn, scope phiên, body/Origin, index thiếu/stale, publish cạnh tranh, recipe/dimension, bộ lọc nguồn, context budget, citation ngoài context, schema provider, idempotency/retry/lease và dữ liệu đổi/xóa giữa lúc sinh. Semantic adapter được kiểm bằng model giả lập và bundle fixture; Ollama được kiểm bằng HTTPX MockTransport. Đây là kiểm giao ước adapter, chưa phải chạy model neural/LLM thật.

Frontend kiểm phản hồi muộn, chọn tập tài liệu, mở lịch sử, retry giữ request ID, chống gửi trùng, thao tác bàn phím, citation/escape HTML và tô sáng đúng nguồn khi trước quote có emoji. Vị trí ký tự Python được chuyển đúng sang Unicode code point khi cắt text JavaScript. Vitest chạy trong DOM giả lập; kiểm trình duyệt bên dưới bổ sung phần tương tác và bố cục.

## Đã thao tác trên trình duyệt

Đã nạp tám tài liệu, build TF-IDF, hỏi giờ thứ Bảy, mở nguồn và kiểm đoạn tô sáng, upload lại file trùng không tăng revision, tải lại trang và mở câu hỏi trong lịch sử. Desktop **1440×900** và mobile **390×844** không tràn ngang; ô nhập nằm trong viewport. Việc xóa/chỉ mục stale và cạnh tranh được kiểm trên database tạm trong pytest.

## Chưa kiểm và giới hạn

Chưa cài/tải Sentence Transformers E5 và chưa cấu hình/chạy Ollama thật. Không có số liệu chất lượng hay hiệu năng cho hai model đó. Chưa kiểm PDF đa dạng từ người dùng, OCR, tài liệu bảng nhiều cột, tải đồng thời lớn hoặc xác thực người dùng thực tế. Phần **TF-IDF + trích đoạn** đã chạy end to end; các lỗi answerability còn lại được ghi rõ trong [EVALUATION.md](EVALUATION.md).
