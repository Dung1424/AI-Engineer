# Báo cáo triển khai — Mây Search (Repo 05)

## 1. Tóm tắt hạng mục đã hoàn thành (M1–M5, M7)

1. **Auth & RBAC 3 vai trò (`admin`, `editor`, `viewer`) + Migration `0002_auth_rbac_and_tags`:**
   - Thêm bảng `users`, `auth_sessions` và cột `tags_json` cho `assets`, có tự động sao lưu SQLite trước khi nâng cấp và kiểm `migration_head()` động khi khởi động.
   - Xác thực Argon2id, cookie `HttpOnly`/`SameSite=Strict`, kiểm CSRF bằng `hmac.compare_digest`, cách ly kho theo `workspace_id`, endpoint quản lý thành viên `/api/admin/users` và CLI `semantic-search create-user`.
2. **Warm Persistent Model Worker (`providers/worker.py --serve` + `providers/encoder.py`):**
   - Giữ model MiniLM (384d) và OpenCLIP (512d) nóng trong tiến trình worker cô lập giao tiếp JSONL, chuyển hướng log sang `stderr`, timeout qua `select.select` và tự khởi động lại khi gặp sự cố.
   - Giảm độ trễ truy vấn CPU từ ~8.000–12.000 ms xuống **15.8 ms (văn bản)** và **37.7 ms (ảnh)** (~500 lần nhanh hơn).
3. **Incremental Auto-Indexing (`auto_index_on_write=True`):**
   - Thêm văn bản, tải ảnh hoặc nạp bộ mẫu đều tự mã hóa và gọi `CatalogRepository.upsert_asset_vectors()` nguyên tử, không khóa tìm kiếm (`409 index_stale`); xóa tài nguyên giữ sạch chỉ mục; vẫn giữ full rebuild `POST /api/index/{kind}`.
4. **Hybrid BM25 tiếng Việt + Vectorized NumPy RRF + Lọc Tags & Adaptive Relevance Cutoff:**
   - Nâng cấp `domain/ranking.py` sang phép nhân ma trận NumPy `matrix @ q_vec`, bổ sung BM25 có tách từ/bỏ dấu/stopwords tiếng Việt, khớp trọn từ (chống khớp chuỗi con sai) và hợp nhất **Reciprocal Rank Fusion (RRF)** không cộng điểm ảo khi không khớp từ khóa.
   - Bổ sung **Bộ lọc độ liên quan tự động theo từng không gian (`Adaptive Relevance Cutoff`)**: văn bản `≥ 0.32`, mô tả ảnh `≥ 0.255`, tìm bằng ảnh `≥ 0.72` (từ chối sạch truy vấn/ảnh không liên quan, vẫn có nút bật xem toàn bộ ứng viên khi cần).
5. **Đa phương thức thực tế: Tìm hợp nhất `all`, Dịch tiếng Việt → CLIP & Visual Upload:**
   - Tạo `providers/translator.py` dùng Cloudflare `@cf/meta/llama-3.1-8b-instruct-fast` (kèm proxy/TLS CA bundle, LRU cache và từ điển dự phòng ngoại tuyến) để người dùng tìm ảnh tự nhiên bằng tiếng Việt.
   - Bổ sung `POST /api/search/by-image` cho phép kéo-thả ảnh đối chiếu tức thì bằng OpenCLIP mà **không lưu vào thư viện**, và chế độ `all` tìm đồng thời cả văn bản lẫn ảnh.
6. **Giao diện Search Workstation tối giản (Vue 3):**
   - Tập trung thanh tìm kiếm ở ngay đầu trang với 4 chế độ (`Tất cả`, `Văn bản`, `Tìm ảnh`, `Tìm bằng ảnh`), kéo-thả ảnh truy vấn, lọc thẻ Tags, `AuthPanel` + modal quản lý thành viên, đánh dấu `<mark>` an toàn chống XSS và gập chi tiết kỹ thuật vào `<details>`.

## 2. Kết quả kiểm chứng tự động

| Hạng mục | Lệnh chạy | Kết quả |
| --- | --- | --- |
| Backend unit & integration tests | `backend/.venv/bin/pytest backend/tests -q` | **35/35 passed** (2.26s) |
| Lint & format Python | `backend/.venv/bin/ruff check backend scripts && ruff format --check backend scripts` | **0 lỗi** (39/39 files clean) |
| Frontend unit tests | `cd frontend && npm test -- --run` | **13/13 passed** (4 test files) |
| TypeScript & Vite build | `cd frontend && npm run build` | **Build sạch** (`vue-tsc` + `vite build`) |
| IR Benchmark (model thật) | `backend/.venv/bin/python scripts/evaluate.py` | **Exit 0**: Hybrid RRF vượt Dense-only (`Recall@3=1.00`, `MRR@5=0.917`, `nDCG@5=0.938`, avg **15.9 ms**); Image Anh+Việt+Upload `Recall@1=1.00 (6/6)`, avg **35.0 ms**; Từ chối truy vấn không liên quan **5/5 (100%)** |
| Smoke-test live server | `http://127.0.0.1:5179/` + `http://127.0.0.1:8014/api/health/ready` | **HTTP 200**, login RBAC, auto-index 12 tài nguyên mẫu, dịch live Cloudflare LLM và từ chối sạch truy vấn/ảnh không liên quan (`0 kết quả`) |

## 3. Mục còn mở (M6)

- Xây dựng bộ dữ liệu đánh giá hold-out độc lập trên kho tài liệu/ảnh thực tế quy mô lớn để hiệu chỉnh trọng số RRF, đo p95 dưới tải đồng thời và đánh giá nhu cầu nâng cấp sang Cross-Encoder Reranker hoặc chỉ mục ANN (HNSW/pgvector/Qdrant).
