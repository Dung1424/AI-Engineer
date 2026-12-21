# Kế hoạch Mây Search — Repo 05
Bản chỉnh sau review: 2
Trạng thái: **Bản Search Workstation đa phương thức đã triển khai M0–M5 và M7 (kho local toàn quyền, không qua đăng nhập); M6 đánh giá holdout trên kho tài liệu thực tế còn mở**

## 1. Đích đến của bản đầu tiên
Mây Search là hệ thống **Tìm kiếm ngữ nghĩa & Đa phương thức (Hybrid Semantic & Visual Search Workstation)** dùng chung một kho làm việc cục bộ toàn quyền (`local-workspace`), gồm **Warm Persistent Model Worker** phản hồi ~16–45 ms, **Tự động lập chỉ mục tăng dần (Incremental Auto-Indexing)** không khóa tìm kiếm, **Hybrid BM25 tiếng Việt + Vector RRF**, **Adaptive Relevance Cutoff**, **dịch truy vấn tiếng Việt → tiếng Anh cho OpenCLIP** qua Cloudflare LLM (kèm fallback ngoại tuyến), **tìm hợp nhất Văn bản + Ảnh (`all`)**, **kéo-thả ảnh để tìm trực tiếp** không làm rác kho và giao diện Search Workstation tối giản mở lên dùng ngay.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Kho làm việc cục bộ `local-workspace` mở thẳng toàn quyền, kiểm `Origin`, giới hạn body và chuẩn hóa ảnh xóa EXIF | Multi-tenant doanh nghiệp, SSO (OIDC/SAML) và phân quyền chi tiết từng tài liệu (Document ACL) |
| Warm Persistent Worker (`--serve` JSONL, timeout, auto-respawn) cho MiniLM 384d & OpenCLIP 512d | Tách microservice inference chạy GPU nhiều replica |
| Incremental Auto-Indexing khi thêm/xóa tài nguyên + Full Rebuild nguyên tử | Pipeline đồng bộ CDC/webhook từ Google Drive, Notion, Confluence |
| Hybrid BM25 tiếng Việt + Vectorized NumPy Dense RRF + Adaptive Relevance Cutoff + lọc thẻ Tags + `matched_terms` | Cross-Encoder Reranker và chỉ mục ANN (HNSW/pgvector/Qdrant) cho hàng trăm nghìn vector |
| Tìm hợp nhất (`all`), dịch truy vấn Việt → Anh cho CLIP (Cloudflare + fallback), tìm bằng ảnh upload | Tìm đối tượng con trong ảnh (region/object detection) hoặc OCR văn bản trong ảnh |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Lõi Search Workstation dùng thật | Kho `local-workspace`, Warm Persistent Worker, Incremental Auto-Indexing, Hybrid BM25+RRF, Adaptive Relevance Cutoff, Tags, dịch Việt→CLIP, Visual Upload, chế độ `all`, UI tối giản | ANN/Vector DB quy mô lớn, Reranker và đồng bộ kho ngoài |
| Kiểm chứng & bàn giao | 34 test backend, 12 test frontend, `evaluate.py` IR (Recall/MRR/nDCG + Warm latency + từ chối lạc đề) và bộ tài liệu đồng bộ | Đánh giá holdout trên kho dữ liệu thực tế lớn |

