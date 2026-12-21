# Kế hoạch Mây Lens — Repo 04
Bản chỉnh sau review: 2
Trạng thái: **Bản Moderation dùng thật đã triển khai M0–M5 và M7 (mở app vào thẳng `local-workspace` toàn quyền); M6 đánh giá holdout tập ảnh thực tế còn mở**

## 1. Đích đến của bản đầu tiên
Mây Lens là hệ thống **Phân loại & Kiểm duyệt ảnh (Multimodal Content Moderation Workstation)** chạy cục bộ toàn quyền trên một không gian cố định (`local-workspace`), mở ứng dụng là làm việc ngay mà không vướng bước tài khoản. Hệ thống tiếp nhận ảnh bất đồng bộ `202 Accepted` qua hàng đợi SQLite bền vững (`analysis_jobs` có lease/retry/crash recovery), chạy phễu lọc 4 tầng không cần PyTorch nặng (**Tầng 0** `dHash` Blocklist dừng sớm → **Tầng 1** chất lượng & quét mã QR bằng OpenCV → **Tầng 2** Safety-Aware Vision Gating gọi Cloudflare Llama 4 Scout Vision → **Tầng 3** Policy 3 làn Đỏ/Vàng/Xanh), giao diện Moderator Workstation tối giản có Blur Guard và bộ 6 ảnh test thực tế.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Workspace cục bộ `local-workspace` mở thẳng toàn quyền, kiểm `Origin`, giới hạn dung lượng và lịch sử kiểm toán bất biến | Hệ thống định danh doanh nghiệp (SSO) và đa tổ chức độc lập |
| Sync Ingestion `<100ms` (`202`), chuẩn hóa EXIF/JPEG canonical, `dHash` Blocklist, quét mã QR (OpenCV) | Video frame moderation và phát hiện vật thể đa vùng (YOLO/DETR) |
| Hàng đợi SQLite bền vững (`analysis_jobs`, Transactional Outbox, lease/retry/crash recovery) | Hàng đợi phân tán Celery/SQS/Kafka + S3 Quarantine Bucket + Postgres |
| Cloudflare Llama 4 Scout Vision AI qua Safety-Aware Gating + nút leo thang thủ công + fallback `4006`/`5016` | Fine-tune classifier riêng cho từng ngành hàng |
| Policy `local-v3` cấu hình động (4 chế độ `vision_mode`, phân 3 làn, opt-in Làn Xanh), Blur Guard, xuất CSV/JSON | Đánh giá holdout quy mô lớn trên tập ảnh người dùng thật |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Lõi Moderation dùng thật | Không gian `local-workspace` trực tiếp, Async Job Queue (`202`), `dHash` Blocklist, OpenCV QR Detector, Cloudflare Llama 4 Scout Vision (Gated), Policy 3 làn, UI gọn + Blur Guard + CSV/JSON | Hạ tầng phân tán nhiều node và nhận diện bản quyền/khuôn mặt |
| Kiểm chứng & bàn giao | Toàn bộ test backend/frontend pass, `evaluate.py` 7/7, bộ 6 ảnh test và tài liệu đồng bộ với code chạy thật | Holdout moderation thực tế quy mô lớn |

