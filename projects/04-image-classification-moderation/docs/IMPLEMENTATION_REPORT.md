# Báo cáo triển khai Repo 04 — Mây Lens (Phân loại & Kiểm duyệt ảnh)

Ngày cập nhật: 17/12/2026.

## Tóm tắt kết quả

| Hạng mục | Kết quả xác minh |
| --- | --- |
| Backend tests (`pytest`) | **34/34 đạt** (Auth/CSRF, RBAC 3 vai trò, chuẩn hóa EXIF/alpha, `dHash` blocklist, **OpenCV QR Detector**, **SQLite Async Job Queue `202` + Stale-Lease Crash Recovery**, **Safety-Aware Vision Gating + Manual Escalate**, **Phân 3 làn + Auto-approve Làn Xanh + Moderator override**, fallback quota `4006`, concurrency, CSV/JSON batch export) |
| Lint & Format (`ruff`) | `ruff check` và `ruff format --check` sạch (43 files) |
| Frontend tests & build | **12/12 đạt** (`vitest`), `vue-tsc --noEmit && vite build` thành công |
| Đánh giá đa tầng (`scripts/evaluate.py`) | **7/7 tình huống đạt** (4 ảnh mẫu thật qua chuẩn hóa/chất lượng/`dHash`, `dHash` blocklist trên bản resize/re-encode, **OpenCV QRCodeDetector**, và Policy động `blur_threshold=500`) |

## Chi tiết các mốc đã hoàn thành
- **M1 (Auth/RBAC):** Migration `0002_auth_policy_phash.py`, `Argon2id` + `DUMMY_HASH`, CSRF constant-time, 3 vai trò `uploader`/`moderator`/`admin`, CLI `create-user` và 3 tài khoản kiểm thử (`admin@may.vn`, `mod@may.vn`, `uploader@may.vn`).
- **M2 (Guardrails tức thì + Multimodal Vision AI):**
  - Gỡ bỏ hoàn toàn MobileNetV3/PyTorch khỏi luồng mặc định để tăng tốc Tầng 1 (<30 ms) và loại bỏ nhãn đoán lệch ImageNet.
  - [phash.py](../backend/src/image_review/providers/phash.py) (`dHash` 64-bit) phát hiện gần trùng & `blocklist_match`.
  - [qr.py](../backend/src/image_review/providers/qr.py) (`cv2.QRCodeDetector`) quét và trích nội dung mã QR ở Tầng 1.
  - [vision_client.py](../backend/src/image_review/providers/vision_client.py) kết nối **Cloudflare Llama 4 Scout Vision (`@cf/meta/llama-4-scout-17b-16e-instruct`)** nhận diện nội dung tiếng Việt, phân nhóm nghiệp vụ và đánh giá rủi ro với fallback an toàn cho mã lỗi `4006` và `5016`.
- **M3 (Async Queue, Safety-Aware Gating & 3-Lane Policy):**
  - Migration `0003_async_jobs_and_pipeline.py` tạo bảng `analysis_jobs` (Transactional Outbox + Lease/Retry + Crash Recovery) và các cột trạng thái xử lý trên `images`.
  - [jobs.py](../backend/src/image_review/services/jobs.py) chạy worker nền tách khỏi request upload (`202 Accepted` <100 ms), ghi `pipeline_trace` qua 4 tầng (Tầng 0 → 1 → 2 → 3).
  - [policy.py](../backend/src/image_review/domain/policy.py) triển khai `decide_vision_gating` (`safety_gated`, `strict_cost_gated`, `always`, `off`), `compute_routing_lane` (`red`/`yellow`/`green`) và tùy chọn `auto_approve_low_risk` (mặc định tắt, có audit `system_policy`).
- **M4 (Moderator Workstation):** Upload nhiều ảnh cùng lúc (1–10 ảnh), live polling hàng đợi tự dừng khi hoàn tất, thẻ **Pipeline Trace**, cảnh báo **Mã QR**, nút **Gọi Vision AI thủ công** (`POST /escalate-vision`), nút **Thử lại** khi job lỗi (`POST /retry`), **Blur Guard**, phím tắt `A`/`R`/`P`/`J`/`K`, **Snapshot Diff** và xuất CSV/JSON.
- **M6 (đang mở):** Cần bộ ảnh thực tế độc lập ngoài bộ mẫu để đo Precision/Recall/F1 và hiệu chỉnh ngưỡng Policy theo từng ngành hàng.
