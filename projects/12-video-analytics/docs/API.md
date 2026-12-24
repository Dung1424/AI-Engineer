# REST API — Mây Vision (Repo 12)

REST Prefix `/api` ([Swagger](http://127.0.0.1:8022/api/docs)). Mở thẳng `local-workspace` không cần đăng nhập.

## Endpoints

| Method | Path | Chức năng |
| --- | --- | --- |
| GET | `/api/health/ready` | Kiểm tra API và SQLite (migrations `0001`–`0004`) sẵn sàng |
| GET | `/api/provider` | Trạng thái thiết bị (`mps`/`cuda`/`cpu`), danh sách 6 bộ engine (`yolo_hybrid`, `yolo_hybrid_m`, `yolo_pose`, `face_onnx`, `yolo_bytetrack`, `motion_tracker`), Cloudflare AI `Llama 3.3 70B` và 7 lớp CCTV |
| GET | `/api/workspace` | Danh sách toàn bộ video (kèm `analytics_profile` và luật đang gắn) cùng lịch sử job phân tích |
| POST | `/api/workspace/reset` | Xóa lịch sử job, video tải lên và khôi phục sạch 3 video mẫu H.264 + luật mặc định |
| POST | `/api/videos/upload` | Tải lên file video `.mp4/.mov/.avi/.mkv/.webm` (tối đa 80 MB) kèm `title` và `analytics_profile` (`traffic`/`people`/`mixed`/`fall_safety`/`face_analytics`), tự sinh poster & luật khởi tạo đúng chế độ |
| GET | `/api/videos/{id}` | Chi tiết video, hồ sơ nghiệp vụ và danh sách luật giám sát đang gắn |
| PATCH | `/api/videos/{id}/profile` | Chuyển đổi chế độ nghiệp vụ (`analytics_profile`) của video ngay trên giao diện |
| DELETE | `/api/videos/{id}` | Xóa 1 video kèm toàn bộ job, sự kiện, ảnh snapshot và file media liên quan trên đĩa |
| DELETE | `/api/videos` | Xóa toàn bộ kho video và dọn sạch tệp media tương ứng |
| GET | `/api/videos/{id}/poster` | Ảnh đại diện JPEG làm nền Canvas vẽ luật giám sát |
| GET | `/api/videos/{id}/media` | Stream file video gốc (MP4) |
| POST | `/api/videos/{id}/rules` | Thêm 1 trong 5 loại luật chuẩn hóa `[0..1]`: `polygon_intrusion` (>=3 điểm), `tripwire_line` (2 điểm), `speed_zone` (4 góc + `real_width_m`, `real_length_m`, `speed_limit_kmh`), `fall_zone` (>=3 điểm + ngưỡng bất động), `face_zone` (>=3 điểm) |
| DELETE | `/api/videos/{id}/rules/{rule_id}` | Xóa 1 luật giám sát khỏi video |
| POST | `/api/jobs` | Khởi chạy job phân tích chạy nền (`video_id`, `engine`, `target_fps`, `confidence_threshold`, `use_ai_summary`, `focus_crop`) |
| GET | `/api/jobs/{id}` | Tiến độ `%`, KPI (vào/ra, xâm nhập, tốc độ `km/h`, té ngã, `face_summary` cảm xúc/tuổi/giới tính), biểu đồ theo giây, tóm tắt ca trực, sự kiện kèm `snapshot_url` và bảng `tracks` (gồm `avg_speed_kmh`, `peak_speed_kmh`, `face_meta`) |
| DELETE | `/api/jobs/{id}` | Xóa 1 job lịch sử phân tích cùng video overlay và snapshot trên đĩa |
| DELETE | `/api/jobs` | Xóa toàn bộ lịch sử phân tích (giữ nguyên kho video) |
| GET | `/api/jobs/{id}/media` | Stream video H.264 đầu ra đã vẽ khung, `track_id`, quỹ đạo, tốc độ `km/h`, khung xương 17 khớp, nhãn cảm xúc/tuổi và thanh HUD |
| GET | `/api/jobs/{id}/export?format=markdown\|csv\|json` | Xuất biên bản ca trực Markdown (`.md`), bảng sự kiện CSV (`.csv`) hoặc JSON |
| GET | `/api/events/{event_id}/snapshot` | Ảnh cắt bằng chứng JPEG có khoanh nổi bật đối tượng tại thời điểm vi phạm / té ngã / vượt tốc / cảm xúc tiêu cực |