### Một hành trình để nghiệm thu
1. Mở thẳng `http://127.0.0.1:5178/` → vào ngay giao diện làm việc toàn quyền (`local-workspace`), kiểm tra popover **Cloudflare Vision sẵn sàng** và nút **Policy** trên Topbar.
2. Kéo thả cùng lúc nhiều ảnh từ `backend/data/samples/test-cases/` (`01` đến `04`) → API trả `202` tức thì, thẻ ảnh tự cập nhật tiến độ nền không cần F5.
3. Mở ảnh `02-anh-spam-ma-qr.jpg` → Tầng 1 bắt cờ **Có mã QR** và giải mã đúng link an toàn; Tầng 2 Vision AI đọc chữ + QR gắn cờ rủi ro cao và bật **Blur Guard**.
4. Tải ảnh `05-anh-kien-truc-goc.jpg`, bấm **Từ chối** → sau đó tải tiếp `06-anh-kien-truc-nen-lai-blocklist.jpg` (đã resize + nén nhỏ, khác SHA-256) → Tầng 0 bắt ngay **`blocklist_match`**, bật **Blur Guard**, xếp **Làn Đỏ / Khẩn cấp** và **bỏ qua VLM để tiết kiệm quota**.
5. Mở **Policy** trên Topbar, đổi `vision_mode` hoặc ngưỡng mờ, bấm **Phân tích lại** → xem **Diff** hai snapshot và xuất báo cáo **JSON / CSV**.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue Moderator Workstation"] --> API["FastAPI (Origin & 202 Upload)"]
  API --> Img["ImageService (Sync Ingest 202)"]
  Img --> Repo["ImageRepository (Outbox)"]
  Worker["AnalysisJobWorker (Lease/Retry)"] --> Repo
  Worker --> Analyze["AnalysisService (<30ms)"]
  Analyze --> Local["Pillow + dHash + OpenCV QR + Safety"]
  Worker --> Vision["Cloudflare Llama 4 Scout Vision"]
  Worker --> Policy["PolicyEngine (Gating + 3 Làn)"]
  Repo --> DB["SQLite WAL"]
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | Moderator Workstation gọn nhẹ mở thẳng toàn quyền, multi-upload live polling, Blur Guard, Policy Editor, Diff snapshot | Không chứa khóa AI hay tự quyết định duyệt |
| API/middleware | Hợp đồng HTTP (`202` upload/reanalyze/escalate/retry), kiểm `Origin`, giới hạn body, gán `owner_id = "local-workspace"` | Không chạy SQL trực tiếp hay tin `owner_id` từ client |
| ImageService | Sync Ingestion (`<100ms`), tạo Transactional Outbox job, `escalate_vision`, `retry_job`, Policy động, xuất CSV/JSON | Không chạy inference nặng trong request upload |
| AnalysisJobWorker | Vòng lặp nền xử lý `analysis_jobs` (lease, retry, crash recovery), điều phối Tầng 0→3 và ghi Pipeline Trace | Không giữ khóa DB khi gọi subprocess hay Cloudflare API |
| AnalysisService | Chạy `image_worker` trong subprocess cô lập có timeout (chất lượng, `dHash`, OpenCV QR, NSFW tùy chọn) | Không truy cập database hay mạng ngoài |
| Providers | `phash.py` (`dHash`), `qr.py` (`cv2.QRCodeDetector`), `safety.py`, `vision_client.py` (`Llama 4 Scout`) | Không ghi database |
| PolicyEngine | `decide_vision_gating`, `evaluate` và `compute_routing_lane` (3 làn Đỏ/Vàng/Xanh, `risk_score`, `priority`) | Quy tắc xác định thuần Python |
| Repositories | Lưu ảnh canonical, `analysis_jobs`, `perceptual_hash`, `workspace_policies`, snapshot bất biến và lịch sử duyệt | Transaction ngắn `BEGIN IMMEDIATE` |
| create_app | Lắp ghép dependency, kiểm `migration_head`, bật/tắt `AnalysisJobWorker` trong lifespan | Không chứa logic nghiệp vụ |

## 3. Các mốc
### M0 — Nền tảng chuẩn hóa ảnh và duyệt cục bộ
**Trạng thái:** completed — Chuẩn hóa JPEG canonical, xóa EXIF, chống decompression bomb, snapshot bất biến và optimistic locking theo revision.

- Đảm bảo ảnh người duyệt nhìn là đúng ảnh đưa vào mọi tầng phân tích.

**Qua mốc:** Baseline chạy ổn định. Commit dự kiến: `feat(lens): complete m0`.

### M1 — Không gian làm việc cục bộ, Policy động & Schema mở rộng
**Trạng thái:** completed — Workspace cố định `local-workspace` mở thẳng toàn quyền, kiểm `Origin` và giới hạn kích thước request trong `RequestMiddleware`, migration `0002_auth_policy_phash` bổ sung `workspace_policies`, `perceptual_hash`, `risk_score`, `priority`, `reviewed_at` kèm `migration_head()` động và tự sao lưu SQLite trước nâng cấp.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Giữ nguyên dữ liệu hiện có trên máy local, tự sao lưu SQLite trước khi nâng schema và bảo toàn optimistic locking theo `revision`.

**Qua mốc:** Mở app vào thẳng `local-workspace` toàn quyền, `/api/health/ready` trả `scope: "local_workspace"`, lưu và áp dụng Policy động bền vững qua SQLite. Commit dự kiến: `feat(lens): complete m1`.

### M2 — Guardrails tức thì (`dHash` + OpenCV QR) và Cloudflare Llama 4 Scout Vision
**Trạng thái:** completed — Gỡ bỏ MobileNetV3/PyTorch khỏi luồng mặc định; giữ tầng cơ học siêu nhanh (`<30ms`) gồm `dHash` 64-bit Blocklist + quét mã QR (`cv2.QRCodeDetector`), kết hợp **Cloudflare Llama 4 Scout Vision (`@cf/meta/llama-4-scout-17b-16e-instruct`)** có fallback an toàn cho mã lỗi `4006`/`5016`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Không bao giờ tạo "an toàn giả" khi thiếu đánh giá an toàn; lỗi mạng hoặc hết quota ngày tự fallback minh bạch.

