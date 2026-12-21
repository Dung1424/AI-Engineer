# Kiến trúc và luồng Repo 04 — Mây Lens

Ứng dụng áp dụng kiến trúc **Multimodal Content Moderation** hiện đại: tách bạch hoàn toàn giữa **Sync Ingestion (<100 ms)**, **Hàng đợi xử lý nền bền vững (`analysis_jobs`)**, **Phễu sàng lọc 4 tầng (Tầng 0 → 3)** và **Quyết định của người duyệt có lịch sử bất biến** trên không gian làm việc cục bộ `local-workspace`.

## Các lớp phối hợp

```mermaid
flowchart TD
    UI["Vue Moderator Workstation (Live Queue & Blur Guard)"] --> API["FastAPI: Origin Check & 202 Upload"]
    API --> SERVICE["ImageService (Sync Ingest + Outbox)"]
    SERVICE --> REPO["ImageRepository (SQLite WAL)"]
    WORKER["AnalysisJobWorker (Lease · Retry · Crash Recovery)"] --> REPO
    WORKER --> SUB["AnalysisService (Subprocess Tầng 1 <30ms)"]
    SUB --> LOCAL["Pillow + dHash + OpenCV QR + NSFW tùy chọn"]
    WORKER --> VLM["CloudflareVisionClient (Llama 4 Scout · Gated)"]
    WORKER --> POLICY["PolicyEngine (Safety-Aware Gating & 3 Làn)"]
    REPO --> DB[("SQLite + Alembic 0003")]
```

