# Kế hoạch Mây Vision — Repo 12
Bản chỉnh sau review: 2
Trạng thái: **Bản Hệ thống Phân tích Video & Giám sát Khu vực đa chế độ (5 chế độ nghiệp vụ: Giao thông + Homography tốc độ km/h, Người & Vùng cấm, Tổng hợp, An toàn Té ngã YOLO11s-Pose 17 khớp xương, Cảm xúc & Tuổi đa khuôn mặt ONNX; YOLO11s/m + VelocityHybridMatcher trên Apple MPS GPU; Cloudflare AI Llama 3.3 70B) đã triển khai M0–M5 và M7; M6 kết nối luồng camera sống RTSP/Webcam thời gian thực & cảnh báo đẩy Telegram/Webhook còn mở**

## 1. Đích đến của bản đầu tiên
Mây Vision là hệ thống **Computer Vision Video Analytics đa chế độ** chạy hoàn toàn cục bộ trên máy cá nhân (Apple M1 8GB RAM, tăng tốc Apple MPS GPU cho YOLO và ONNX Runtime CPU cho phân tích đa khuôn mặt), tách rõ **5 chế độ nghiệp vụ** (*Giao thông*, *Người & An ninh*, *Tổng hợp*, *An toàn Té ngã*, *Cảm xúc & Tuổi đa khuôn mặt*), cho phép chọn **3 video mẫu CCTV H.264** hoặc **tải lên video `.mp4` thật**, vẽ trực tiếp **5 loại luật hình học** (*Vùng cấm*, *Vạch đếm có hướng*, *Vùng đo tốc độ 4 góc Homography*, *Vùng giám sát té ngã*, *Vùng cảm xúc & tuổi*) bằng chuột trên HTML5 Canvas, chạy phân tích nền bằng **YOLO11s/m + VelocityHybridMatcher**, **YOLO11s-Pose (17 khớp xương)**, **FaceAnalyticsSession ONNX (`YuNet + HSEmotion + Age/Gender`)** hoặc **Motion Centroid Tracker**, lọc báo động giả bằng **Dwell Time có grace window & Cooldown**, cắt ảnh bằng chứng JPEG, xuất video overlay H.264 phát mượt trên trình duyệt, bấm sự kiện tua đúng mốc giây, xóa lẻ/xóa sạch kho dữ liệu và xuất báo cáo Markdown / CSV.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Xử lý video `.mp4/.mov/.avi/.mkv/.webm` cục bộ (tối đa 80 MB) với 5 hồ sơ nghiệp vụ (`traffic`, `people`, `mixed`, `fall_safety`, `face_analytics`), quản lý xóa lẻ/xóa sạch video & lịch sử job | Kết nối trực tiếp luồng camera IP thời gian thực qua RTSP / MediaMTX / WebRTC 24/7 nhiều kênh song song |
| 6 bộ động cơ nhận diện & bám vết: **YOLO11s/m + VelocityHybridMatcher** (`lap.lapjv` chống đứt ID khi `IoU = 0`, hỗ trợ `focus_crop`), **YOLO11s-Pose** (17 khớp xương té ngã), **FaceAnalyticsSession ONNX** (YuNet + HSEmotion + Age/Gender ẩn danh), **ByteTrack** và **MotionCentroidTracker** | Fine-tune mô hình nhận diện chuyên biệt (mũ bảo hộ PPE, biển số xe Việt Nam ANPR) và triển khai TensorRT / DeepStream trên cụm GPU |
| Toán hình học thuần Python: điểm chân đế, Ray-Casting Point-in-Polygon, cắt vạch có hướng In/Out, **Homography 4 góc đo tốc độ `km/h`**, phân tích tư thế té ngã (góc thân + sụt chiều cao sát sàn), lọc báo động giả bằng Dwell Time (`0.65s` grace window) & Cooldown, ổn định trung vị tuổi & cảm xúc chủ đạo theo `track_id` | Bộ phân loại hành động theo chuỗi thời gian (ST-GCN / Temporal MLP) cho té ngã góc che khuất nặng và Face Quality Gate + Auto-Blur xuất video ẩn danh |
| Xuất video overlay H.264 (`libx264 + yuv420p + faststart`) qua FFmpeg, chụp ảnh bằng chứng JPEG, tóm tắt ca trực bằng **Cloudflare AI `Llama 3.3 70B`** có lớp kiểm khớp số thật (kèm bản xác định offline) và xuất `.md` / `.csv` / `.json` | Gửi cảnh báo đẩy tức thời qua Telegram / Zalo / Webhook kèm Ring Buffer cắt clip 10 giây khi xảy ra sự cố |
| Giao diện Vue 3 Trạm giám sát 3 cột: lọc kho video theo 5 chế độ, HTML5 Canvas giữ tỉ lệ khung hình vẽ 5 loại luật, trình phát đối chiếu Gốc ↔ AI Overlay, KPI tốc độ / té ngã / cảm xúc-tuổi, bấm sự kiện tua đúng giây và biểu đồ mật độ | Phân quyền đa ca trực, vòng lặp gắn nhãn `Đúng / Báo nhầm` và lưu trữ video dài ngày trên Object Storage (S3/MinIO) |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Trạm Video Analytics đa chế độ dùng thật | SQLite 5 bảng (4 migrations `0001`–`0004`), 3 video mẫu H.264, upload MP4 kèm 5 chế độ nghiệp vụ, xóa lẻ/xóa sạch video & job, HTML5 Canvas vẽ 5 loại luật, `VelocityHybridMatcher` + `focus_crop`, `HomographyCalibrator` đo tốc độ `km/h`, `YOLO11s-Pose` té ngã, `FaceAnalyticsSession` ONNX đa khuôn mặt, `RuleEvaluationEngine`, `JobManager`, xuất H.264 + snapshot, tóm tắt `Llama 3.3 70B` & xuất `.md`/`.csv` | Stream RTSP/WebRTC trực tiếp 24/7, Ring Buffer cắt clip sự cố, mô hình PPE/ANPR chuyên biệt và cảnh báo Telegram |
| Kiểm chứng & bàn giao | Toàn bộ `ruff`, `pytest` (11/11 tests gồm Homography, Pose Fall, Face Analytics, Delete), `scripts/evaluate.py` (5/5 ca), Vitest + `vue-tsc && vite build`, kiểm chứng khung hình thực tế trên video cao tốc 6 làn, UR Fall Dataset và lớp học đa khuôn mặt | Đánh giá MOTA/IDF1 trên luồng camera RTSP đa điều kiện ánh sáng (M6) |

