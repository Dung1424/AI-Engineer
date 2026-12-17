# Kế hoạch Mây Lens — Repo 04
Bản chỉnh sau review: 1
Trạng thái: **Bản Moderation dùng thật đã triển khai M1–M5 và M7; M6 đánh giá holdout tập ảnh thực tế còn mở**

## 1. Đích đến của bản đầu tiên
Mây Lens là hệ thống **Phân loại & Kiểm duyệt ảnh (Multimodal Content Moderation Workstation)** gồm tài khoản phân quyền RBAC 3 vai trò, tiếp nhận ảnh bất đồng bộ `202 Accepted` qua hàng đợi SQLite bền vững (`analysis_jobs` có lease/retry/crash recovery), phễu lọc 4 tầng không cần PyTorch nặng (**Tầng 0** `dHash` Blocklist dừng sớm → **Tầng 1** chất lượng & quét mã QR bằng OpenCV → **Tầng 2** Safety-Aware Vision Gating gọi Cloudflare Llama 4 Scout Vision → **Tầng 3** Policy 3 làn Đỏ/Vàng/Xanh), giao diện Moderator Workstation tối giản có Blur Guard và bộ 6 ảnh test thực tế.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Tài khoản Argon2id, CSRF constant-time và phân quyền RBAC (`uploader`/`moderator`/`admin`) | SSO doanh nghiệp và nhiều tổ chức độc lập |
| Sync Ingestion `<100ms` (`202`), chuẩn hóa EXIF/JPEG canonical, `dHash` Blocklist, quét mã QR (OpenCV) | Video frame moderation và phát hiện vật thể đa vùng (YOLO/DETR) |
| Hàng đợi SQLite bền vững (`analysis_jobs`, Transactional Outbox, lease/retry/crash recovery) | Hàng đợi phân tán Celery/SQS/Kafka + S3 Quarantine Bucket + Postgres |
| Cloudflare Llama 4 Scout Vision AI qua Safety-Aware Gating + nút leo thang thủ công + fallback `4006`/`5016` | Fine-tune classifier riêng cho từng ngành hàng |
| Policy `local-v3` cấu hình động (4 chế độ `vision_mode`, phân 3 làn, opt-in Làn Xanh), Blur Guard, xuất CSV/JSON | Đánh giá holdout quy mô lớn trên tập ảnh người dùng thật |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Lõi Moderation dùng thật | Auth/RBAC, Async Job Queue (`202`), `dHash` Blocklist, OpenCV QR Detector, Cloudflare Llama 4 Scout Vision (Gated), Policy 3 làn, UI gọn + Blur Guard + CSV/JSON | Hạ tầng phân tán nhiều node và nhận diện bản quyền/khuôn mặt |
| Kiểm chứng & bàn giao | Toàn bộ test backend/frontend pass, `evaluate.py` 7/7, bộ 6 ảnh test và đồng bộ đầy đủ lên app học | Holdout moderation thực tế quy mô lớn |

