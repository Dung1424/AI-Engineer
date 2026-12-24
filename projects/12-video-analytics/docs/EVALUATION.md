# Đánh giá thực nghiệm & Giới hạn — Mây Vision (Repo 12)

Tài liệu tổng hợp kết quả kiểm thử tự động và nghiệm thu trực quan trên các bộ video CCTV thực tế (cao tốc nhiều làn, UR Fall Dataset, lớp học đa khuôn mặt) trên Apple M1 (8GB RAM, Apple MPS GPU).

## 1. Bộ kiểm thử tự động

- **Lint & Format:** `ruff check backend scripts` xanh 100% (0 lỗi).
- **Backend pytest (`11 / 11 passed`):** kiểm định đầy đủ toán hình học 2D, lọc Dwell Time + Cooldown, đo tốc độ Homography 4 góc, nhận diện té ngã 17 khớp xương, tổng hợp trung vị tuổi & cảm xúc đa khuôn mặt, đổi chế độ nghiệp vụ, xóa lẻ/xóa sạch video & lịch sử job, upload MP4, xuất báo cáo `.md`/`.csv` và lớp kiểm khớp số liệu Cloudflare AI.
- **Evaluation (`scripts/evaluate.py` — `5 / 5 passed`):** xác minh 3 kịch bản video mẫu H.264 (*Cửa hàng bán lẻ*, *Cổng bãi xe*, *Kho hàng giờ cao điểm*) với đúng số lượng track, lượt vào/ra không trùng và lọc sạch lượt đi lướt ngắn dưới ngưỡng Dwell Time.
- **Frontend (`2 / 2 Vitest`, `vue-tsc && vite build`):** xanh hoàn toàn.

## 2. Nghiệm thu thực tế trên 4 nhóm video CCTV

| Nhóm bài toán | Video thực tế kiểm thử | Kết quả quan sát thực tế |
| --- | --- | --- |
| **Giao thông tốc độ cao** | Cao tốc 6 làn 30 FPS (`vehicles-2.mp4`) | Nâng từ ByteTrack thuần lên `VelocityHybridMatcher` (`lap.lapjv`) + `focus_crop`: lượt đếm chiều `IN` tăng từ `107 → 204`, tổng lượt qua vạch tăng `293 → 415` trong `30.3s` trên Apple M1 MPS |
| **Đo tốc độ Homography** | Cao tốc Autobahn & 6 làn hiệu chuẩn 4 góc | Đo tốc độ trung bình `101.4 km/h` khớp thực tế cao tốc, gắn nhãn `km/h` mượt nhờ EMA và cắt ảnh bằng chứng đúng xe vượt giới hạn |
| **An toàn Té ngã (`YOLO11s-Pose`)** | 6 video thực tế (UR Fall Dataset RGB, té ngã trong phòng/đám đông) | Bắt chuẩn **100% ca té ngã thật** (cả ngã ngang lẫn ngã hướng thẳng camera `urfall-01` nhờ quy tắc sụt chiều cao sát sàn) và **0 báo động giả** trên clip đi lại/ngồi ghế (`urfall-adl-01`) |
| **Cảm xúc & Tuổi đa khuôn mặt (`face_onnx`)** | Cặp đôi (`face-male-female.mp4`), Lớp học 4 người (`classroom-multi.mp4`), Hành lang (`face-walking-multi.mp4`) | Cặp đôi: `2/2` khuôn mặt (`132/132` khung), khớp 100% `1 Nữ ~27.5y · 1 Nam ~28.5y`, `0` báo động giả. Lớp học: `4/4` khuôn mặt (`150/150` khung), trung bình `25.6` tuổi, `3 Vui vẻ · 1 Trung tính` sau khi tách khung cắt sát mặt (`pad_ratio=0.04`) cho HSEmotion |

## 3. Giới hạn thực tế & Hướng phát triển Production (M6)

1. **File MP4 offline vs Camera sống 24/7 (RTSP / WebRTC):** Hiện tại hệ thống xử lý theo từng job file `.mp4`; khi triển khai camera thật cần đặt trạm trung chuyển **MediaMTX** + luồng đọc **Latest-Frame Buffer** chống dồn hàng đợi, **Ring Buffer** cắt clip bằng chứng 10 giây khi có báo động và đẩy cảnh báo Telegram/Webhook dưới `2 giây`.
2. **Góc camera khó & Mặt nhỏ ở xa:** `age_googlenet` (Adience) chính xác tốt ở cự ly gần/trung bình nhưng với khuôn mặt quá nhỏ hoặc mờ ở cuối hành lang dễ lệch `±6–10 tuổi`. Production nên bổ sung **Face Quality Gate** (lọc độ nét và góc nghiêng mặt) và nâng lên **MiVOLO / InsightFace**.
3. **Phân biệt té ngã vs hành động gần giống:** Quy tắc hình học từ 17 khớp xương xử lý tốt ngã rõ ràng nhưng có thể bị thử thách bởi hành động cúi nhặt đồ lâu hoặc nằm tập thể dục; thực tế nên bổ sung bộ phân loại chuỗi tư thế theo thời gian (**ST-GCN / Temporal MLP**) và luôn coi đây là **cảnh báo kiểm tra khẩn cấp**, không phải chẩn đoán y khoa.
4. **Hiệu chuẩn tốc độ & Quyền riêng tư:** Đo tốc độ Homography phụ thuộc vào độ chính xác của kích thước đoạn đường nhập tay (`±10–15%` với xe tải cao) và khu vực công cộng nên bổ sung **Auto-Blur** làm mờ khuôn mặt khi lưu trữ video dài ngày cùng nút gắn nhãn **Đúng / Báo nhầm** (Human-in-the-loop).