### Một hành trình để nghiệm thu
1. Chạy `python3 scripts/dev.py` để tự chạy đủ 4 migration SQLite (`0001`–`0004`), khởi động đồng thời **FastAPI (`8022`)** và **Vue 3 (`5186`)**, rồi mở thẳng **http://127.0.0.1:5186/**.
2. Ở cột trái **Kho Video**, bấm qua 5 tab chế độ (**Giao thông**, **Người**, **Tổng hợp**, **Té ngã**, **Cảm xúc**) để xem danh sách video đã tách đúng nghiệp vụ (và thử đổi chế độ hoặc xóa lẻ 1 job thử nghiệm).
3. Chọn 1 video **Giao thông** (như cao tốc nhiều làn) → mở tab **Vẽ luật trên Canvas** kiểm tra **Vùng đo tốc độ 4 góc (`speed_zone`)** → bật `YOLO11s Hybrid` + `Zoom vùng luật` → chạy phân tích và kiểm tra tốc độ trung bình/tối đa (`km/h`) cùng cảnh báo vượt tốc.
4. Chuyển sang tab **Té ngã** → chọn video thực tế (UR Fall / té ngã trong phòng) → chạy `YOLO11s-Pose` để xem khung xương 17 khớp, cảnh báo `FALL ALERT` kèm ảnh bằng chứng và bấm sự kiện để video tự tua đúng mốc giây té ngã.
5. Chuyển sang tab **Cảm xúc** → chọn video **Lớp học nhiều học viên** hoặc **Cặp đôi** → chạy `face_onnx` (YuNet + HSEmotion + Age/Gender) để xem khung màu cảm xúc từng khuôn mặt, trung vị tuổi, giới tính và bảng thống kê ẩn danh.
6. Kiểm tra **Tóm tắt ca giám sát** (`Llama 3.3 70B` bám đúng số liệu thật), tải **Báo cáo (.md)** và **Sự kiện (.csv)**, hoặc thử tải lên 1 file `.mp4` bất kỳ từ máy để chạy thử ngay.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue 3 + HTML5 Canvas (5 chế độ nghiệp vụ, Vẽ 5 loại luật, Video Player, Timeline Seek)"] --> API["FastAPI REST API (cổng 8022, local-workspace)"]
  API --> WS["WorkspaceService"]
  WS --> JM["JobManager (Background Worker & Progress Polling)"]
  JM --> PL["VideoAnalysisPipeline (Stride + Focus Crop + Overlay + Snapshot + FFmpeg H.264)"]
  PL --> DET["YoloByteTrackProvider (YOLO11s/m Hybrid, YOLO11s-Pose, MotionTracker)"]
  PL --> FACE["FaceAnalyticsSession (YuNet + HSEmotion + Age/Gender ONNX)"]
  PL --> RUL["RuleEvaluationEngine (ROI, Tripwire, Homography km/h, Pose Fall, Face Stats)"]
  JM --> NAR["ShiftNarrator (Cloudflare Llama 3.3 70B / Deterministic Guard)"]
  WS --> DB[("video_analytics.sqlite3: 5 bảng + Migrations 0001-0004")]
  JM --> DB
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue & ROI Canvas | Giao diện trạm giám sát 3 cột (`App.vue`, `RoiCanvasEditor`, `EventTimelinePanel`), lọc 5 chế độ nghiệp vụ, xóa lẻ/xóa sạch video & job, vẽ 5 loại luật chuẩn hóa `[0..1]`, phát video Gốc ↔ AI Overlay, hiển thị KPI tốc độ/té ngã/cảm xúc-tuổi và tua đúng giây sự kiện | Không chạy suy luận Vision trên trình duyệt và không tự tính toán vượt qua API |
| API & Bootstrap | Khai báo REST (`/api/workspace`, `/videos/upload`, `PATCH /videos/{id}/profile`, `DELETE /videos`, `/rules`, `/jobs`, `DELETE /jobs`, `/media`, `/snapshots`, `/export`), lắp ráp `create_app`, kiểm lỗi `AppError` và lifespan đóng job nền an toàn | Không chạy OpenCV/YOLO/ONNX trực tiếp trong HTTP handler đồng bộ |
| Workspace & Jobs | `WorkspaceService` xác thực file upload theo hồ sơ nghiệp vụ, dọn tệp đĩa khi xóa video/job, xuất báo cáo Markdown/CSV; `JobManager` đẩy pipeline nặng sang luồng nền `asyncio.to_thread` cập nhật tiến độ `%` | Không khóa event loop khi giải mã video hoặc chạy suy luận AI |
| Video Pipeline | `VideoAnalysisPipeline` lấy mẫu Frame Stride, cắt `focus_crop`, ghép detector / `FaceAnalyticsSession` + `RuleEvaluationEngine`, gọi `video_io.py` vẽ overlay (hộp, quỹ đạo, `km/h`, khung xương 17 khớp, cảm xúc/tuổi, HUD), chụp ảnh bằng chứng JPEG và chuyển mã H.264 bằng FFmpeg | Thuần xử lý khung hình và tạo tệp media, không phụ thuộc FastAPI |
| Vision Tracker & AI Narrator | `YoloByteTrackProvider` nạp `YOLO11s/m + VelocityHybridMatcher` (Apple MPS GPU), `_YoloPoseSession` (17 khớp xương), `MotionCentroidTracker`; `FaceAnalyticsSession` chạy ONNX `YuNet + HSEmotion + Age/Gender`; `ShiftNarrator` tóm tắt ca trực bằng `Llama 3.3 70B` có lớp kiểm khớp số thật | `ShiftNarrator` chỉ đọc JSON kết quả đã tính và luôn kiểm khớp số thật, tuyệt đối không bịa số sự kiện |
| Domain Geometry & Rules | `geometry.py` (`bbox_footpoint`, `point_in_polygon`, `detect_line_crossing`, `HomographyCalibrator`), `rules.py` (`analyze_pose_posture`, `RuleEvaluationEngine` quản lý Dwell Time + grace window, Cooldown, tốc độ `km/h`, té ngã, trung vị tuổi & cảm xúc chủ đạo) và `schemas.py` strict Pydantic | Thuần Python xác định (kèm NumPy/OpenCV nhỏ cho ma trận Homography), không phụ thuộc DB hay mạng |
| SQLite Store | `Store` quản lý 5 bảng (`videos`, `zone_rules`, `analysis_jobs`, `events`, `track_summaries`) qua 4 migrations (`0001`–`0004`) với giao dịch `BEGIN IMMEDIATE`, xóa lẻ/xóa sạch, seed 3 video mẫu và reset workspace | Không chạy suy luận model hoặc FFmpeg trong lúc giữ khóa ghi DB |