### Một hành trình để nghiệm thu
1. Đăng nhập tài khoản Admin (`admin@may.vn`), Moderator (`mod@may.vn`) hoặc Uploader (`uploader@may.vn`) trong cùng kho.
2. Kéo thả cùng lúc nhiều ảnh từ `backend/data/samples/test-cases/` (`01` đến `04`) → API trả `202` tức thì, thẻ ảnh tự cập nhật tiến độ nền không cần F5.
3. Mở ảnh `02-anh-spam-ma-qr.jpg` → Tầng 1 bắt cờ **Có mã QR** và giải mã đúng link an toàn; Tầng 2 Vision AI đọc chữ + QR gắn cờ rủi ro cao và bật **Blur Guard**.
4. Tải ảnh `05-anh-kien-truc-goc.jpg`, bấm **Từ chối** → sau đó tải tiếp `06-anh-kien-truc-nen-lai-blocklist.jpg` (đã resize + nén nhỏ, khác SHA-256) → Tầng 0 bắt ngay **`blocklist_match`**, bật **Blur Guard**, xếp **Làn Đỏ / Khẩn cấp** và **bỏ qua VLM để tiết kiệm quota**.
5. Dùng tài khoản `admin` mở **Policy**, đổi `vision_mode` hoặc ngưỡng mờ, bấm **Phân tích lại** → xem **Diff** hai snapshot và xuất báo cáo **JSON / CSV**.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue Moderator Workstation"] --> API["API và Auth/RBAC"]
  API --> Auth["AuthService"]
  API --> Img["ImageService (Sync Ingest 202)"]
  Img --> Repo["ImageRepository (Outbox)"]
  Worker["AnalysisJobWorker (Lease/Retry)"] --> Repo
  Worker --> Analyze["AnalysisService (<30ms)"]
  Analyze --> Local["Pillow + dHash + OpenCV QR + Safety"]
  Worker --> Vision["Cloudflare Llama 4 Scout Vision"]
  Worker --> Policy["PolicyEngine (Gating + 3 Làn)"]
  Auth --> RepoAuth["AuthRepository"]
  Repo --> DB["SQLite WAL"]
  RepoAuth --> DB
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | Auth, Moderator Workstation gọn nhẹ, multi-upload live polling, Blur Guard, Policy Editor, Diff snapshot | Không chứa khóa AI hay tự quyết định duyệt |
| API/dependencies | Hợp đồng HTTP (`202` upload/reanalyze/escalate/retry), Origin/CSRF và kiểm vai trò RBAC | Không chạy SQL trực tiếp hay tin owner từ client |
| AuthService | Tài khoản Argon2id, phiên cookie, CSRF và quản lý thành viên | Không đọc/ghi bảng ảnh |
| ImageService | Sync Ingestion (`<100ms`), tạo Transactional Outbox job, `escalate_vision`, `retry_job`, xuất CSV/JSON | Không chạy inference nặng trong request upload |
| AnalysisJobWorker | Vòng lặp nền xử lý `analysis_jobs` (lease, retry, crash recovery), điều phối Tầng 0→3 và ghi Pipeline Trace | Không giữ khóa DB khi gọi subprocess hay Cloudflare API |
| AnalysisService | Chạy `image_worker` trong subprocess cô lập có timeout (chất lượng, `dHash`, OpenCV QR, NSFW tùy chọn) | Không truy cập database hay mạng ngoài |
| Providers | `phash.py` (`dHash`), `qr.py` (`cv2.QRCodeDetector`), `safety.py`, `vision_client.py` (`Llama 4 Scout`) | Không ghi database |
| PolicyEngine | `decide_vision_gating`, `evaluate` và `compute_routing_lane` (3 làn Đỏ/Vàng/Xanh, `risk_score`, `priority`) | Quy tắc xác định thuần Python |
| Repositories | Lưu ảnh canonical, `analysis_jobs`, `perceptual_hash`, `workspace_policies`, snapshot bất biến và audit actor | Transaction ngắn `BEGIN IMMEDIATE` |
| create_app | Lắp ghép dependency, kiểm `migration_head`, bật/tắt `AnalysisJobWorker` trong lifespan | Không chứa logic nghiệp vụ |

## 3. Các mốc
### M0 — Nền tảng chuẩn hóa ảnh và duyệt cục bộ
**Trạng thái:** completed — Chuẩn hóa JPEG canonical, xóa EXIF, chống decompression bomb, snapshot bất biến và optimistic locking theo revision.

- Đảm bảo ảnh người duyệt nhìn là đúng ảnh đưa vào mọi tầng phân tích.

**Qua mốc:** Baseline chạy ổn định. Commit dự kiến: `feat(lens): complete m0`.

### M1 — Tài khoản, CSRF và phân quyền RBAC 3 vai trò
**Trạng thái:** completed — Argon2id, cookie `HttpOnly`/`SameSite=Strict`, CSRF constant-time, 3 vai trò `uploader`/`moderator`/`admin`, CLI `create-user` và `migration_head()` động.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Migration `0002_auth_policy_phash` giữ nguyên dữ liệu cũ và tự sao lưu SQLite trước nâng cấp.

**Qua mốc:** Cách ly kho theo tài khoản, chặn `uploader` duyệt/chỉnh policy (`403`) và ghi `actor_email`/`actor_role` vào mọi `review_events`. Commit dự kiến: `feat(lens): complete m1`.

### M2 — Guardrails tức thì (`dHash` + OpenCV QR) và Cloudflare Llama 4 Scout Vision
**Trạng thái:** completed — Gỡ bỏ MobileNetV3/PyTorch khỏi luồng mặc định; giữ tầng cơ học siêu nhanh (`<30ms`) gồm `dHash` 64-bit Blocklist + quét mã QR (`cv2.QRCodeDetector`), kết hợp **Cloudflare Llama 4 Scout Vision (`@cf/meta/llama-4-scout-17b-16e-instruct`)** có fallback an toàn cho mã lỗi `4006`/`5016`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Không bao giờ tạo "an toàn giả" khi thiếu đánh giá an toàn; lỗi mạng hoặc hết quota ngày tự fallback minh bạch.

