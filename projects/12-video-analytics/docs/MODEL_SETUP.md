# Chuẩn bị môi trường & Model — Mây Vision (Repo 12)

Mây Vision chạy **100% cục bộ** trên Apple M1 / CPU / GPU rời mà không cần thuê server GPU hay mua phần cứng camera: các mô hình YOLO tự động tăng tốc bằng **Apple MPS GPU** (hoặc CUDA nếu có), còn 4 mô hình khuôn mặt chạy bằng **ONNX Runtime CPU** ổn định (`~6–12ms/khuôn mặt`).

## Yêu cầu hệ thống

- **Python 3.10–3.12** (khuyến nghị `python3.12` cùng `backend/.venv`).
- **FFmpeg:** `brew install ffmpeg` (bắt buộc để chuyển mã video overlay sang H.264 `yuv420p + faststart` phát và tua mượt trên Chrome/Safari).
- **Node.js >= 22.12** cho giao diện Vue 3 + HTML5 Canvas.

## Danh sách 6 bộ động cơ & Trọng số cục bộ (`backend/runtime/models/`)

| Bộ động cơ (`engine`) | Trọng số / Thư viện | Phần cứng | Mục đích sử dụng |
| --- | --- | --- | --- |
| `yolo_hybrid` | `yolo11s.pt` (~19 MB) + `VelocityHybridMatcher` (`lap`) | Apple MPS / CUDA / CPU | Mặc định cho giao thông, người & tổng hợp; bám mượt cả xe chạy nhanh `IoU = 0` |
| `yolo_hybrid_m` | `yolo11m.pt` (~39 MB) + `VelocityHybridMatcher` | Apple MPS / CUDA / CPU | Độ chính xác cao hơn cho cao tốc nhiều làn, vật thể nhỏ ở xa |
| `yolo_pose` | `yolo11s-pose.pt` (~20 MB) | Apple MPS / CUDA / CPU | Chế độ **Té ngã**: phát hiện 17 khớp xương cơ thể |
| `face_onnx` | 4 model ONNX trong `models/face/`: `face_detection_yunet_2023mar.onnx` (232 KB), `enet_b0_8_best_afew.onnx` (16 MB), `age_googlenet.onnx` (24 MB), `gender_googlenet.onnx` (24 MB) | ONNX Runtime CPU | Chế độ **Cảm xúc & Tuổi**: bắt đồng thời nhiều khuôn mặt, dự đoán 8 cảm xúc + tuổi + giới tính 100% offline |
| `yolo_bytetrack` | `yolo11s.pt` + `bytetrack_cctv.yaml` | Apple MPS / CUDA / CPU | ByteTrack tiêu chuẩn của Ultralytics để đối chiếu |
| `motion_tracker` | OpenCV so nền tham chiếu tĩnh | CPU siêu nhẹ | Chuyên dụng cho 3 video CCTV mẫu 2D dựng sẵn |

> Toàn bộ tệp trọng số đều nằm trong `backend/runtime/models/` (đã nằm trong `.gitignore`, không đẩy file nhị phân nặng lên Git). Ultralytics tự tải `yolo11s.pt`, `yolo11m.pt`, `yolo11s-pose.pt` ở lần đầu sử dụng.

## Biến môi trường tùy chọn (`backend/.env`)

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `VISION_DATABASE_PATH` | `runtime/video_analytics.sqlite3` | Đường dẫn cơ sở dữ liệu SQLite (4 migrations Alembic `0001`–`0004`) |
| `VISION_YOLO_MODEL` | `yolo11s.pt` | Tên trọng số YOLO mặc định |
| `VISION_CLOUDFLARE_ACCOUNT_ID` | *(trống)* | Tùy chọn: bật tóm tắt ca trực Cloudflare Workers AI |
| `VISION_CLOUDFLARE_API_TOKEN` | *(trống)* | Tùy chọn: API Token Cloudflare Workers AI |
| `VISION_CLOUDFLARE_MODEL` | `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | Model tóm tắt ca trực (luôn có bản xác định offline & lớp kiểm khớp số thật) |

## Cài đặt & Chạy 1 chạm

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/12-video-analytics
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install -e "backend[dev]"
npm --prefix frontend install
python3 scripts/dev.py
```

Mở thẳng **http://127.0.0.1:5186/** (giao diện) và **http://127.0.0.1:8022/api/docs** (Swagger API).