**Qua mốc:** Phát hiện ảnh resize/re-encode của ảnh đã từ chối, giải mã QR an toàn và nhận diện ngữ nghĩa tiếng Việt chuẩn xác. Commit dự kiến: `feat(lens): complete m2`.

### M3 — Async SQLite Job Queue, Safety-Aware Gating, Policy 3 làn và Xuất CSV/JSON
**Trạng thái:** completed — Migration `0003_async_jobs_and_pipeline` tạo bảng `analysis_jobs` (Transactional Outbox + Lease/Retry + Crash Recovery), trả `202 Accepted` ngay lúc upload, chạy Safety-Aware Gating (`safety_gated`, `strict_cost_gated`, `always`, `off`), phân 3 làn Đỏ/Vàng/Xanh + opt-in `auto_approve_low_risk`, nút leo thang thủ công (`escalate-vision`) và xuất CSV/JSON.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Đổi ngưỡng hoặc chế độ `vision_mode` trực tiếp trên UI rồi phân tích lại không cần sửa code.

**Qua mốc:** Chịu tải burst upload nhiều ảnh, tự hồi phục job khi restart server và tối ưu lượt gọi VLM an toàn. Commit dự kiến: `feat(lens): complete m3`.

### M4 — Giao diện Moderator Workstation tối giản (Vue 3)
**Trạng thái:** completed — Mở app vào thẳng giao diện làm việc toàn quyền; gọn hóa bố cục đưa lưới ảnh `auto-fill` lên ngay đầu màn hình, giữ popover **Trạng thái AI** và nút **Policy** trên Topbar, thẻ ảnh 2 dòng dễ đọc, panel chi tiết cố định (`sticky`), thẻ tóm tắt Vision AI gọn ở đầu và gập toàn bộ thông số kỹ thuật (**Pipeline Trace**, chất lượng, `dHash`) vào mục `<details>`, kèm multi-upload live polling, **Blur Guard**, phím tắt (`A`/`R`/`J`/`K`), **Snapshot Diff** và nút Xóa trực tiếp.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Tập trung đúng thông tin người duyệt cần, giấu nhiễu kỹ thuật vào mục mở rộng khi cần kiểm tra sâu.

**Qua mốc:** `vue-tsc --noEmit && vite build` và `vitest` đạt toàn bộ. Commit dự kiến: `feat(lens): complete m4`.

### M5 — Kiểm thử tự động, Đánh giá đa tầng và Bộ ảnh test thực tế
**Trạng thái:** completed — 33 test backend (`pytest`), 11 test frontend (`vitest`), `ruff` sạch 38 file, `scripts/evaluate.py` đạt 7/7 tình huống (chất lượng, `dHash` blocklist, OpenCV QRCodeDetector, Policy động) và bộ 6 ảnh test thực tế trong `backend/data/samples/test-cases/`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Chạy sạch `pytest`, `ruff check`, `ruff format --check`, `vitest`, `vite build` và `evaluate.py`.

**Qua mốc:** 100% test và đánh giá đạt chuẩn. Commit dự kiến: `feat(lens): complete m5`.

### M6 — Đánh giá holdout trên tập ảnh kiểm duyệt thực tế
**Trạng thái:** in_progress — Cần bộ ảnh thực tế độc lập đã gắn nhãn (ảnh sản phẩm, spam, mờ/tối, vi phạm) để đo Precision/Recall/F1 và hiệu chỉnh ngưỡng Policy thực tế.

- Ghi nhận tách biệt khỏi bộ kiểm thử phát triển để tránh tự tin giả.

**Qua mốc:** Báo cáo holdout có ngưỡng đã hiệu chỉnh. Commit dự kiến: `feat(lens): complete m6`.

### M7 — Tài liệu, Bộ ảnh kiểm thử và Đồng bộ hoàn chỉnh
**Trạng thái:** completed — Cập nhật toàn bộ tài liệu Repo 04 khớp kiến trúc `local-workspace` mở thẳng toàn quyền cùng bộ 6 ảnh test thực tế trong `backend/data/samples/test-cases/`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Kiểm chứng toàn bộ lint, unit/integration test và build production đạt 100%.

**Qua mốc:** Tài liệu khớp 100% với code chạy thật. Commit dự kiến: `docs(lens): complete m7`.
