# Repo 05 — Mây Search (Tìm kiếm ngữ nghĩa & Visual Search đa tầng)

**Mục tiêu:** xây dựng công cụ **Tìm kiếm ngữ nghĩa & Visual Search chuẩn thực tế (Production-Style Visual & Hybrid Search Studio)**, tách rõ **luồng Offline Enrichment đa tín hiệu** và **luồng Online 3 tầng** kiểu Google Lens / Shopee Visual Search:
- **Luồng Offline (lúc ảnh vào kho):** chống trùng 2 lớp (`SHA-256` + `dHash` 64-bit), trích **bảng màu chủ đạo & HSV Histogram 48 chiều**, tự phát hiện vùng vật thể (**Multi-Region CLIP** — mỗi ảnh lưu 3–4 vector vùng), hỗ trợ **nạp hàng loạt tối đa 20 ảnh/lượt** (giới hạn 200 ảnh) và tùy chọn **AI Auto-Caption + OCR + Auto-Tag** qua Gemini / Cloudflare Vision.
- **Luồng Online 3 tầng (lúc tìm bằng ảnh):**
  1. **Tầng 1 — Google Lens Crop & Multisearch:** kéo thả, dán ảnh trực tiếp (`Ctrl/Cmd + V`) hoặc dán URL ảnh (có SSRF Guard), tự đề xuất khung vật thể và cho **kéo khung crop chọn đúng món**, kết hợp thêm **chữ tinh chỉnh (Multisearch)** với thanh kéo tỉ trọng **Ảnh ↔ Chữ**.
  2. **Tầng 2 — Multi-Path Recall:** truy hồi song song trên **Multi-Region CLIP + Màu HSV + dHash + OCR/Caption BM25**, hỗ trợ lọc cứng theo **Danh mục / Tông màu / Thẻ**, hiển thị phân rã điểm từng nhánh và vòng lặp phản hồi **👍 Đúng / 👎 Lệch (Hard Positive / Hard Negative)**.
  3. **Tầng 3 — VLM Re-rank & Giải thích (tùy chọn):** đưa top ứng viên qua Vision LLM chấm lại thứ hạng và giải thích trực tiếp bằng tiếng Việt, kèm **Live Pipeline Trace** đo thời gian (ms) từng tầng.

Ví dụ:
- Chọn **Tìm bằng ảnh (Lens)**, bấm 1 ảnh mẫu (vd: *Giày sneaker cổ cao đỏ đen* hoặc *Góc làm việc laptop*) rồi **kéo khung crop chọn riêng từng vật thể**, hoặc gõ thêm chữ **`màu đen tối giản`** (Multisearch) → hệ thống trả kết quả đa tín hiệu kèm **Pipeline Trace 3 tầng**.
- Bấm công tắc **Bật Tầng 3 · AI Vision Re-rank** để Vision LLM nhìn trực tiếp ảnh truy vấn & top ứng viên, chấm lại và giải thích lý do giống/khác.
- Ở chế độ **Tất cả** hoặc **Văn bản**, gõ **“Mua rồi có trả lại được không?”** hoặc **`EXAKTA`** (chữ OCR trên máy ảnh cổ) → Hybrid BM25 + MiniLM/CLIP xếp hạng top-1 trong **~18–80 ms**.

## 1. Học được gì từ repo này?