## 3. Các mốc
### M0 — Khung dự án, SQLite 5 bảng (Migrations 0001–0004) & 3 Video mẫu CCTV H.264
**Trạng thái:** completed — Khởi tạo `projects/12-video-analytics`, Python 3.12 venv (`ultralytics`, `onnxruntime`, `opencv-python-headless`, `lap`, `fastapi`), 4 migration Alembic (`0001_initial`, `0002_speed_analytics`, `0003_video_profile`, `0004_face_meta`) cho 5 bảng và `sample_generator.py` dựng sẵn 3 kịch bản video H.264 + ảnh poster.

- `scripts/dev.py` tự chạy đủ 4 migration, seed 3 video mẫu và bật trọn bộ API (`8022`) + Web (`5186`).

**Qua mốc:** `video-analytics init-db` và `GET /api/health/ready` trả `200 OK` cùng đủ 3 video mẫu và schema mới nhất. Commit dự kiến: `feat(video-analytics): complete m0`.

### M1 — Toán hình học 2D, Homography tốc độ km/h, Tư thế té ngã & Bộ luật chống báo động giả
**Trạng thái:** completed — Xây dựng `geometry.py` (`bbox_footpoint`, `point_in_polygon`, `detect_line_crossing`, `HomographyCalibrator` chiếu 4 góc mặt đường sang mét thực) và `rules.py` (`analyze_pose_posture` phát hiện ngã ngang & ngã hướng camera, `RuleEvaluationEngine` có bỏ phiếu lớp, Dwell Time kèm cửa sổ chịu che khuất `0.65s`, Cooldown, đo tốc độ EMA, trung vị tuổi & cảm xúc chủ đạo).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Tách biệt hoàn toàn khỏi mô hình Vision để dễ kiểm thử đơn vị và dùng chung cho cả 5 chế độ nghiệp vụ.

