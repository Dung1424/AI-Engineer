# Kiến trúc và luồng xử lý — Mây Search

## 1. Các lớp và trách nhiệm

```mermaid
flowchart TD
  UI["Vue Search Workstation (4 chế độ, vào thẳng kho local)"] --> API["FastAPI: RequestMiddleware & Routes"]
  API --> Service["SearchService: Hybrid, Multimodal, Auto-Index"]
  Service --> Translator["QueryTranslator (Cloudflare LLM + Offline Fallback)"]
  Service --> Encoder["LocalEncoder (Warm Persistent Worker JSONL)"]
  Service --> Rank["Domain Ranking (NumPy Dense + BM25 + RRF)"]
  Service --> Repo["CatalogRepository (local-workspace + Incremental Index)"]
  Encoder --> Models["MiniLM 384d & OpenCLIP 512d (Local Verified)"]
  Repo --> DB["SQLite WAL: collections, assets, embeddings"]
```

| Lớp | File chính | Chịu trách nhiệm |
| --- | --- | --- |
| Cấu hình / composition | `config.py`, `main.py`, `cli.py` | Đọc settings, kiểm `migration_head()` động, ghép dependency, đóng Warm Worker khi shutdown |
| Biên HTTP | `api/middleware.py`, `api/routes.py` | Gắn workspace cục bộ `local-workspace`, kiểm `Origin`, giới hạn body (64 KiB JSON / 5 MiB upload), gắn `X-Request-ID`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff` |
| Điều phối tìm kiếm | `services/search.py` | Tự động lập chỉ mục tăng dần (Incremental Auto-Indexing), tìm hợp nhất (`all`), Hybrid RRF, Adaptive Relevance Cutoff, dịch truy vấn CLIP, tìm bằng ảnh upload |
| Quy tắc xếp hạng thuần | `domain/schemas.py`, `domain/ranking.py` | Kiểm vector, nhân ma trận NumPy `matrix @ q_vec`, BM25 tiếng Việt (bỏ dấu, stopwords), **RRF Fusion**, lọc Tags, `matched_terms` |
| Tích hợp model & dịch | `providers/encoder.py`, `providers/worker.py`, `providers/bundles.py`, `providers/translator.py` | Warm Persistent Worker (`--serve` JSONL) giữ model nóng trong RAM, auto-respawn + timeout, cầu nối tiếng Việt → tiếng Anh cho CLIP |
| Lưu trữ | `repositories/catalog.py`, `repositories/models.py` | Quản lý kho `local-workspace`, chống trùng hash, `tags_json`, `upsert_asset_vectors` tăng dần, `replace_index` nguyên tử |
| Giao diện | `composables/useSearch.ts`, `services/api.ts`, `ResultList.vue`, `AssetDialog.vue`, `App.vue` | Search Workstation tối giản toàn quyền, kéo-thả ảnh truy vấn, lọc thẻ, highlight từ khóa an toàn (`<mark>`, không dùng `v-html`) |

Đường dẫn Python trong bảng tính từ `backend/src/semantic_search/`. Routes không chứa thuật toán xếp hạng; worker không truy cập database; repository không khởi tạo model. `create_app(settings, encoder, translator)` cho phép thay thế cả encoder và translator khi kiểm thử tự động.

## 2. Hai không gian vector và cầu nối đa phương thức

```mermaid
flowchart TB
  Note["Văn bản + Tags"] --> Chunk["Chia đoạn theo token (chồng 24 token)"]
  Chunk --> Text["MiniLM đa ngôn ngữ (384d)"]
  Note --> BM25["BM25 tiếng Việt (bỏ dấu + stopwords)"]
  Question["Câu tìm tiếng Việt / mã kỹ thuật"] --> Text
  Question --> BM25
  Text --> RRF["Hybrid RRF Fusion"]
  BM25 --> RRF

  Photo["Ảnh JPEG chuẩn hóa"] --> Vision["OpenCLIP nhánh ảnh (512d)"]
  ViDesc["Mô tả ảnh tiếng Việt"] --> Trans["QueryTranslator (Cloudflare + Fallback)"]
  Trans --> Lang["OpenCLIP nhánh văn bản (512d)"]
  Upload["Ảnh kéo-thả truy vấn"] --> Vision
  Vision --> ImgSpace["Không gian OpenCLIP 512d + BM25 tiêu đề/tags"]
  Lang --> ImgSpace