`main.py` lắp ghép toàn bộ dependency và bật/tắt `AnalysisJobWorker` trong vòng đời `lifespan`. `RequestMiddleware` kiểm `Origin`, giới hạn kích thước request, gán `request.state.owner_id = "local-workspace"` và gắn các header bảo vệ (`X-Request-ID`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`). Inference và gọi API Cloudflare luôn chạy **ngoài transaction SQLite** để không khóa DB.

## Luồng 1 — Tải ảnh bất đồng bộ (`202`) & Phễu kiểm duyệt 4 tầng

1. **Sync Ingestion (<100 ms, trả `202 Accepted`):**
   - Kiểm tra `Origin` (khi trình duyệt gửi header `Origin`), dung lượng tối đa 5 MiB.
   - Tính `SHA-256` raw bytes: nếu đã tồn tại trong `local-workspace`, trả bản hiện hành (`200 OK`, idempotent) không làm mất quyết định đã duyệt.
   - Giải mã bằng Pillow, từ chối ảnh động/multi-frame và ảnh vượt 20M pixel; xoay theo EXIF, ghép nền trắng alpha, thu nhỏ tối đa 2560px và mã hóa thành **JPEG canonical không EXIF**.
   - Tính ngay **Tầng 0 (`dHash` 64-bit)** và đối chiếu kho: nếu gần trùng ảnh đã `rejected` (`blocklist_match`), bật sẵn **Blur Guard** ngay từ giây đầu tiên.
   - **Transactional Outbox:** ghi bản ghi `images` (`processing_state="queued"`), snapshot khởi tạo và job vào bảng `analysis_jobs` trong **cùng 1 transaction SQLite**, đánh thức worker rồi trả `202 Accepted` ngay lập tức (hỗ trợ kéo thả 1–10 ảnh liên tiếp không treo UI).

2. **Worker nền (`AnalysisJobWorker`) chạy phễu Tầng 0 → 3:**
   - **Lease & Crash Recovery:** mỗi job khi nhận (`claim_next_job`) được cấp `lease_until`. Nếu server crash/restart giữa chừng, lần khởi động kế tiếp tự gọi `recover_stale_jobs()` để xếp hàng lại tối đa `max_attempts` lần; quá số lần thử sẽ đánh dấu `failed` kèm nút **Thử lại** trên UI.
   - **Tầng 0 (Fast-fail Blocklist):** nếu khớp ảnh đã bị từ chối (`blocklist_match`), dừng sớm không tốn lượt gọi VLM.
   - **Tầng 1 (Local Fast Triage `<30 ms`, không cần PyTorch):** chạy trong subprocess cô lập để đo độ sáng/độ nét (`sharpness`), quét mã QR bằng **`cv2.QRCodeDetector`** (bóc chuỗi văn bản an toàn, gắn cờ `qr_detected`) và tùy chọn chạy model NSFW local nếu đã bật.
   - **Tầng 2 (Safety-Aware Vision Gating → Cloudflare Llama 4 Scout Vision):**
     - Quyết định gọi hay bỏ qua VLM dựa trên `policy.vision_mode` (`safety_gated`, `strict_cost_gated`, `always`, `off`): dừng sớm ở Blocklist hoặc ảnh mờ/nhỏ nặng, **không bao giờ tạo an toàn giả** khi thiếu đánh giá an toàn, tự fallback sạch khi mất mạng hoặc hết hạn mức `4006`.
     - Người duyệt có thể bấm **Phân tích sâu bằng Vision AI** (`POST /escalate-vision`) bất cứ lúc nào trên ảnh bị bỏ qua/fallback.
   - **Tầng 3 (Policy động `local-v3` & Phân 3 làn):** tính `risk_score` (0–100), `priority` (`critical`/`high`/`normal`), `sensitive_blur`, `routing_lane` (`red`/`yellow`/`green`) và lưu `pipeline_trace` (thời gian từng tầng tính bằng ms). Nếu chủ động bật `auto_approve_low_risk` và ảnh đạt **Làn Xanh** (đã xác nhận an toàn rõ, không lỗi chất lượng, không QR/trùng), hệ thống tự duyệt kèm dấu `actor_role="system_policy"`.

## Luồng 2 — Kiểm duyệt toàn quyền, Chỉnh Policy & Chống ghi đè

- **Không gian làm việc cục bộ (`local-workspace`):** mở ứng dụng là thao tác trực tiếp toàn quyền: tải ảnh, duyệt/từ chối, phân tích lại, leo thang Vision AI, chỉnh Policy động (`GET/PUT /api/v1/policy`), xuất CSV/JSON và xóa ảnh.
- **Optimistic Locking (`revision`):** mọi thao tác `review`, `reanalyze`, `escalate-vision`, `delete` đều kiểm `revision`. Nếu 2 cửa sổ mở cùng ảnh hoặc người duyệt vừa lưu quyết định trong lúc worker đang phân tích lại, transaction trả `409 revision_conflict` và không bao giờ ghi đè quyết định mới hơn.
- **Snapshot bất biến & Diff:** mỗi lần phân tích lại hoặc gọi bổ sung Vision AI tạo một dòng `analyses` mới; tab **Lịch sử** cho phép xem Diff rủi ro, cờ tín hiệu và ngưỡng Policy giữa bản cũ và bản mới.

## Cơ sở dữ liệu (SQLite WAL · Migration `0003`)

| Bảng | Dữ liệu |
| --- | --- |
| `workspace_policies` | Cấu hình Policy `local-v3` động của `local-workspace` (`vision_mode`, `auto_approve_low_risk`, các ngưỡng chất lượng & `dHash`) |
| `images` | JPEG canonical, `SHA-256`, `perceptual_hash` (`dHash`), `processing_state`/`stage`/`error`, `risk_score`, `priority`, quyết định hiện hành |
| `analysis_jobs` | Hàng đợi bền vững (`queued`/`running`/`done`/`failed`), `expected_revision`, `force_vision`, `attempts`, `lease_until` |
| `analyses` | Snapshot JSON bất biến kèm `qr`, `vision`, `pipeline_trace`, `routing_lane` (dùng `PersistedModel(extra="ignore")` tương thích snapshot cũ) |
| `review_events` | Lịch sử hành động (`queued`, `analyzed`, `reanalyzed`, `vision_escalated`, `auto_approved`, `reviewed`) kèm diff thay đổi và mã `analysis_id` |

## Ranh giới quy mô 1 node

Kiến trúc hiện tại đảm bảo đầy đủ các cam kết vận hành chuẩn thực tế trên 1 máy chủ cục bộ (vài trăm đến vài nghìn ảnh/giờ). Khi mở rộng lên nhiều người dùng hoặc hàng trăm nghìn ảnh/ngày, chỉ cần bổ sung lớp định danh bên ngoài và thay 3 miếng ghép hạ tầng mà giữ nguyên logic nghiệp vụ: **SQLite → PostgreSQL**, **BLOB ảnh → S3/R2 (tách quarantine bucket + presigned URL)** và **bảng `analysis_jobs` → SQS/Kafka + cụm worker độc lập**.