**Qua mốc:** Phát hiện ảnh resize/re-encode của ảnh đã từ chối, giải mã QR an toàn và nhận diện ngữ nghĩa tiếng Việt chuẩn xác. Commit dự kiến: `feat(lens): complete m2`.

### M3 — Async SQLite Job Queue, Safety-Aware Gating, Policy 3 làn và Xuất CSV/JSON
**Trạng thái:** completed — Migration `0003_async_jobs_and_pipeline` tạo bảng `analysis_jobs` (Transactional Outbox + Lease/Retry + Crash Recovery), trả `202 Accepted` ngay lúc upload, chạy Safety-Aware Gating (`safety_gated`, `strict_cost_gated`, `always`, `off`), phân 3 làn Đỏ/Vàng/Xanh + opt-in `auto_approve_low_risk`, nút leo thang thủ công (`escalate-vision`) và xuất CSV/JSON.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Admin đổi ngưỡng hoặc chế độ `vision_mode` trực tiếp trên UI rồi phân tích lại không cần sửa code.

**Qua mốc:** Chịu tải burst upload nhiều ảnh, tự hồi phục job khi restart server và tối ưu lượt gọi VLM an toàn. Commit dự kiến: `feat(lens): complete m3`.

### M4 — Giao diện Moderator Workstation tối giản (Vue 3)
**Trạng thái:** completed — Gọn hóa bố cục đưa lưới ảnh `auto-fill` lên ngay đầu màn hình, thẻ ảnh 2 dòng dễ đọc, panel chi tiết cố định (`sticky`), thẻ tóm tắt Vision AI gọn ở đầu và gập toàn bộ thông số kỹ thuật (**Pipeline Trace**, chất lượng, `dHash`) vào mục `<details>`, kèm multi-upload live polling, **Blur Guard**, phím tắt (`A`/`R`/`J`/`K`), **Snapshot Diff** và nút Xóa theo RBAC.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Tập trung đúng thông tin người duyệt cần, giấu nhiễu kỹ thuật vào mục mở rộng khi cần kiểm tra sâu.

**Qua mốc:** `vue-tsc --noEmit && vite build` và `vitest` đạt toàn bộ. Commit dự kiến: `feat(lens): complete m4`.

### M5 — Kiểm thử tự động, Đánh giá đa tầng và Bộ ảnh test thực tế
**Trạng thái:** completed — 34 test backend (`pytest`), 12 test frontend (`vitest`), `ruff` sạch 43 file, `scripts/evaluate.py` đạt 7/7 tình huống (chất lượng, `dHash` blocklist, OpenCV QRCodeDetector, Policy động) và bộ 6 ảnh test thực tế trong `backend/data/samples/test-cases/`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Chạy sạch `pytest`, `ruff check`, `ruff format --check`, `vitest`, `vite build` và `evaluate.py`.

**Qua mốc:** 100% test và đánh giá đạt chuẩn. Commit dự kiến: `feat(lens): complete m5`.

### M6 — Đánh giá holdout trên tập ảnh kiểm duyệt thực tế
**Trạng thái:** in_progress — Cần bộ ảnh thực tế độc lập đã gắn nhãn (ảnh sản phẩm, spam, mờ/tối, vi phạm) để đo Precision/Recall/F1 và hiệu chỉnh ngưỡng Policy thực tế.

- Ghi nhận tách biệt khỏi bộ kiểm thử phát triển để tránh tự tin giả.

**Qua mốc:** Báo cáo holdout có ngưỡng đã hiệu chỉnh. Commit dự kiến: `feat(lens): complete m6`.

### M7 — Tài liệu, Tài khoản kiểm thử và Đồng bộ app học
**Trạng thái:** completed — Cập nhật toàn bộ docs Repo 04, tạo 3 tài khoản RBAC mẫu (`admin@may.vn`, `mod@may.vn`, `uploader@may.vn`), bộ 6 ảnh test thực tế và đồng bộ hoàn chỉnh lên `learning-app`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Kiểm tra `learning-app` pass toàn bộ `115/115` test và khởi động lại sạch.

**Qua mốc:** Tài liệu và giao diện học khớp 100% với code chạy thật. Commit dự kiến: `docs(lens): sync learning-app`.
