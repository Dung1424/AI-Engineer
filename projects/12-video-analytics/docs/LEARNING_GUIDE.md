# Học Repo 12 từ đầu — Hệ thống Video Analytics đa chế độ

Mục tiêu của Repo 12 là giúp bạn hiểu trọn vẹn sự khác nhau giữa **phân loại một bức ảnh tĩnh** với **phân tích chuỗi video chuyển động thực tế**, và lý do vì sao một hệ thống camera AI chuyên nghiệp phải tách rõ các chế độ nghiệp vụ.

## Buổi 1 — Vì sao Detection thôi chưa đủ mà phải có Tracking?

Nếu chỉ chạy YOLO trên từng khung hình ở tốc độ 30 FPS, một người đi qua cửa mất 2 giây sẽ bị đếm thành **60 người**. Vì vậy mọi hệ thống Video Analytics đều cần **Multi-Object Tracking** để gán một `track_id` duy nhất xuyên suốt nhiều khung hình.

- Mở [detector.py](../backend/src/video_analytics/providers/detector.py) để so sánh `MotionCentroidTracker`, `ByteTrack` và **`VelocityHybridMatcher`**.
- Điểm đặc biệt của `VelocityHybridMatcher`: khi xe chạy rất nhanh trên cao tốc, hộp của xe ở khung hình `t` và khung hình `t+1` có thể **không còn giao nhau (`IoU = 0`)**. Bộ khớp kết hợp dự đoán vận tốc + tỉ lệ phối cảnh và giải bài toán ghép tối ưu Hungary (`lap.lapjv`) để không làm đứt mã xe.

## Buổi 2 — Toán hình học CCTV: Footpoint, Vùng cấm & Homography tốc độ `km/h`

Mở [geometry.py](../backend/src/video_analytics/domain/geometry.py) để nắm 4 phép toán lõi:
1. **Điểm chân đế (`bbox_footpoint`):** lấy điểm giữa cạnh đáy khung (nơi bàn chân hoặc bánh xe chạm mặt sàn) thay vì tâm hình hộp để tránh báo nhầm khi đầu người che lấn sang vùng kế bên.
2. **Tọa độ chuẩn hóa `[0..1]`:** mọi đa giác và vạch đếm đều lưu theo tỉ lệ từ `0` đến `1` để luật vẽ trên ảnh poster nhỏ vẫn khớp khít khi chạy trên video 1080p hay 4K.
3. **Cắt vạch có hướng (`detect_line_crossing`) & Dwell Time:** mỗi `(track_id, rule_id, direction)` chỉ cộng đúng 1 lần; vùng cấm chỉ báo động khi thời gian ở liên tục vượt `min_dwell_sec` (có cửa sổ chịu che khuất `0.65s`) kèm `cooldown` chống spam.
4. **Homography 4 góc (`HomographyCalibrator`):** biến đổi 4 góc mặt đường trên ảnh 2D sang hệ tọa độ mét thực bằng ma trận `3×3`, từ đó tính tốc độ `km/h` làm mượt EMA cho từng xe.

## Buổi 3 — Nhận diện Té ngã bằng 17 khớp xương (`YOLO11s-Pose`)

Chỉ nhìn tỉ lệ ngang/dọc của hình hộp rất dễ nhầm (người ngồi ghế hay cúi người cũng gần giống hình vuông, còn người ngã **hướng thẳng vào camera** lại có góc nghiêng 2D rất nhỏ).

- Mở [rules.py](../backend/src/video_analytics/domain/rules.py) đọc hàm `analyze_pose_posture`:
  - Đo góc nghiêng trục **vai – hông** từ 17 khớp xương của `YOLO11s-Pose` để bắt ngã ngang.
  - Kết hợp kiểm tra **sụt chiều cao đột ngột sát mặt sàn** so với chiều cao đỉnh trước đó (`peak_height_px`) để bắt cả ca ngã hướng thẳng vào camera mà vẫn giữ `0` báo động giả khi ngồi ghế.
  - Chỉ phát cảnh báo `fall_detected` khi trạng thái ngã + bất động kéo dài vượt ngưỡng giây trong `fall_zone`.

## Buổi 4 — Phân tích Cảm xúc, Tuổi & Giới tính đa khuôn mặt (100% offline ONNX)

Mở [face_analyzer.py](../backend/src/video_analytics/providers/face_analyzer.py) để học 3 bài học thực chiến khi chạy nhiều model khuôn mặt cùng lúc:
1. **Khung cắt khác nhau cho từng model:** HSEmotion (8 cảm xúc AffectNet) đòi hỏi **khung cắt sát khuôn mặt (`pad_ratio=0.04`)** — nếu cắt rộng dính áo/nền sẽ tăng mạnh báo nhầm *Tức giận/Khó chịu*; ngược lại Age/Gender GoogLeNet (Adience) cần **khung rộng (`pad_ratio=0.20`)** giữ mái tóc và viền đầu.
2. **Ổn định theo `track_id`:** thay vì tin kết quả nhảy loạn ở 1 khung hình rời, `TrackMemory` tính **trung vị tuổi (`median_age`)** và **bỏ phiếu có trọng số cho giới tính & cảm xúc chủ đạo**.
3. **Thiết kế tôn trọng quyền riêng tư:** không trích xuất vector định danh khuôn mặt (Face Recognition), chỉ lưu thống kê ẩn danh theo nhóm tuổi, giới tính và phân bố cảm xúc.