**Qua mốc:** Toàn bộ unit test cho Geometry, Homography, Pose Fall, Face Aggregation và Dwell Time/Cooldown xanh 100%. Commit dự kiến: `feat(video-analytics): complete m1`.

### M2 — 6 Bộ bám vết Vision (YOLO11s/m Hybrid, YOLO11s-Pose, Face ONNX, Motion) & Video Overlay H.264
**Trạng thái:** completed — Tích hợp `YoloByteTrackProvider` (tự tăng tốc Apple MPS GPU), `VelocityHybridMatcher` (`lap.lapjv` chống mất ID khi xe chạy nhanh `IoU = 0`) + `compute_focus_crop`, `_YoloPoseSession` (17 khớp xương), `FaceAnalyticsSession` (`YuNet + HSEmotion + Age/Gender` 100% offline ONNX với khung cắt sát mặt cho cảm xúc), `MotionCentroidTracker` và `VideoAnalysisPipeline` xuất H.264 + snapshot.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Kiểm chứng trực quan khung hình trên video cao tốc 6 làn, UR Fall Dataset và lớp học nhiều khuôn mặt.

**Qua mốc:** `scripts/evaluate.py` chạy xanh 5/5 kịch bản và xác minh trực quan cả 3 bài toán nâng cao (tốc độ `km/h`, té ngã 17 khớp, cảm xúc & tuổi đa khuôn mặt). Commit dự kiến: `feat(video-analytics): complete m2`.

### M3 — Background JobManager, REST API 5 chế độ, Quản lý Xóa & Tóm tắt Llama 3.3 70B
**Trạng thái:** completed — Xây dựng `JobManager` chạy nền cập nhật tiến độ `%`, đầy đủ REST API gồm upload MP4 theo `analytics_profile`, `PATCH /api/videos/{id}/profile`, xóa lẻ & xóa sạch `DELETE /api/videos` / `DELETE /api/jobs` kèm dọn đĩa, `ShiftNarrator` nâng cấp lên Cloudflare AI `Llama 3.3 70B` có lớp kiểm khớp số thật và xuất `.md` / `.csv` / `.json`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- API không bị chặn khi phân tích video dài và đảm bảo bản tóm tắt AI không bao giờ lệch số liệu thực tế.

