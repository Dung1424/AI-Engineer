# Học Repo 04 theo đường đi của một bức ảnh

## Trước khi đọc code

Tải thử bộ 6 ảnh trong `backend/data/samples/test-cases/` lên `http://127.0.0.1:5178/` và quan sát:
1. Kéo thả cùng lúc 4 ảnh (`01` đến `04`) → giao diện nhận ngay lập tức (`202 Accepted`), worker nền chạy từng ảnh và tự cập nhật kết quả mà không cần F5.
2. Mở ảnh `02-anh-spam-ma-qr.jpg` → thấy ngay cảnh báo **Phát hiện mã QR** kèm link giải mã an toàn và cờ rủi ro từ **Cloudflare Llama 4 Scout Vision**.
3. Từ chối ảnh `05-anh-kien-truc-goc.jpg`, sau đó tải tiếp `06-anh-kien-truc-nen-lai-blocklist.jpg` (chỉ 15 KB, khác hoàn toàn SHA-256) → hệ thống tự bật **Blur Guard** và mở mục **`Chi tiết kỹ thuật`** sẽ thấy Tầng 0 dừng sớm, tiết kiệm 100% lượt gọi VLM.

## Thứ tự đọc code

Các đường dẫn backend tính từ `backend/src/image_review/`:

| Bước | File | Cần hiểu |
| --- | --- | --- |
| 1 | `domain/schemas.py` | Tách biệt `Quality`, `QRCodeResult`, `VisionAssessment`, `PipelineStep`, `Policy` và `PersistedModel` tương thích dữ liệu cũ |
| 2 | `providers/image_worker.py` & `providers/phash.py` | Chuẩn hóa JPEG canonical, xóa EXIF, đo độ sáng/độ nét và tính `dHash` 64-bit |
| 3 | `providers/qr.py` | Quét mã QR cục bộ trong `<30 ms` bằng OpenCV `QRCodeDetector` |
| 4 | `providers/vision_client.py` | Gọi Cloudflare Llama 4 Scout Vision, parse JSON có kiểm schema và fallback an toàn `4006`/`5016` |
| 5 | `domain/policy.py` | `decide_vision_gating` (Safety-Aware Gating), `evaluate` (tính `risk_score`, `priority`, `sensitive_blur`) và `compute_routing_lane` (3 làn) |
| 6 | `services/images.py` & `services/jobs.py` | Ranh giới Sync Ingestion (`<100 ms`, `202`) vs Async `AnalysisJobWorker` (lease, retry, crash recovery) |
| 7 | `repositories/images.py` & `models.py` | Transactional Outbox (`images` + `analysis_jobs`), optimistic locking `revision` và audit theo actor |
| 8 | `api/routes.py`, `api/auth_routes.py`, `main.py` | Biên HTTP, RBAC 3 vai trò, CSRF và vòng đời worker trong `lifespan` |
| 9 | `frontend/src/composables/useImages.ts` | Multi-upload, live polling tự dừng khi hết job, quản lý bản nháp và `409` |
| 10 | `AnalysisPanel`, `ImageGallery`, `ImageInspector`, `HistoryPanel` | UI tối giản hiển thị đúng thông tin cần thiết, gập chi tiết kỹ thuật vào `<details>`, Blur Guard và so sánh Diff |

## Theo một lần tải ảnh thật

Chọn ảnh → `api.upload()` → `POST /api/v1/images/upload` → kiểm CSRF & `SHA-256` trùng → Sync Ingest (chuẩn hóa JPEG + `dHash` Tầng 0) → ghi `images` + `analysis_jobs` trong cùng 1 transaction (trả `202`) → `AnalysisJobWorker` nhận job kèm lease → Tầng 1 subprocess đo chất lượng & quét QR → Tầng 2 `decide_vision_gating` gọi/bỏ qua Cloudflare Llama 4 Scout Vision → Tầng 3 `evaluate` + `compute_routing_lane` → lưu kết quả & `pipeline_trace` → UI tự poll và hiển thị.

## Bài thực hành gợi ý

1. Thử đổi `vision_mode` trong hộp thoại **Policy** (tài khoản `admin@may.vn`) giữa `An toàn thông minh`, `Tiết kiệm quota` và `Tắt Vision AI` để xem hành vi Gating thay đổi ra sao trong mục **Chi tiết kỹ thuật**.
2. Thử bật **Tự động duyệt Làn Xanh** rồi tải ảnh sạch `01-anh-sach-hoa-cuc.jpg`, xem lịch sử ghi `Tự động (Policy)`, sau đó dùng tài khoản `mod@may.vn` ghi đè quyết định.
3. Mở cùng 1 ảnh trên 2 tab trình duyệt, duyệt ở tab 1 rồi lưu ở tab 2 để quan sát `409 revision_conflict` bảo vệ dữ liệu.
4. Đăng nhập `uploader@may.vn` để kiểm chứng vai trò chỉ tải ảnh và xóa ảnh đang `pending`, bị chặn duyệt & chỉnh Policy (`403`).
