# Báo cáo triển khai — Mây Vision (Repo 12)

Tài liệu ghi nhận kết quả xây dựng, nâng cấp đa chế độ và nghiệm thu trực quan hoàn chỉnh **Repo 12 (`12-video-analytics` — Mây Vision)**: Hệ thống Phân tích Video & Giám sát Khu vực đa chế độ bằng Computer Vision chạy cục bộ trên Apple M1 (tăng tốc Apple MPS GPU & ONNX Runtime).

## 1. Các hạng mục đã hoàn thiện (M0–M5, M7)

- **Tách rõ 5 chế độ nghiệp vụ (`analytics_profile`, migration `0003_video_profile.py`):**
  - `traffic` (Giao thông & tốc độ), `people` (Người & vùng cấm), `mixed` (Tổng hợp), `fall_safety` (An toàn té ngã), `face_analytics` (Cảm xúc & tuổi đa khuôn mặt).
  - Bộ lọc 5 tab ở cột trái, API `PATCH /api/videos/{id}/profile` và tự gợi ý đúng bộ bám vết + công cụ vẽ luật.
- **Nhận diện & Bám vết tốc độ cao cho Giao thông (`providers/detector.py`, `domain/geometry.py`, migration `0002_speed_analytics.py`):**
  - Nâng cấp sang **YOLO11s / YOLO11m** tự động chạy trên **Apple MPS GPU**, bổ sung **`VelocityHybridMatcher`** (`lap.lapjv` kết hợp IoU + dự đoán vận tốc + tăng trưởng phối cảnh — giữ nguyên `track_id` ngay cả khi xe chạy nhanh đến mức `IoU = 0`) và **`compute_focus_crop`** ("Zoom vùng luật").
  - Trên video cao tốc 6 làn 30 FPS (`vehicles-2.mp4`), lượt đếm chiều `IN` tăng từ `107 -> 204` và tổng lượt qua vạch tăng từ `293 -> 415` trong `30.3s`.
  - **Đo tốc độ `km/h` bằng Homography 4 góc (`HomographyCalibrator` + `speed_zone`):** chiếu điểm chân đế mặt đường sang mét thực, làm mượt EMA theo cửa sổ trượt, vẽ nhãn `km/h` trực tiếp và bắn cảnh báo `speed_violation` (nghiệm thu thực tế trên cao tốc Autobahn trung bình `101.4 km/h`).
- **Nhận diện Té ngã & Bất động (`fall_safety` · `YOLO11s-Pose` 17 khớp xương):**
  - `_YoloPoseSession` + `analyze_pose_posture` phát hiện cả **ngã ngang (góc thân)** lẫn **ngã hướng thẳng vào camera (sụt chiều cao đột ngột sát mặt sàn)** kết hợp thời gian bất động trong `fall_zone`.
  - Nghiệm thu trên 6 video thực tế (UR Fall Dataset RGB, té ngã trong phòng/đám đông): bắt chuẩn 100% ca té ngã thật và **0 báo động giả** trên clip đi lại/ngồi ghế bình thường (`urfall-adl-01`).
- **Phân tích Cảm xúc, Tuổi & Giới tính đa khuôn mặt offline ONNX (`face_analytics` · `face_onnx`, migration `0004_face_meta.py`):**
  - `FaceAnalyticsSession` (`providers/face_analyzer.py`) chạy 100% offline bằng ONNX: **OpenCV YuNet** (bắt đồng thời nhiều khuôn mặt `>= 20px`), **HSEmotion** (`enet_b0_8_best_afew.onnx`, 8 cảm xúc với **khung cắt sát mặt `pad_ratio=0.04`** để tránh nhiễu nền/áo) và **Age/Gender GoogLeNet** (giữ viền đầu/tóc `pad_ratio=0.20`).
  - Ổn định theo `track_id` bằng **trung vị tuổi (`median_age`)**, bỏ phiếu **giới tính** và **cảm xúc chủ đạo**, thống kê hoàn toàn ẩn danh (không định danh cá nhân).
  - Nghiệm thu trực quan trên 3 video thực tế: cặp đôi (`2/2` khuôn mặt `132/132` khung, khớp 100% `1 Nam ~28.5y · 1 Nữ ~27.5y`, `0` báo động giả), lớp học 4 học viên (`4/4` khuôn mặt `150/150` khung, trung bình `25.6` tuổi, `3 Vui vẻ · 1 Trung tính`).
- **Quản lý dữ liệu, Giao diện Vue 3 & Tóm tắt AI chống bịa số (`ShiftNarrator`):**
  - Xóa lẻ & xóa sạch video / lịch sử job (`DELETE /api/videos`, `DELETE /api/jobs`) kèm dọn sạch file media/snapshot trên đĩa và xác nhận 2 bước; tối ưu bố cục 2 danh sách cuộn độc lập (`312px`) không bị nén thẻ.
  - Nâng cấp Cloudflare AI sang **`@cf/meta/llama-3.3-70b-instruct-fp8-fast`** kèm lớp kiểm khớp số liệu thật (fallback về bản xác định offline nếu mô hình phát sinh sai số).

## 2. Kết quả kiểm thử & xác minh trực tiếp

| Bộ kiểm thử | Lệnh / Kịch bản | Kết quả |
| --- | --- | --- |
| Lint Python | `backend/.venv/bin/ruff check backend scripts` | Xanh 100% (0 cảnh báo) |
| Backend Unit & Full API | `backend/.venv/bin/pytest backend/tests -q` | **11 / 11 passed** (Geometry, Dwell Time/Cooldown, Homography Speed, Pose Fall, Multi-Face Aggregation, Profile Update, Delete Single/Bulk, E2E + Cloudflare Mock, Upload + Reset) |
| End-to-End Evaluation | `backend/.venv/bin/python scripts/evaluate.py` | **5 / 5 cases passed** |
| Frontend Unit & Build | `npm --prefix frontend test && npm --prefix frontend run build` | **2 / 2 Vitest passed**, `vue-tsc` + `vite build` xanh (`466ms`) |
| **Nghiệm thu video CCTV thực tế & trình duyệt (`http://127.0.0.1:5186/`)** | Soi khung hình đầu ra của cao tốc 6 làn (`vehicles-2.mp4`), cao tốc Autobahn (Homography `km/h`), 6 clip UR Fall (`YOLO11s-Pose`), 3 clip đa khuôn mặt (`face_onnx`) và kiểm tra UI 5 chế độ + nút xóa lẻ/xóa hết trên trình duyệt thật | **0 lỗi console / 0 lỗi trang**, nhận diện đúng tốc độ, té ngã, giới tính/tuổi/cảm xúc đa khuôn mặt và stream H.264 `HTTP 206` mượt mà |

## 3. Hạng mục mở (M6)

- **M6 (Camera sống RTSP/Webcam & Cảnh báo đẩy):** Nối luồng camera RTSP/WebRTC qua MediaMTX + `LatestFrameGrabber` chống dồn hàng đợi, Ring Buffer cắt clip sự cố 10 giây, Face Quality Gate + Auto-Blur xuất video ẩn danh, đo MOTA/IDF1 đa điều kiện ánh sáng và đẩy cảnh báo Telegram/Webhook dưới 2 giây.