### Một hành trình để nghiệm thu
1. Mở **http://127.0.0.1:5179/** để vào thẳng kho làm việc `local-workspace` với đầy đủ quyền thêm/xóa/tìm/lập chỉ mục.
2. Nạp bộ dữ liệu mẫu (8 ghi chú tiếng Việt có thẻ Tags + 4 ảnh) → hệ thống tự động lập chỉ mục tăng dần ngay lập tức, sẵn sàng tìm kiếm.
3. Ở chế độ **Tất cả** hoặc **Văn bản**, gõ `"Mua rồi có trả lại được không?"` và `"python3 -m venv .venv"` → kiểm tra độ trễ ~16 ms, đánh dấu từ khóa an toàn (`<mark>`) và mở toàn văn nguồn.
4. Chọn **Tìm ảnh**, nhập tiếng Việt `"bông hoa màu hồng trong vườn"` → kiểm tra bước dịch sang mô tả CLIP tiếng Anh và trả đúng ảnh top-1.
5. Chọn **Tìm bằng ảnh**, kéo thả một ảnh từ máy tính → đối chiếu tức thì bằng OpenCLIP mà số lượng ảnh trong thư viện không tăng.
6. Lọc theo thẻ `#chính sách` hoặc gõ truy vấn lạc đề để kiểm tra Adaptive Relevance Cutoff từ chối sạch và nút **Xem tất cả ứng viên** hoạt động đúng.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue Search Workstation"] --> API["API & RequestMiddleware (local-workspace)"]
  API --> Search["SearchService (Auto-Index + Multimodal)"]
  Search --> Trans["QueryTranslator (Cloudflare + Fallback)"]
  Search --> Enc["LocalEncoder (Warm Worker JSONL)"]
  Search --> Rank["Domain Ranking (BM25 + NumPy Dense + RRF)"]
  Search --> Repo["CatalogRepository (Incremental Index)"]
  Enc --> Models["MiniLM 384d & OpenCLIP 512d"]
  Repo --> DB["SQLite WAL"]
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | Search Workstation tối giản, 4 chế độ tìm, kéo-thả ảnh truy vấn, lọc thẻ Tags, highlight `<mark>` an toàn, thêm/xóa trực tiếp | Không tự tính vector hay chứa khóa API |
| API/middleware | Hợp đồng HTTP (`/api/workspace`, `/api/search`, `/api/search/by-image`, `/api/assets/*`, `/api/seed`, `/api/index/*`), gắn `local-workspace`, kiểm `Origin` và giới hạn body | Không chạy SQL trực tiếp hay tin `owner_id` từ client |
| SearchService | Điều phối Incremental Auto-Indexing, tìm hợp nhất (`all`), Hybrid RRF, Adaptive Relevance Cutoff, dịch truy vấn CLIP và tìm bằng ảnh upload | Không giữ khóa SQLite khi đang chạy inference hay gọi Cloudflare |
| LocalEncoder & Worker | Tiến trình Warm Persistent Worker (`--serve` JSONL) giữ MiniLM & OpenCLIP trong RAM, timeout `select.select` và auto-respawn | Không truy cập database; chỉ đọc model local đã kiểm hash |
| QueryTranslator | Dịch câu mô tả ảnh tiếng Việt → tiếng Anh qua Cloudflare Llama 3.1 8B Fast + LRU cache + từ điển dự phòng ngoại tuyến | Không lưu dữ liệu hay thay đổi chỉ mục |
| Domain Ranking | Vectorized NumPy cosine (`matrix @ q_vec`), BM25 tiếng Việt (bỏ dấu + stopwords), RRF Fusion, lọc Tags và `matched_terms` | Toán thuần Python/NumPy xác định |
| Repositories | Lưu `collections`, `assets` (`tags_json`), `embeddings`; `upsert_asset_vectors` tăng dần và `replace_index` nguyên tử | Transaction ngắn `BEGIN IMMEDIATE`, lọc theo `owner_id` (`local-workspace`) |
| create_app | Lắp ghép dependency, kiểm `migration_head()` động và đóng Warm Worker trong `lifespan` | Không chứa logic nghiệp vụ tìm kiếm |

## 3. Các mốc
### M0 — Nền tảng hai không gian vector và chỉ mục nguyên tử
**Trạng thái:** completed — Tách biệt MiniLM 384d cho văn bản và OpenCLIP 512d cho ảnh, chuẩn hóa JPEG bỏ EXIF, chia đoạn chồng 24 token và thay chỉ mục nguyên tử theo revision.

- Đảm bảo không bao giờ trộn vector hai không gian và không ghi hỏng chỉ mục khi có xung đột.

**Qua mốc:** Baseline hai không gian vector ổn định. Commit dự kiến: `feat(search): complete m0`.

