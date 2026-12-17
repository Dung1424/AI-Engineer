# Repo 04 · Mây Lens — Phân loại và Kiểm duyệt ảnh (Moderation Workstation)

Hệ thống phân loại và kiểm duyệt hình ảnh theo kiến trúc **Multimodal Trust & Safety** gồm **Vue 3 + TypeScript**, **FastAPI**, **SQLAlchemy/SQLite**, **Alembic**, **Perceptual Hash (`dHash`)**, **OpenCV QR Detector**, **Cloudflare Llama 4 Scout Vision** và adapter **NSFW local** tùy chọn.

**Mở ứng dụng:** [Giao diện local](http://127.0.0.1:5178/) · [API và schema](http://127.0.0.1:8013/api/docs). Chỉ hoạt động khi server đang chạy.

## Những gì dự án đã hoàn thiện (M1–M5+)

1. **Tài khoản, phân quyền RBAC 3 vai trò & kiểm toán theo actor (M1):**
   - Đăng ký/đăng nhập bằng `Argon2id` + `DUMMY_HASH`, session cookie `HttpOnly`/`SameSite=Strict`, chống CSRF (`Origin` + `X-CSRF-Token` constant-time) xoay theo phiên.
   - Ba vai trò trong cùng kho: **Admin** (toàn quyền + quản lý nhóm + chỉnh ngưỡng Policy), **Moderator** (duyệt/từ chối/phân tích lại/leo thang gọi Vision AI/xuất báo cáo hàng loạt), **Uploader** (tải ảnh và xóa ảnh đang `pending`; bị chặn duyệt, phân tích lại và chỉnh Policy `403`).
   - Mọi sự kiện `review_events` đều ghi `actor_email`, `actor_role`, `analysis_id` và chống ghi đè bằng `revision` (`409 revision_conflict`).

2. **Kiến trúc Async Job Queue bền vững + Phễu kiểm duyệt 4 tầng (Tầng 0 → 3):**
   - **Sync Ingestion (`202 Accepted` <100 ms):** Chuẩn hóa JPEG/xóa EXIF, chặn ảnh bom giải nén, chống trùng `SHA-256`, tính `dHash` 64-bit và đối chiếu **Tầng 0 Blocklist** ngay lập tức (bật sẵn Blur Guard nếu trùng ảnh bị từ chối), rồi ghi `images` + `analysis_jobs` trong **cùng 1 SQLite transaction** (Transactional Outbox).
   - **SQLite Persistent Worker (Lease, Retry & Crash Recovery):** Chạy nền theo hàng đợi `analysis_jobs`, tự thu hồi job bị gián đoạn quá hạn lease khi server khởi động lại, hỗ trợ kéo thả 1–10 ảnh liên tiếp không đơ UI và nút **Thử lại** khi job lỗi.
   - **Tầng 1 (Local Fast Triage <30 ms, không cần PyTorch):** Đo chất lượng ảnh (mờ/tối/cháy sáng/nhỏ), **quét mã QR cục bộ (`cv2.QRCodeDetector`)** bóc nội dung dạng văn bản an toàn, và tùy chọn model NSFW local.
   - **Tầng 2 (Safety-Aware Vision Gating → Cloudflare Llama 4 Scout Vision):** Hỗ trợ 4 chế độ `vision_mode` (`safety_gated`, `strict_cost_gated`, `always`, `off`), dừng sớm ở Blocklist/ảnh lỗi nặng để tiết kiệm quota, không tạo "an toàn giả" khi thiếu local NSFW, có nút **Gọi Vision AI thủ công (Manual Escalate)** và tự fallback an toàn khi lỗi mạng hoặc hết quota ngày `4006`.
   - **Tầng 3 (Policy động `local-v3` & Phân 3 làn Đỏ / Vàng / Xanh):** Tính `risk_score` (0–100), `priority`, phân làn `red` / `yellow` / `green`, tùy chọn **tự động duyệt Làn Xanh (`auto_approve_low_risk`, mặc định tắt)** ghi dấu `actor_role="system_policy"` và luôn cho phép Moderator ghi đè.

3. **Giao diện Moderator Workstation & Pipeline Trace (M4):**
   - Hiển thị trực quan **Pipeline Trace** (từng tầng mất bao nhiêu ms, lý do gọi/bỏ qua VLM), thẻ **cảnh báo mã QR**, **Blur Guard** bảo vệ kiểm duyệt viên, cập nhật trạng thái hàng đợi live không cần F5, **phím tắt duyệt nhanh** (`A`/`R`/`P`/`J`/`K`), **so sánh Diff** snapshot và xuất **JSON/CSV (UTF-8 BOM)**.

## Cài đặt và chạy nhanh

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/04-image-classification-moderation/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp -n .env.example .env
image-review init-db
```

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/04-image-classification-moderation/frontend
npm ci
```

Chạy cả backend (`8013`) và frontend (`5178`):

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/04-image-classification-moderation
python3 scripts/dev.py
```

## Kiểm thử & đánh giá đa tầng

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/04-image-classification-moderation/backend
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check src tests migrations ../scripts
.venv/bin/python -m ruff format --check src tests migrations ../scripts
cd ../frontend
npm test && npm run build
cd ..
backend/.venv/bin/python scripts/evaluate.py
```

Xem thêm [IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md), [IMPLEMENTATION_REPORT.md](docs/IMPLEMENTATION_REPORT.md), [ARCHITECTURE.md](docs/ARCHITECTURE.md), [API.md](docs/API.md) và [MODEL_SETUP.md](docs/MODEL_SETUP.md).