```

- **Tách biệt không gian:** Không trộn vector MiniLM (384 chiều) với OpenCLIP (512 chiều). Ở chế độ **Tất cả (`mode="all"`)**, hệ thống chạy song song truy xuất văn bản và ảnh trên hai không gian độc lập, chuẩn hóa điểm tương đối rồi hợp nhất top-k.
- **Chuẩn hóa L2:** Mọi vector văn bản và ảnh đều được chuẩn hóa L2, giúp phép tích vô hướng ma trận `matrix @ q_vec` bằng chính xác cosine similarity với độ phức tạp cực thấp.
- **Cầu nối tiếng Việt cho CLIP:** Khi truy vấn mô tả ảnh có dấu hoặc từ khóa tiếng Việt, `QueryTranslator` dịch ngắn gọn sang câu mô tả thị giác tiếng Anh (có LRU cache trong RAM và từ điển dự phòng khi offline/thiếu khóa Cloudflare), đồng thời kết hợp BM25 trên tiêu đề & thẻ tiếng Việt của ảnh.

## 3. Warm Persistent Worker (Loại bỏ độ trễ cold-start)

Ở kiến trúc cơ bản, mỗi lượt tìm tạo một tiến trình Python mới và nạp lại PyTorch + trọng số (~8–12 giây). Phiên bản nâng cấp giữ tiến trình cô lập **Warm Persistent Worker** (`providers/worker.py --serve`):

1. `LocalEncoder` khởi chạy một tiến trình worker riêng bằng Python của `.venv`, giao tiếp qua stdin/stdout định dạng **JSONL** (redirect `sys.stdout = sys.stderr` trong worker để log của thư viện không bao giờ làm hỏng khung JSON).
2. Model MiniLM và OpenCLIP được cache trong RAM của worker (`_MODEL_CACHE`), phục vụ các lượt truy vấn sau trong **~15–18 ms (văn bản)** và **~26–45 ms (ảnh)**.
3. Dùng `select.select` theo `worker_timeout_seconds`; nếu worker bị treo hoặc gặp lỗi bất ngờ, `LocalEncoder` tự động hủy tiến trình lỗi và khởi tạo lại sạch ở lượt tiếp theo.
4. Khi server FastAPI tắt (`lifespan`), `encoder.close()` đóng tiến trình worker gọn gàng, không để lại tiến trình mồ côi.

## 4. Incremental Auto-Indexing & Full Rebuild nguyên tử

- **Thêm tài nguyên (`POST /api/assets/text`, `POST /api/images/upload`, `POST /api/seed`):**
  1. Lưu tài nguyên (văn bản hoặc JPEG đã làm sạch EXIF) kèm `tags_json` trong transaction ngắn, tăng `revision`.
  2. Khi `auto_index_on_write=True` và model sẵn sàng, service lập tức mã hóa **duy nhất tài nguyên vừa thêm** qua Warm Worker ngoài transaction SQLite.
  3. Gọi `CatalogRepository.upsert_asset_vectors()` để chèn vector mới và đồng bộ `indexed_revision = revision` nguyên tử — **không gây gián đoạn tìm kiếm (`409 index_stale`)**.
- **Xóa tài nguyên (`DELETE /api/assets/{id}`):** Xóa asset (FK cascade xóa vector của asset đó) và giữ nguyên trạng thái đồng bộ nếu chỉ mục đang sạch (`keep_indexed=True`).
- **Lập lại toàn bộ chỉ mục (`POST /api/index/{kind}`):** Vẫn giữ nguyên cơ chế chụp snapshot → inference ngoài transaction → kiểm revision `BEGIN IMMEDIATE` → thay toàn bộ vector nguyên tử khi đổi model hoặc cần đồng bộ lại.

## 5. Tìm kiếm Hybrid RRF, Adaptive Relevance Cutoff & Visual Upload

1. **Văn bản (`mode="text"`):**
   - Chiến lược mặc định `hybrid`: chạy đồng thời Dense cosine (vectorized NumPy) và BM25 tiếng Việt (hỗ trợ bỏ dấu, stopwords, trọng số tiêu đề và thẻ `tags`), sau đó hợp nhất thứ hạng bằng **Reciprocal Rank Fusion** ($\text{RRF} = \sum \frac{w_i}{k + \text{rank}_i}$).
   - Áp dụng **Adaptive Relevance Cutoff** mặc định theo từng không gian (`text ≥ 0.32`, `description ≥ 0.255`, `visual/similar ≥ 0.72`) để loại sạch kết quả lạc đề; người dùng có thể chủ động tắt lọc (`min_score = -1`) khi cần xem mọi ứng viên.
   - Trả kèm `matched_terms` để UI đánh dấu từ khóa an toàn bằng thẻ `<mark>` (tuyệt đối không dùng `v-html`).
   - Hỗ trợ lọc theo **Tags** (`tags: ["chính sách"]`) và chuyển đổi chiến lược `hybrid` / `dense` / `lexical` để học viên so sánh trực tiếp.
2. **Tìm bằng ảnh tải lên (`POST /api/search/by-image`):**
   - Kiểm tra dung lượng ≤ 5 MiB, decode + chuẩn hóa JPEG + encode OpenCLIP trực tiếp trong Warm Worker mà **không ghi vào bảng `assets`**.
   - Đối chiếu với toàn bộ vector ảnh trong kho và trả top-k trong ~45–60 ms.

## 6. Schema SQLite (Migration `0002`)

| Bảng | Dữ liệu chính | Ràng buộc |
| --- | --- | --- |
| `collections` | `owner_id` (`local-workspace`), `kind`, `revision`, `indexed_revision`, `fingerprint`, `indexed_at` | Khóa ghép `owner_id + kind` |
| `assets` | `id`, `owner_id`, `kind`, `title`, `body`, `tags_json`, `source_hash`, `image`, `created_at` | Unique `owner_id + kind + source_hash`, check `kind IN ('text', 'image')` |
| `embeddings` | `id`, `asset_id`, `snippet`, `vector` (float32 little-endian) | FK `asset_id` có `ON DELETE CASCADE` |

## 7. Ranh giới an toàn cho ứng dụng local

- **Biên HTTP & dữ liệu đầu vào:** `TrustedHostMiddleware` giới hạn `localhost`/`127.0.0.1`; `RequestMiddleware` kiểm `Origin` cho mọi thao tác ghi, giới hạn body (64 KiB JSON / 5 MiB upload), gắn `X-Request-ID`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`; Pydantic chặn trường lạ (`extra="forbid"`).
- **Kho làm việc cố định:** Toàn bộ API hoạt động trực tiếp trên kho `local-workspace` mà không cần mở khóa qua màn hình tài khoản; `GET /api/health/ready` báo `scope: "local_workspace"`.
- **Chống XSS:** Mọi tiêu đề, thẻ và đoạn trích văn bản đều hiển thị qua nội suy Vue; tính năng đánh dấu từ khóa tách mảng chuỗi thuần thành `<mark>` nên HTML độc hại luôn bị escape an toàn.