### M1 — Kho làm việc cục bộ, thẻ phân loại (Tags) và bảo vệ biên HTTP
**Trạng thái:** completed — Migration `0002` bổ sung `tags_json` trên bảng `assets` (tự sao lưu SQLite trước khi nâng), `migration_head()` động, kho làm việc cố định `local-workspace` vào thẳng toàn quyền, kiểm `Origin`, giới hạn dung lượng body và các header bảo mật (`X-Request-ID`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Không dựng rào đăng nhập rườm rà trong môi trường học local; tập trung toàn bộ vào trải nghiệm tra cứu và lập chỉ mục.

**Qua mốc:** Mở app vào thẳng workspace toàn quyền, `/api/health/ready` báo `scope: "local_workspace"`, kiểm `Origin` và giới hạn body hoạt động đúng. Commit dự kiến: `feat(search): complete m1`.

### M2 — Warm Persistent Worker & Incremental Auto-Indexing
**Trạng thái:** completed — Nâng cấp `worker.py --serve` và `LocalEncoder` sang cơ chế tiến trình nóng JSONL (cache model trong RAM, timeout + auto-respawn) giảm độ trễ truy vấn từ ~8–12 giây xuống ~16 ms; thêm `upsert_asset_vectors` để tự động lập chỉ mục tăng dần ngay khi thêm/xóa tài nguyên.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Vẫn giữ nút lập lại toàn bộ chỉ mục (`POST /api/index/{kind}`) cho tình huống đổi model hoặc cần xây lại toàn phần.

**Qua mốc:** Độ trễ truy vấn văn bản <200 ms trên CPU và thêm/xóa tài nguyên không gây `409 index_stale`. Commit dự kiến: `feat(search): complete m2`.

### M3 — Hybrid BM25 + RRF, Adaptive Cutoff, Dịch Việt → CLIP & Tìm bằng ảnh trực tiếp
**Trạng thái:** completed — Nâng cấp `domain/ranking.py` (vectorized NumPy + BM25 tiếng Việt bỏ dấu + RRF + lọc Tags + `matched_terms` + Adaptive Relevance Cutoff), tạo `providers/translator.py` (Cloudflare Llama 3.1 8B Fast + LRU cache + fallback ngoại tuyến), bổ sung chế độ hợp nhất `all` và endpoint `POST /api/search/by-image` không lưu rác kho.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Cải thiện đồng thời truy vấn ngữ nghĩa, từ khóa kỹ thuật chính xác, lọc sạch câu lạc đề và tìm ảnh bằng tiếng Việt tự nhiên.

**Qua mốc:** Tìm ảnh tiếng Việt và Visual Upload đều đạt `Recall@1 = 1.00` (6/6) và từ chối câu lạc đề 5/5 (100%). Commit dự kiến: `feat(search): complete m3`.

### M4 — Giao diện Search Workstation tối giản (Vue 3)
**Trạng thái:** completed — Thiết kế lại giao diện vào thẳng kho làm việc toàn quyền với ô tìm kiếm ngay đầu trang, 4 chế độ (`Tất cả`, `Văn bản`, `Tìm ảnh`, `Tìm bằng ảnh`), vùng kéo-thả ảnh truy vấn, lọc thẻ Tags, đánh dấu `<mark>` an toàn chống XSS và gập toàn bộ thông số kỹ thuật vào `<details>`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Loại bỏ các khối trang trí rườm rà, tối ưu thao tác tra cứu và quản lý thư viện nhanh hàng ngày.

**Qua mốc:** `vue-tsc --noEmit && vite build` và 12/12 test `vitest` đạt toàn bộ. Commit dự kiến: `feat(search): complete m4`.

### M5 — Kiểm thử tự động và Đánh giá chuẩn IR (Recall / MRR / nDCG)
**Trạng thái:** completed — 34/34 test backend (`pytest`), 12/12 test frontend (`vitest`), `ruff` sạch 34/34 file và `scripts/evaluate.py` đo trực tiếp Dense-only vs Hybrid RRF, tìm ảnh Anh + Việt, Visual Upload, từ chối câu lạc đề và tốc độ Warm Worker (`15.9 ms` văn bản, `35.0 ms` ảnh).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Ghi nhận trung thực cả ca khó (`Recall@1 = 0.88`, `Recall@3 = 1.00`) thay vì sửa câu hỏi cho đẹp số.

**Qua mốc:** Toàn bộ test và benchmark IR pass sạch. Commit dự kiến: `feat(search): complete m5`.

### M6 — Đánh giá holdout trên kho tài liệu & ảnh thực tế quy mô lớn
**Trạng thái:** in_progress — Cần xây tập truy vấn hold-out độc lập (đa ngành, mã SKU, câu không có đáp án) để tinh chỉnh trọng số RRF, ngưỡng lọc và cân nhắc bổ sung Cross-Encoder Reranker / ANN khi kho vượt hàng chục nghìn vector.

- Tách biệt hoàn toàn khỏi tập mẫu phát triển để tránh quá khớp.

**Qua mốc:** Báo cáo holdout có so sánh baseline vs reranker và đo p95. Commit dự kiến: `feat(search): complete m6`.

### M7 — Tài liệu, Dữ liệu mẫu sẵn sàng và Đồng bộ hệ sinh thái học tập
**Trạng thái:** completed — Cập nhật đầy đủ tài liệu Repo 05 khớp kiến trúc kho làm việc cục bộ `local-workspace`, giữ sẵn 12 tài nguyên mẫu đã lập chỉ mục trong SQLite local để mở ứng dụng là tìm kiếm được ngay.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Đảm bảo tài liệu, sơ đồ và mã nguồn chạy thật đồng nhất 100%.

**Qua mốc:** Tài liệu khớp hoàn toàn với code và bộ kiểm thử hiện tại. Commit dự kiến: `docs(search): sync local workspace docs`.
