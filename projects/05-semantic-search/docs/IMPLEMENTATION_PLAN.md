# Kế hoạch Mây Search — Repo 05
Bản chỉnh sau review: 1
Trạng thái: **Bản Search Workstation đa phương thức đã triển khai M1–M5 và M7; M6 đánh giá holdout trên kho tài liệu thực tế còn mở**

## 1. Đích đến của bản đầu tiên
Mây Search là hệ thống **Tìm kiếm ngữ nghĩa & Đa phương thức (Hybrid Semantic & Visual Search Workstation)** gồm phân quyền RBAC 3 vai trò (`admin`/`editor`/`viewer`), **Warm Persistent Model Worker** phản hồi ~16–45 ms, **Tự động lập chỉ mục tăng dần (Incremental Auto-Indexing)** không khóa tìm kiếm, **Hybrid BM25 tiếng Việt + Vector RRF**, **dịch truy vấn tiếng Việt → tiếng Anh cho OpenCLIP** qua Cloudflare LLM (kèm fallback ngoại tuyến), **tìm hợp nhất Văn bản + Ảnh (`all`)**, **kéo-thả ảnh để tìm trực tiếp** không làm rác kho và giao diện Search Workstation tối giản.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Tài khoản Argon2id, CSRF constant-time và phân quyền RBAC (`admin`/`editor`/`viewer`) | SSO doanh nghiệp (OIDC/SAML) và phân quyền chi tiết từng tài liệu (Document ACL) |
| Warm Persistent Worker (`--serve` JSONL, timeout, auto-respawn) cho MiniLM 384d & OpenCLIP 512d | Tách microservice inference chạy GPU nhiều replica |
| Incremental Auto-Indexing khi thêm/xóa tài nguyên + Full Rebuild nguyên tử | Pipeline đồng bộ CDC/webhook từ Google Drive, Notion, Confluence |
| Hybrid BM25 tiếng Việt + Vectorized NumPy Dense RRF + lọc thẻ Tags + `matched_terms` | Cross-Encoder Reranker và chỉ mục ANN (HNSW/pgvector/Qdrant) cho hàng trăm nghìn vector |
| Tìm hợp nhất (`all`), dịch truy vấn Việt → Anh cho CLIP (Cloudflare + fallback), tìm bằng ảnh upload | Tìm đối tượng con trong ảnh (region/object detection) hoặc OCR văn bản trong ảnh |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Lõi Search Workstation dùng thật | Auth/RBAC, Warm Persistent Worker, Incremental Auto-Indexing, Hybrid BM25+RRF, Tags, dịch Việt→CLIP, Visual Upload, chế độ `all`, UI tối giản | ANN/Vector DB quy mô lớn, Reranker và đồng bộ kho ngoài |
| Kiểm chứng & bàn giao | 34 test backend, 13 test frontend, `evaluate.py` IR (Recall/MRR/nDCG + Warm latency), 3 tài khoản RBAC mẫu và đồng bộ đầy đủ lên app học | Đánh giá holdout trên kho dữ liệu thực tế lớn |

