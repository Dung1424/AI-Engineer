# Đọc code theo luồng sử dụng — Mây Vision (Repo 12)

Đọc code theo đúng vòng đời của một video: từ lúc tải lên & vẽ 5 loại luật trên Canvas, chạy phân tích nền đa chế độ (YOLO11s/m Hybrid, YOLO11s-Pose, Face ONNX), lọc báo động giả cho tới lúc phát video overlay H.264 và bấm sự kiện tua đúng mốc giây.

## 1. Khởi động & Migration SQLite (4 phiên bản)

[scripts/dev.py](../scripts/dev.py) kiểm cổng `8022`/`5186`, gọi [cli.py](../backend/src/video_analytics/cli.py) chạy đủ 4 migration Alembic (`0001_initial` → `0002_speed_analytics` → `0003_video_profile` → `0004_face_meta`), tự dựng 3 video CCTV mẫu H.264 bằng [sample_generator.py](../backend/src/video_analytics/providers/sample_generator.py), rồi bật đồng thời FastAPI và Vite.

Trong [main.py](../backend/src/video_analytics/main.py), `create_app` ghép `Settings` → `Store` → `YoloByteTrackProvider` → `ShiftNarrator` → `VideoAnalysisPipeline` → `JobManager` → `WorkspaceService` và dọn worker nền an toàn qua `lifespan`.

## 2. Tải video, tách 5 chế độ nghiệp vụ & vẽ 5 loại luật

- [useVisionWorkspace.ts](../frontend/src/composables/useVisionWorkspace.ts) + [api.ts](../frontend/src/services/api.ts): tải file `.mp4` kèm `analytics_profile` (`traffic`, `people`, `mixed`, `fall_safety`, `face_analytics`), đổi chế độ qua `PATCH /api/videos/{id}/profile`, và hỗ trợ xóa lẻ/xóa sạch kho video hoặc lịch sử job.
- [workspace.py](../backend/src/video_analytics/services/workspace.py): đọc metadata video bằng OpenCV, trích poster sáng rõ, gắn luật khởi tạo phù hợp chế độ và dọn sạch file media/snapshot trên đĩa khi người dùng xóa video hoặc job.
- [RoiCanvasEditor.vue](../frontend/src/components/RoiCanvasEditor.vue): giữ đúng tỉ lệ khung hình (cả 16:9 ngang lẫn 9:16 dọc), chuyển tọa độ click sang `[0..1]`, vẽ mũi tên `IN` cho vạch đếm và 4 đỉnh đánh số `1–4` cho vùng đo tốc độ Homography rồi kiểm định bằng Pydantic strict trong [schemas.py](../backend/src/video_analytics/domain/schemas.py).

## 3. Phân tích nền & 6 bộ động cơ nhận diện / bám vết

Theo luồng từ [routes.py](../backend/src/video_analytics/api/routes.py) → [jobs.py](../backend/src/video_analytics/services/jobs.py) (`asyncio.to_thread`) → [pipeline.py](../backend/src/video_analytics/services/pipeline.py):

1. **Zoom vùng luật (`compute_focus_crop`):** trong [detector.py](../backend/src/video_analytics/providers/detector.py), nếu người dùng bật `focus_crop`, pipeline cắt vùng bao quanh các luật đã vẽ để dồn toàn bộ độ phân giải đầu vào của YOLO vào đúng khu vực cần quan sát.
2. **Xe chạy nhanh (`VelocityHybridMatcher`):** giải bài toán ghép cặp Hungary (`lap.lapjv`) kết hợp IoU + dự đoán vận tốc + tỉ lệ phối cảnh để giữ nguyên `track_id` ngay cả khi xe chạy nhanh làm `IoU = 0`.
3. **Té ngã 17 khớp xương (`_YoloPoseSession`):** chạy `yolo11s-pose.pt` trên Apple MPS GPU lấy 17 khớp xương COCO cho mỗi người.
4. **Đa khuôn mặt offline ONNX (`FaceAnalyticsSession`):** mở [face_analyzer.py](../backend/src/video_analytics/providers/face_analyzer.py) để xem cách YuNet bắt đồng thời nhiều mặt `>= 20px`, cắt **khung sát mặt (`pad_ratio=0.04`)** cho batch HSEmotion 8 cảm xúc để tránh nhiễu nền/áo và cắt **khung rộng (`pad_ratio=0.20`)** giữ ngữ cảnh đầu/tóc cho Age/Gender GoogLeNet.