| Bạn thực hiện | Điều cần hiểu |
| --- | --- |
| Mở app và quản lý thư viện | Kho làm việc cục bộ `local-workspace` dùng chung toàn quyền, kiểm `Origin`, giới hạn body (64 KiB JSON / 5 MiB ảnh) và chuẩn hóa ảnh xóa EXIF |
| Thêm ghi chú hoặc ảnh có thẻ (Tags) | **Incremental Auto-Indexing**: thêm/xóa 1 tài nguyên tự cập nhật vector tăng dần, không làm gián đoạn tìm kiếm |
| Gõ câu tìm tiếng Việt hoặc mã kỹ thuật | **Hybrid Search (BM25 + Dense RRF)**: kết hợp hiểu ngữ nghĩa (MiniLM 384d) và khớp từ khóa/mã chính xác, kèm lọc độ liên quan tự động (`Adaptive Relevance Cutoff`) |
| Tìm ảnh bằng tiếng Việt | **Query Translation**: cầu nối tiếng Việt → tiếng Anh (Cloudflare LLM + LRU cache + từ điển dự phòng) cho không gian OpenCLIP 512d |
| Kéo thả ảnh để tìm (Visual Search) | Encode ảnh truy vấn tức thì trong bộ nhớ (`POST /api/search/by-image`), không làm rác thư viện |
| Kiểm tra độ trễ trong Chi tiết kỹ thuật | **Warm Persistent Worker**: giữ model nóng trong tiến trình riêng giúp độ trễ giảm từ ~8–12 giây xuống **~16 ms (văn bản)** và **~30–45 ms (ảnh)** |
| Chạy đánh giá IR (`evaluate.py`) | Đo chuẩn Retrieval với **Recall@1, Recall@3, MRR@5, nDCG@5** và so sánh trực tiếp Dense-only vs Hybrid RRF |

Đọc [Bản chất embedding và tìm kiếm](docs/LEARNING_GUIDE.md) trước khi đi sâu vào code. Nếu đã hiểu ý tưởng, đọc [Kiến trúc](docs/ARCHITECTURE.md), [Kế hoạch triển khai](docs/IMPLEMENTATION_PLAN.md) và [Báo cáo hiện tại](docs/IMPLEMENTATION_REPORT.md).

## 2. Chạy trên máy

Đã kiểm trên macOS arm64, Python **3.9.6**, Node **22+**, CPU. Mỗi repo có `.venv`, database SQLite và cổng riêng.

### Bước A — Backend và model

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/05-semantic-search/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements-lock.txt
python -m pip install -e '.[dev]' --no-deps
semantic-search prepare-models
```

Hai bộ model chiếm khoảng **1 GiB** (MiniLM ~470 MB + OpenCLIP ~605 MB). Chỉ lệnh `prepare-models` cần tải mạng; lúc tìm kiếm văn bản/ảnh chạy hoàn toàn local. Xem thêm [Cách tải, xác minh và khắc phục lỗi model](docs/MODEL_SETUP.md).

Nếu muốn bật dịch truy vấn tiếng Việt → tiếng Anh bằng Cloudflare Workers AI (`@cf/meta/llama-3.1-8b-instruct-fast`), sao chép `backend/.env.example` sang `backend/.env` và điền `SEARCH_CLOUDFLARE_ACCOUNT_ID` cùng `SEARCH_CLOUDFLARE_API_TOKEN`. Nếu bỏ trống, hệ thống tự dùng từ điển dịch dự phòng ngoại tuyến.

### Bước B — Frontend

```bash
cd ../frontend
npm ci
```

### Bước C — Mở ứng dụng

```bash
cd ..
python3 scripts/dev.py
```

- Giao diện: **http://127.0.0.1:5179/**
- API & Swagger: **http://127.0.0.1:8014/api/docs**
- Dừng: `Ctrl+C` trong terminal chạy script.

Script tự áp dụng migration (có sao lưu SQLite tự động) trước khi chạy. Có thể đổi cổng khi cần:

```bash
python3 scripts/dev.py --api-port 8114 --web-port 5279
```

## 3. Thử một vòng trong 5 phút

1. Mở **http://127.0.0.1:5179/** — ứng dụng vào thẳng không gian làm việc toàn quyền (`local-workspace`).
2. Nếu kho chưa có dữ liệu, bấm **Nạp bộ dữ liệu mẫu** (8 ghi chú tiếng Việt có thẻ Tags + 4 ảnh mẫu) — hệ thống **tự động lập chỉ mục tăng dần ngay lập tức**, sẵn sàng tìm kiếm mà không cần bấm nút lập chỉ mục thủ công.
3. Ở chế độ **Tất cả** hoặc **Văn bản**, gõ **`Mua rồi có trả lại được không?`** hoặc **`python3 -m venv .venv`** → xem kết quả top-1 trả về trong **~16 ms**, có từ khóa khớp được đánh dấu và mở được toàn văn nguồn.
4. Chọn **Tìm ảnh**, gõ tiếng Việt **`bông hoa màu hồng trong vườn`** hoặc **`phi hành gia mặc đồ màu cam`** → xem hệ thống tự dịch sang câu mô tả CLIP và trả đúng ảnh top-1.
5. Chọn **Tìm bằng ảnh**, kéo thả một ảnh từ máy (hoặc bấm **Tìm ảnh tương tự** trong chi tiết ảnh) → đối chiếu trực tiếp không làm rác kho.
6. Bấm lọc theo **Thẻ (Tags)** như `#chính sách`, `#python` hoặc mở **Chi tiết kỹ thuật** cuối kết quả để xem chiến lược (`hybrid_rrf`), số vector và độ trễ thực tế.