### Một hành trình để nghiệm thu
1. Đăng nhập tài khoản `admin@may.vn` (`editor@may.vn` hoặc `viewer@may.vn`) trong cùng một kho Mây Search.
2. Nạp bộ dữ liệu mẫu (8 ghi chú tiếng Việt có thẻ Tags + 4 ảnh) → hệ thống tự động lập chỉ mục tăng dần ngay lập tức, sẵn sàng tìm kiếm.
3. Ở chế độ **Tất cả** hoặc **Văn bản**, gõ `"Mua rồi có trả lại được không?"` và `"python3 -m venv .venv"` → kiểm tra độ trễ ~16 ms, đánh dấu từ khóa an toàn (`<mark>`) và mở toàn văn nguồn.
4. Chọn **Tìm ảnh**, nhập tiếng Việt `"bông hoa màu hồng trong vườn"` → kiểm tra bước dịch sang mô tả CLIP tiếng Anh và trả đúng ảnh top-1.
5. Chọn **Tìm bằng ảnh**, kéo thả một ảnh từ máy tính → đối chiếu tức thì bằng OpenCLIP mà số lượng ảnh trong thư viện không tăng.
6. Lọc theo thẻ `#chính sách` hoặc đăng nhập `viewer@may.vn` để xác nhận quyền chỉ đọc (ẩn nút thêm/xóa và API trả `403`).

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue Search Workstation"] --> API["API và Auth/RBAC"]
  API --> Auth["AuthService"]
  API --> Search["SearchService (Auto-Index + Multimodal)"]
  Search --> Trans["QueryTranslator (Cloudflare + Fallback)"]
  Search --> Enc["LocalEncoder (Warm Worker JSONL)"]
  Search --> Rank["Domain Ranking (BM25 + NumPy Dense + RRF)"]
  Search --> Repo["CatalogRepository (Incremental Index)"]
  Enc --> Models["MiniLM 384d & OpenCLIP 512d"]
  Auth --> AuthRepo["AuthRepository"]
  Repo --> DB["SQLite WAL"]
  AuthRepo --> DB
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | Search Workstation tối giản, 4 chế độ tìm, kéo-thả ảnh truy vấn, lọc thẻ Tags, highlight `<mark>` an toàn, AuthPanel & quản lý thành viên | Không tự tính vector hay chứa khóa API |
| API/dependencies | Hợp đồng HTTP (`/api/search`, `/api/search/by-image`, `/api/assets/*`, `/api/auth/*`, `/api/admin/users`), Origin/CSRF và kiểm vai trò RBAC | Không chạy SQL trực tiếp hay tin `workspace_id` từ client |
| AuthService | Tài khoản Argon2id, phiên cookie, kiểm CSRF constant-time và quản lý thành viên kho | Không đọc/ghi bảng `assets` hay `embeddings` |
| SearchService | Điều phối Incremental Auto-Indexing, tìm hợp nhất (`all`), Hybrid RRF, dịch truy vấn CLIP và tìm bằng ảnh upload | Không giữ khóa SQLite khi đang chạy inference hay gọi Cloudflare |
| LocalEncoder & Worker | Tiến trình Warm Persistent Worker (`--serve` JSONL) giữ MiniLM & OpenCLIP trong RAM, timeout `select.select` và auto-respawn | Không truy cập database; chỉ đọc model local đã kiểm hash |
| QueryTranslator | Dịch câu mô tả ảnh tiếng Việt → tiếng Anh qua Cloudflare Llama 3.1 8B Fast + LRU cache + từ điển dự phòng ngoại tuyến | Không lưu dữ liệu hay thay đổi chỉ mục |
| Domain Ranking | Vectorized NumPy cosine (`matrix @ q_vec`), BM25 tiếng Việt (bỏ dấu + stopwords), RRF Fusion, lọc Tags và `matched_terms` | Toán thuần Python/NumPy xác định |
| Repositories | Lưu `users`, `auth_sessions`, `collections`, `assets` (`tags_json`), `embeddings`; `upsert_asset_vectors` tăng dần và `replace_index` nguyên tử | Transaction ngắn `BEGIN IMMEDIATE`, luôn lọc theo `workspace_id` |
| create_app | Lắp ghép dependency, kiểm `migration_head()` động và đóng Warm Worker trong `lifespan` | Không chứa logic nghiệp vụ tìm kiếm |

## 3. Các mốc
### M0 — Nền tảng hai không gian vector và chỉ mục nguyên tử
**Trạng thái:** completed — Tách biệt MiniLM 384d cho văn bản và OpenCLIP 512d cho ảnh, chuẩn hóa JPEG bỏ EXIF, chia đoạn chồng 24 token và thay chỉ mục nguyên tử theo revision.

- Đảm bảo không bao giờ trộn vector hai không gian và không ghi hỏng chỉ mục khi có xung đột.

**Qua mốc:** Baseline hai không gian vector ổn định. Commit dự kiến: `feat(search): complete m0`.

### M1 — Tài khoản, CSRF và phân quyền RBAC 3 vai trò
**Trạng thái:** completed — Migration `0002_auth_rbac_and_tags` (tự sao lưu SQLite), băm Argon2id, cookie `HttpOnly`/`SameSite=Strict`, kiểm CSRF constant-time, 3 vai trò `admin`/`editor`/`viewer`, CLI `create-user` và `migration_head()` động.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Mọi thành viên trong cùng `workspace_id` chia sẻ kho dữ liệu nhưng bị giới hạn thao tác ghi/xóa/quản trị theo đúng vai trò.

**Qua mốc:** Cách ly kho theo tài khoản và chặn `viewer` ghi/xóa/lập chỉ mục (`403`). Commit dự kiến: `feat(search): complete m1`.