## 4. Tầng toán hình học, Homography tốc độ & lọc báo động giả

- [geometry.py](../backend/src/video_analytics/domain/geometry.py): `bbox_footpoint`, `point_in_polygon` (Ray-Casting), `detect_line_crossing` (cắt vạch có hướng In/Out) và `HomographyCalibrator` tính ma trận phối cảnh `3×3` quy đổi mặt đường sang mét thực.
- [rules.py](../backend/src/video_analytics/domain/rules.py):
  - `analyze_pose_posture`: phát hiện cả **ngã ngang** (góc vai–hông) lẫn **ngã hướng thẳng camera** (sụt chiều cao sát mặt sàn) mà không báo nhầm khi ngồi ghế.
  - `RuleEvaluationEngine`: bỏ phiếu lớp theo trọng số độ tin cậy, lọc track nhiễu 1–2 khung hình, tính tốc độ trượt làm mượt EMA, đo Dwell Time kèm cửa sổ chịu che khuất `0.65s`, Cooldown chống spam, và tổng hợp `median_age` + `dominant_emotion` + `sentiment` nhất quán trong `TrackMemory.face_meta()`.

## 5. Overlay H.264, Snapshot bằng chứng & Tóm tắt Llama 3.3 70B

- [video_io.py](../backend/src/video_analytics/providers/video_io.py): `draw_analytics_overlay` vẽ hộp màu theo trạng thái, quỹ đạo, nhãn `km/h`, khung xương 17 khớp, nhãn cảm xúc/tuổi và thanh HUD (`IN/OUT`, `ALERTS`, `OVER_SPD`, `FALLS`, `EMO_ALERTS`); `save_event_snapshot` cắt ảnh bằng chứng JPEG; `transcode_to_h264_mp4` chuyển mã `libx264 + yuv420p + faststart` phát mượt trên mọi trình duyệt.
- [narrator.py](../backend/src/video_analytics/providers/narrator.py): gọi Cloudflare AI `Llama 3.3 70B` chỉ từ JSON metrics tổng hợp, kèm lớp hậu kiểm đối chiếu số liệu thật và fallback về bản xác định offline nếu mô hình báo sai số tổng.
- [EventTimelinePanel.vue](../frontend/src/components/EventTimelinePanel.vue) + [App.vue](../frontend/src/App.vue): hiển thị ảnh bằng chứng, bảng KPI tốc độ/té ngã/cảm xúc-tuổi ẩn danh và phát sự kiện `seek` tua thẳng video tới đúng giây vi phạm.

## Đọc test để nắm hợp đồng bảo vệ

| File test | Hành vi được bảo vệ |
| --- | --- |
| [test_video_analytics.py](../backend/tests/test_video_analytics.py) | 11 bài test: hình học 2D, Dwell Time/Cooldown, Homography tốc độ, té ngã 17 khớp, tổng hợp tuổi/cảm xúc đa khuôn mặt, đổi profile, xóa lẻ/xóa sạch, upload MP4, export `.md`/`.csv` và mock Cloudflare AI |
| [VisionUI.test.ts](../frontend/src/components/VisionUI.test.ts) | Giao diện Canvas ROI, dòng sự kiện và chuyển đổi chế độ hiển thị |
| [evaluate.py](../scripts/evaluate.py) | Đánh giá tự động 5 kịch bản chuẩn (Cửa hàng bán lẻ, Cổng bãi xe, Kho hàng giờ cao điểm và bộ lọc báo động giả) |