## 4. Công nghệ và kiến trúc

| Phần | Triển khai |
| --- | --- |
| Văn bản (Dense) | Sentence Transformers, multilingual MiniLM L12 v2, 384 chiều |
| Văn bản (Lexical) | BM25 tối ưu tiếng Việt (bỏ dấu, stopwords, trọng số tiêu đề + tags) kết hợp **Reciprocal Rank Fusion (RRF)** |
| Ảnh & mô tả ảnh | OpenCLIP ViT-B/32 OpenAI (QuickGELU), 512 chiều |
| Cầu nối tiếng Việt → CLIP | Cloudflare `@cf/meta/llama-3.1-8b-instruct-fast` + LRU cache + từ điển dự phòng ngoại tuyến |
| Model Runtime | **Warm Persistent Worker** (tiến trình riêng giao tiếp JSONL, timeout, auto-respawn) + vectorized NumPy `matrix @ q_vec` |
| Backend | FastAPI → service → provider/repository; Pydantic, SQLAlchemy, Alembic (`0002`), workspace cục bộ `local-workspace` |
| Frontend | Vue 3, TypeScript, Vite; Search Workstation tối giản vào thẳng kho làm việc toàn quyền |
| Lưu trữ | SQLite WAL: `collections`, `assets` (`tags_json`), `embeddings` |

## 5. Kiểm tra và đánh giá

Từ thư mục repo:

```bash
backend/.venv/bin/pytest backend/tests -q
backend/.venv/bin/ruff check backend/src backend/tests backend/migrations scripts
backend/.venv/bin/ruff format --check backend/src backend/tests backend/migrations scripts
cd frontend && npm test -- --run && npm run build
```

Chạy bộ đánh giá IR thực tế (Dense-only vs Hybrid RRF, tìm ảnh Anh + Việt, Visual Upload, đo tốc độ Warm Worker):

```bash
backend/.venv/bin/python scripts/evaluate.py
```

Kiểm tra giữ nguyên phần cuối văn bản dài khi chia đoạn:

```bash
backend/.venv/bin/python scripts/check_chunking.py
```

Xem chi tiết kết quả đo thực tế (`Recall@1`, `Recall@3`, `MRR@5`, `nDCG@5`, độ trễ trung bình `15.9 ms`) tại [Đánh giá và giới hạn](docs/EVALUATION.md).

## 6. Giới hạn của bản local

Nhận tối đa **40 văn bản** (mỗi văn bản 4.000 ký tự), **24 ảnh** (tối đa 5 MiB / 20 MP), tối đa **256 đoạn văn bản** khi lập chỉ mục. Ảnh tĩnh được chuẩn hóa JPEG cạnh tối đa 1.280px và xóa EXIF trước khi lưu.

Tìm kiếm duyệt vector chính xác (exact NumPy matrix multiplication), phù hợp kho nhỏ–trung bình; khi vượt hàng trăm nghìn vector cần chuyển sang chỉ mục ANN (như HNSW/pgvector/Qdrant) và đánh giá lại Recall@k. Một API worker dùng chung một Warm Persistent Worker cục bộ.
