# Kiến trúc Repo 12 — Mây Vision (Video Analytics & Zone Monitoring)

Ứng dụng kết hợp **Vue 3 + HTML5 Canvas vẽ 5 loại luật giám sát** với **FastAPI + Background JobManager**, **hệ sinh thái 6 bộ nhận diện/bám vết Vision (`YOLO11s/m + VelocityHybridMatcher`, `YOLO11s-Pose` 17 khớp xương, `FaceAnalyticsSession` ONNX offline, `ByteTrack`, `MotionCentroidTracker`)**, **tầng toán hình học 2D + Homography 4 góc + quy tắc chống báo động giả thuần Python**, **OpenCV + FFmpeg H.264**, **Cloudflare AI `Llama 3.3 70B`** và **SQLite (`video_analytics.sqlite3`, 4 migrations Alembic `0001`–`0004`)**.

## Các lớp

| Lớp | File chính | Trách nhiệm |
| --- | --- | --- |
| Vue & ROI Canvas | `frontend/src/App.vue`, `composables/useVisionWorkspace.ts`, `components/RoiCanvasEditor.vue`, `components/EventTimelinePanel.vue` | Kho video lọc theo 5 chế độ nghiệp vụ, upload MP4, xóa lẻ/xóa hết video & job, Canvas giữ tỉ lệ vẽ 5 loại luật (`tripwire_line`, `polygon_intrusion`, `speed_zone`, `fall_zone`, `face_zone`), trình phát Gốc ↔ AI Overlay, KPI tốc độ/té ngã/cảm xúc-tuổi, bấm sự kiện tua đúng giây và xuất `.md`/`.csv` |
| API & Bootstrap | `api/routes.py`, `main.py`, `cli.py` | REST endpoints (`/videos/upload`, `PATCH /videos/{id}/profile`, `DELETE /videos`, `/rules`, `/jobs`, `DELETE /jobs`, `/media`, `/snapshots`, `/export`), lắp ráp `create_app`, lifespan tắt worker nền an toàn và CLI khởi tạo DB qua 4 migration Alembic |
| Workspace & Jobs | `services/workspace.py`, `services/jobs.py` | Xác thực video tải lên, đổi hồ sơ nghiệp vụ, dọn tệp đĩa khi xóa video/job, điều phối hàng đợi phân tích nền không nghẽn API, cập nhật tiến độ `%` và xuất biên bản Markdown / CSV |
| Video Pipeline | `services/pipeline.py`, `providers/video_io.py` | Đọc video theo Frame Stride, tính vùng `focus_crop` ("Zoom vùng luật"), vẽ overlay khung/ID/quỹ đạo/`km/h`/khung xương 17 khớp/nhãn cảm xúc-tuổi/HUD, cắt ảnh bằng chứng JPEG và chuyển mã H.264 (`yuv420p + faststart`) bằng FFmpeg |
| Vision Tracker & AI Narrator | `providers/detector.py`, `providers/face_analyzer.py`, `providers/narrator.py`, `providers/sample_generator.py` | `YoloByteTrackProvider`, `VelocityHybridMatcher` (`lap.lapjv` dự đoán vận tốc + tỉ lệ phối cảnh), `_YoloPoseSession` (`YOLO11s-Pose`), `FaceAnalyticsSession` (`YuNet + HSEmotion + Age/Gender ONNX`), `MotionCentroidTracker`, sinh 3 video mẫu và `ShiftNarrator` (Cloudflare AI `Llama 3.3 70B` có lớp kiểm khớp số thật) |
| Domain Geometry & Rules | `domain/geometry.py`, `domain/rules.py`, `domain/schemas.py` | Điểm chân đế, `point_in_polygon`, `detect_line_crossing`, `HomographyCalibrator` đo tốc độ `km/h`, `analyze_pose_posture` phát hiện té ngã (góc thân + sụt chiều cao), `RuleEvaluationEngine` (bỏ phiếu lớp, Dwell Time có grace window `0.65s`, Cooldown, trung vị tuổi & cảm xúc chủ đạo) |
| SQLite Store | `repositories/store.py`, `repositories/models.py` | Giao dịch `BEGIN IMMEDIATE` cho 5 bảng (`videos`, `zone_rules`, `analysis_jobs`, `events`, `track_summaries`) với 4 migration (`0001_initial`, `0002_speed_analytics`, `0003_video_profile`, `0004_face_meta`), xóa lẻ/xóa sạch và reset workspace |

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
