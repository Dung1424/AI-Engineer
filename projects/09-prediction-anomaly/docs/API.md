# API thực hành

Mở [Swagger](http://127.0.0.1:8018/api/docs) để xem schema chính xác. Prefix `/api`; toàn bộ API mở thẳng vào không gian làm việc cục bộ `local-workspace` (không cần đăng nhập hay cookie phiên). Trình duyệt đi qua Vite proxy cùng origin. Không có API upload model artifact.

| Method | Path sau `/api` | Công việc |
| --- | --- | --- |
| GET | `/health/ready` | Readiness của API/database (`scope: local_workspace`) |
| GET | `/workspace` | Danh sách dataset, schema 7 đặc trưng, 3 mẫu, trạng thái Engine & AI |
| POST | `/samples/{id}` | Nhập mẫu: `support-load`, `shifted-load` hoặc `flash-sale-incidents` |
| POST | `/datasets/upload` | Multipart `title`, `file` CSV huấn luyện (7 đặc trưng + target) |
| GET | `/datasets/{id}?page=1` | Thông tin nguồn, 25 dòng/trang và danh sách các run |
| POST | `/datasets/{id}/runs` | Đặt lịch huấn luyện 4 ứng viên + PSI, trả 202 và `run_id` |
| GET | `/runs/{id}` | Trạng thái, report (4 model, P10–P90, drift, threshold_curve), review, lịch sử dự đoán |
| GET | `/runs/{id}/rows` | Điểm của 25 dòng/trang (`split`, `mode`, `page`) kèm P10–P90, severity và `top_reasons` |
| POST | `/runs/{id}/predictions` | Suy luận đơn lẻ 1 thời điểm và lưu lịch sử theo `request_id` |
| POST | `/runs/{id}/batch-predict` | Multipart `file` CSV (1–500 dòng, 7 đặc trưng) chấm điểm lô + PSI Drift trực tiếp |
| POST | `/runs/{id}/brief` | Sinh khuyến nghị vận hành (`mode`: `auto` \| `cloudflare` \| `deterministic`) |
| PUT | `/runs/{id}/rows/{record}/review` | Ghi đánh giá dòng cảnh báo với CAS `revision` |
| GET | `/runs/{id}/export?format=json` | Toàn bộ report, scored rows và lịch sử |
| GET | `/runs/{id}/export?format=csv` | Các cột điểm, P10–P90, mức cảnh báo, target và nhãn đối chiếu |
| GET | `/runs/{id}/export?format=markdown` | Biên bản báo cáo đánh giá mô hình & PSI Drift dạng Markdown (`.md`) |
| DELETE | `/datasets/{id}` | Xóa nguồn và toàn bộ bản ghi con; chặn khi train đang chạy |

`rows` nhận `split=train|validation|test|all`, `mode=all|alerts|false_positives|false_negatives`, `page=1..40`. Record là số dòng dữ liệu tính từ 1, không tính header; hai dòng purge (`#433`, `#578`) không có score.

## Ví dụ gọi nhanh bằng curl

Thay `dataset_id` và `run_id` bằng ID trả về từ bước trước:

```bash
# 1. Nạp mẫu ổn định hoặc cao điểm Flash Sale
curl -X POST http://127.0.0.1:8018/api/samples/support-load

# 2. Huấn luyện đua 4 ứng viên với đuôi cảnh báo 5%
curl -X POST http://127.0.0.1:8018/api/datasets/dataset_id/runs \
  -H 'Content-Type: application/json' \
  -d '{"request_id":"11111111111111111111111111111111","tail_percent":5}'

# 3. Đọc kết quả khi status=ready
curl http://127.0.0.1:8018/api/runs/run_id

# 4. Chấm điểm lô CSV mới + kiểm PSI Data Drift trực tiếp
curl -X POST http://127.0.0.1:8018/api/runs/run_id/batch-predict \
  -F "file=@test-data/batch-incident-drift-24h.csv"

# 5. Xin khuyến nghị vận hành (auto / cloudflare / deterministic)
curl -X POST http://127.0.0.1:8018/api/runs/run_id/brief \
  -H 'Content-Type: application/json' \
  -d '{"mode":"auto"}'

# 6. Tải báo cáo Markdown
curl "http://127.0.0.1:8018/api/runs/run_id/export?format=markdown"
```

## Quy tắc đầu vào và mã lỗi

- `tail_percent` hỗ trợ 7 mức: `1, 2, 3, 5, 8, 10, 15`.
- Suy luận đơn lẻ (`POST /runs/{run_id}/predictions`) chỉ nhận đúng 7 đặc trưng (`hour`, `day_of_week`, `active_users`, `requests_per_minute`, `error_rate`, `latency_ms`, `previous_tickets`); gửi thêm `actual` hoặc `incident` sẽ bị trả `422`.
- Review nhận `status` gồm `confirmed`, `false_alarm`, `needs_context` cùng `note` 5–600 ký tự và `revision` mới nhất đã đọc (`409` nếu bị ghi đè từ tab khác).
- Mã lỗi: `422` khi dữ liệu/CSV sai schema; `404` khi ID không tồn tại; `409` khi run chưa ready, trùng key khác payload hoặc xung đột revision; `403` khi Origin không thuộc loopback cho phép.