### M2 — Warm Persistent Worker & Incremental Auto-Indexing
**Trạng thái:** completed — Nâng cấp `worker.py --serve` và `LocalEncoder` sang cơ chế tiến trình nóng JSONL (cache model trong RAM, timeout + auto-respawn) giảm độ trễ truy vấn từ ~8–12 giây xuống ~16 ms; thêm `upsert_asset_vectors` để tự động lập chỉ mục tăng dần ngay khi thêm/xóa tài nguyên.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Vẫn giữ nút lập lại toàn bộ chỉ mục (`POST /api/index/{kind}`) cho tình huống đổi model hoặc cần xây lại toàn phần.

**Qua mốc:** Độ trễ truy vấn văn bản <200 ms trên CPU và thêm/xóa tài nguyên không gây `409 index_stale`. Commit dự kiến: `feat(search): complete m2`.

### M3 — Hybrid BM25 + RRF, Dịch truy vấn Việt → CLIP & Tìm bằng ảnh trực tiếp
**Trạng thái:** completed — Nâng cấp `domain/ranking.py` (vectorized NumPy + BM25 tiếng Việt bỏ dấu + RRF + lọc Tags + `matched_terms`), tạo `providers/translator.py` (Cloudflare Llama 3.1 8B Fast + LRU cache + fallback ngoại tuyến), bổ sung chế độ hợp nhất `all` và endpoint `POST /api/search/by-image` không lưu rác kho.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Cải thiện đồng thời truy vấn ngữ nghĩa, từ khóa kỹ thuật chính xác và tìm ảnh bằng tiếng Việt tự nhiên.

**Qua mốc:** Tìm ảnh tiếng Việt và Visual Upload đều đạt `Recall@1 = 1.00` (6/6). Commit dự kiến: `feat(search): complete m3`.

### M4 — Giao diện Search Workstation tối giản (Vue 3)
**Trạng thái:** completed — Thiết kế lại giao diện tập trung ô tìm kiếm ngay đầu trang, 4 chế độ (`Tất cả`, `Văn bản`, `Tìm ảnh`, `Tìm bằng ảnh`), vùng kéo-thả ảnh truy vấn, lọc thẻ Tags, đánh dấu `<mark>` an toàn chống XSS, `AuthPanel` + quản lý thành viên RBAC và gập toàn bộ thông số kỹ thuật vào `<details>`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Loại bỏ các khối trang trí rườm rà, tối ưu thao tác tra cứu nhanh hàng ngày.

**Qua mốc:** `vue-tsc --noEmit && vite build` và 13/13 test `vitest` đạt toàn bộ. Commit dự kiến: `feat(search): complete m4`.

### M5 — Kiểm thử tự động và Đánh giá chuẩn IR (Recall / MRR / nDCG)
**Trạng thái:** completed — 34/34 test backend (`pytest`), 13/13 test frontend (`vitest`), `ruff` sạch 39/39 file và `scripts/evaluate.py` đo trực tiếp Dense-only vs Hybrid RRF, tìm ảnh Anh + Việt, Visual Upload và tốc độ Warm Worker (`15.8 ms` văn bản, `37.7 ms` ảnh).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Ghi nhận trung thực cả ca khó (`Recall@1 = 0.88`, `Recall@3 = 1.00`) thay vì sửa câu hỏi cho đẹp số.

**Qua mốc:** Toàn bộ test và benchmark IR pass sạch. Commit dự kiến: `feat(search): complete m5`.

### M6 — Đánh giá holdout trên kho tài liệu & ảnh thực tế quy mô lớn
**Trạng thái:** in_progress — Cần xây tập truy vấn hold-out độc lập (đa ngành, mã SKU, câu không có đáp án) để tinh chỉnh trọng số RRF, ngưỡng lọc và cân nhắc bổ sung Cross-Encoder Reranker / ANN khi kho vượt hàng chục nghìn vector.

- Tách biệt hoàn toàn khỏi tập mẫu phát triển để tránh quá khớp.

**Qua mốc:** Báo cáo holdout có so sánh baseline vs reranker và đo p95. Commit dự kiến: `feat(search): complete m6`.

### M7 — Tài liệu, Tài khoản kiểm thử và Đồng bộ app học
**Trạng thái:** completed — Cập nhật đầy đủ tài liệu Repo 05, tạo sẵn 3 tài khoản RBAC mẫu (`admin@may.vn`, `editor@may.vn`, `viewer@may.vn`) đã nạp sẵn bộ dữ liệu mẫu tự lập chỉ mục, và đồng bộ hoàn chỉnh sơ đồ, hướng dẫn, blueprint lên `learning-app`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Đảm bảo `learning-app` build và pass toàn bộ bộ test tự động.

**Qua mốc:** Tài liệu và giao diện học khớp 100% với code chạy thật. Commit dự kiến: `docs(search): sync learning-app`.