**Qua mốc:** `11 / 11` pytest backend (gồm API E2E, delete single/bulk, profile, speed, pose fall và multi-face) xanh 100%. Commit dự kiến: `feat(video-analytics): complete m3`.

### M4 — Giao diện Vue 3 Trạm giám sát 5 chế độ & HTML5 Canvas vẽ 5 loại luật
**Trạng thái:** completed — Xây dựng giao diện tối hiện đại 3 cột với thanh lọc 5 chế độ nghiệp vụ, 2 danh sách cuộn độc lập (Kho video + Lịch sử job có xác nhận xóa 2 bước), **HTML5 Canvas giữ đúng tỉ lệ khung hình** vẽ 5 loại luật (có mũi tên `IN` và tứ giác 4 góc Homography), trình phát Video Gốc ↔ AI Overlay, bảng KPI tốc độ / té ngã / cảm xúc-tuổi ẩn danh và dòng sự kiện bấm tua đúng mốc giây.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Chuyển mượt giữa 5 chế độ nghiệp vụ mà không lẫn lộn cấu hình xe cộ, người, té ngã hay khuôn mặt.

**Qua mốc:** `2/2` Vitest và `vue-tsc --noEmit && vite build` xanh hoàn toàn. Commit dự kiến: `feat(video-analytics): complete m4`.

### M5 — Kiểm thử tự động toàn luồng & Nghiệm thu trực quan trên video CCTV thực tế
**Trạng thái:** completed — Xác minh đồng bộ `ruff`, `pytest` (`11/11`), `evaluate.py` (`5/5`), `vitest`, `vite build`, kiểm thử trình duyệt thật (`http://127.0.0.1:5186/`) và soi khung hình đầu ra thực tế cho cao tốc 6 làn (`vehicles-2.mp4`), 6 clip té ngã thực tế (`UR Fall`), và 3 clip đa khuôn mặt (`face-male-female`, `classroom-multi`, `face-walking-multi`).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Sửa triệt để các lỗi phát hiện qua nghiệm thu thực tế (cắt sát mặt cho HSEmotion giảm báo động giả từ 10 xuống 2, đồng bộ `sentiment`, bổ sung `EMO_ALERTS` trên HUD, khắc phục vỡ layout khi danh sách dài).

**Qua mốc:** Toàn bộ test tự động, kiểm thử trình duyệt thật và nghiệm thu video CCTV thực tế đều xanh 100%. Commit dự kiến: `feat(video-analytics): complete m5`.

### M6 — Luồng Camera sống (RTSP / Webcam) thời gian thực & Cảnh báo đẩy Webhook/Telegram
**Trạng thái:** in_progress — Chờ mở rộng sang nguồn camera sống 24/7 (`LatestFrameGrabber` chống dồn hàng đợi, MediaMTX relay RTSP → WebRTC, Ring Buffer cắt clip sự cố 10 giây, đo MOTA/IDF1 trong nhiều điều kiện ánh sáng, Face Quality Gate + Auto-Blur xuất video ẩn danh và cảnh báo đẩy Telegram/Webhook dưới 2 giây).

- Giữ nguyên `RuleEvaluationEngine`, 5 chế độ nghiệp vụ và hệ tọa độ chuẩn hóa `[0..1]` khi chuyển từ video file sang luồng camera sống.

**Qua mốc:** Xử lý ổn định luồng RTSP/Webcam >= 10 FPS liên tục với độ trễ `< 300ms`, độ chính xác đếm Vào/Ra >= 93% và cảnh báo đẩy về dưới 2 giây. Commit dự kiến: `feat(video-analytics): complete m6`.

### M7 — Đồng bộ tài liệu, sơ đồ kiến trúc và bản đồ code lên App học (Hoàn thiện 12/12 Repo)
**Trạng thái:** completed — Hoàn thiện trọn bộ README, Kiến trúc, API, Kế hoạch (bản 2), Báo cáo triển khai và đồng bộ đầy đủ 5 tab của Repo 12 (`12-video-analytics`) lên ứng dụng học tập AI Path khớp 100% với 5 chế độ nghiệp vụ hiện tại.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Hoàn thiện 12/12 dự án có đủ 5 tab Blueprint tương tác trên ứng dụng học tập AI Path.

**Qua mốc:** Toàn bộ test và build của `learning-app` xanh 100% với 12/12 repo. Commit dự kiến: `feat(video-analytics): complete m7`.
