# Repo 12 — Hệ thống Phân tích Video & Giám sát Khu vực AI (Mây Vision)

**Mây Vision** là hệ thống **Computer Vision Video Analytics đa chế độ** xử lý video `.mp4/.mov/.avi/.mkv/.webm` cục bộ trên máy cá nhân (tự động tăng tốc **Apple MPS GPU / CUDA** cho YOLO và chạy **ONNX Runtime** cho phân tích đa khuôn mặt), tách rõ **5 chế độ nghiệp vụ chuyên biệt**:

1. **Giao thông (`traffic`):** Bám vết xe tốc độ cao bằng **YOLO11s / YOLO11m + VelocityHybridMatcher** (`lap.lapjv` chống mất ID khi `IoU = 0`), tùy chọn **Zoom vùng luật (`focus_crop`)**, đếm Vào/Ra có mũi tên chỉ hướng và **đo tốc độ thực `km/h` + cảnh báo vượt tốc bằng Homography 4 góc** (`speed_zone`).
2. **Người & An ninh (`people`):** Đếm lưu lượng người vào/ra, vẽ đa giác vùng cấm (`polygon_intrusion`) kèm lọc báo động giả bằng **Dwell Time có cửa sổ chịu che khuất (`0.65s`) & Cooldown**.
3. **Tổng hợp (`mixed`):** Giám sát đồng thời cả người và phương tiện (7 lớp CCTV) cho khu vực bãi xe, cổng kho, sân trường.
4. **An toàn Té ngã (`fall_safety`):** Chạy **YOLO11s-Pose (17 khớp xương)** kết hợp phân tích **góc nghiêng thân người + sụt chiều cao sát sàn** (bắt tốt cả ngã ngang lẫn ngã hướng thẳng vào camera) và đếm thời gian bất động trong `fall_zone` để phát cảnh báo kiểm tra khẩn cấp.
5. **Cảm xúc & Tuổi đa khuôn mặt (`face_analytics`):** Chạy **100% offline bằng ONNX (`face_onnx`)** gồm **OpenCV YuNet** (bắt nhiều khuôn mặt cùng lúc `>= 20px`), **HSEmotion** (8 cảm xúc AffectNet với khung cắt sát mặt chống nhiễu nền) và **Age/Gender GoogLeNet**, ổn định theo `track_id` (trung vị tuổi, bỏ phiếu giới tính & cảm xúc chủ đạo), chỉ thống kê ẩn danh không định danh cá nhân.

Ngoài ra hệ thống tích hợp **quản lý kho video & lịch sử (xóa lẻ hoặc xóa hết 1 chạm)**, **HTML5 Canvas vẽ 5 loại luật trực tiếp bằng chuột giữ đúng tỉ lệ khung hình (cả video ngang & dọc)**, **cắt ảnh bằng chứng JPEG**, **xuất video overlay H.264 chuẩn trình duyệt**, **tóm tắt ca trực bằng Cloudflare AI (`Llama 3.3 70B`, có lớp chặn bịa số & bản xác định offline)** và **xuất báo cáo `.md` / `.csv` / `.json`**.

## Tính năng nổi bật

- **6 bộ động cơ phân tích chọn trực tiếp:** `yolo_hybrid` (`YOLO11s + VelocityHybridMatcher`), `yolo_hybrid_m` (`YOLO11m` chính xác cao cho cao tốc), `yolo_pose` (`YOLO11s-Pose` 17 khớp xương), `face_onnx` (`YuNet + HSEmotion + Age/Gender`), `yolo_bytetrack` và `motion_tracker` (siêu nhẹ offline cho 3 video mẫu 2D).
- **Tách hồ sơ nghiệp vụ (`analytics_profile`):** Thanh lọc 5 tab ở cột trái và nút đổi chế độ ngay trên từng video (`PATCH /api/videos/{id}/profile`), tự gợi ý đúng bộ động cơ, đúng nhóm lớp đối tượng và đúng công cụ vẽ luật trên Canvas.
- **5 loại luật hình học tọa độ chuẩn hóa `[0..1]`:** Vạch đếm `tripwire_line` (có mũi tên `IN`), Vùng cấm `polygon_intrusion`, Vùng đo tốc độ 4 góc `speed_zone` (nhập chiều rộng × chiều dài đoạn đường theo mét & giới hạn `km/h`), Vùng giám sát té ngã `fall_zone` và Vùng cảm xúc & tuổi `face_zone`.
- **Trình phát đối chiếu & Tua nhảy đúng giây sự kiện:** Chuyển nhanh giữa **Video gốc** và **Video AI Overlay**; bấm vào bất kỳ thẻ sự kiện (có ảnh cắt bằng chứng JPEG) hoặc cột biểu đồ mật độ nào là video tự tua đúng mốc giây đó.
- **Báo cáo & Quản lý dữ liệu gọn gàng:** Tóm tắt ca trực bám đúng số liệu thật (`ShiftNarrator`), bảng thống kê tốc độ & phân bố cảm xúc/độ tuổi/giới tính ẩn danh, xóa lẻ hoặc xóa sạch kho video/lịch sử job và tải biên bản `.md` / `.csv`.

## Cài và chạy local

Yêu cầu: **Python 3.10–3.12**, **FFmpeg** (`brew install ffmpeg`) và **Node.js >=22.12**:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/12-video-analytics
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip setuptools wheel
backend/.venv/bin/python -m pip install -e "backend[dev]"
npm --prefix frontend install
python3 scripts/dev.py
```

Mở thẳng [giao diện Mây Vision](http://127.0.0.1:5186/) (`local-workspace`, không cần đăng nhập) và [Swagger API](http://127.0.0.1:8022/api/docs).

## Kiểm tra

```bash
backend/.venv/bin/ruff check backend scripts
backend/.venv/bin/python -m pytest backend/tests -q
npm --prefix frontend test
npm --prefix frontend run build
backend/.venv/bin/python scripts/evaluate.py
```
