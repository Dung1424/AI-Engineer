# API thực hành

Mở [Swagger](http://127.0.0.1:8018/api/docs) để xem schema chính xác. Prefix `/api`; cookie phiên ẩn danh phải được giữ giữa các request. Trình duyệt đi qua Vite proxy cùng origin; curl dùng cookie jar như ví dụ. Không có API upload model artifact.

| Method | Path sau `/api` | Công việc |
| --- | --- | --- |
| GET | `/health/ready` | Readiness của API/database |
| GET | `/workspace` | Nguồn của phiên, feature schema, mẫu |
| POST | `/samples/support-load` hoặc `/samples/shifted-load` | Nhập nguồn mẫu |
| POST | `/datasets/upload` | Multipart `title`, `file` CSV |
| GET | `/datasets/{id}?page=1` | Thông tin nguồn, 25 dòng/trang và các run |
| POST | `/datasets/{id}/runs` | Đặt run, trả 202 và run id |
| GET | `/runs/{id}` | Trạng thái, report, review, lịch sử dự đoán |
| GET | `/runs/{id}/rows` | Điểm của 25 dòng/trang, mặc định test |
| POST | `/runs/{id}/predictions` | Suy luận và lưu input/kết quả |
| PUT | `/runs/{id}/rows/{record}/review` | Ghi đánh giá dòng cảnh báo với revision |
| GET | `/runs/{id}/export?format=json` | Toàn bộ report, scored rows và lịch sử |
| GET | `/runs/{id}/export?format=csv` | Các cột điểm/target/nhãn, không chứa note tự do |
| DELETE | `/datasets/{id}` | Xóa nguồn và các bản ghi con; chặn khi train đang hoạt động |

`rows` nhận `split=train|validation|test|all`, `mode=all|alerts|false_positives|false_negatives`, `page=1..40`. Record là số dòng dữ liệu tính từ 1, không tính header; hai dòng purge không có score.

## Ví dụ một phiên curl

Chạy tại Terminal, giữ nguyên cookie jar. `dataset_id` và `run_id` dưới đây là chỗ thay bằng ID từ phản hồi, không phải ID có sẵn.

```bash
curl -c /tmp/signal-cookies.txt -b /tmp/signal-cookies.txt -X POST \
  http://127.0.0.1:8018/api/samples/support-load

curl -c /tmp/signal-cookies.txt -b /tmp/signal-cookies.txt -X POST \
  http://127.0.0.1:8018/api/datasets/dataset_id/runs \
  -H 'Content-Type: application/json' \
  -d '{"request_id":"11111111111111111111111111111111","tail_percent":5}'

curl -b /tmp/signal-cookies.txt \
  http://127.0.0.1:8018/api/runs/run_id
```

Đợi `status=ready` rồi gửi:

```json
{
  "request_id": "22222222222222222222222222222222",
  "features": {
    "hour": 10,
    "day_of_week": 1,
    "active_users": 1700,
    "requests_per_minute": 260,
    "error_rate": 0.015,
    "latency_ms": 170,
    "previous_tickets": 105
  }
}
```

Payload này gửi `POST /runs/{run_id}/predictions`, Content-Type JSON. Không thêm actual, target hoặc incident. Thực tế nên tạo key bằng UUID hex mới cho mỗi thao tác logic; cùng key để retry chính thao tác đó, không dùng key ví dụ cho các input khác nhau.

Train chấp nhận đuôi 1, 3, 5 hoặc 10%. Cùng request key và payload trong dataset/run tương ứng trả kết quả trước với cờ duplicate; khác payload trả 409. Trạng thái train: queued/running/ready/failed/interrupted.

Review lần đầu:

```json
{"revision":0,"status":"needs_context","note":"Cần kiểm tra lịch bảo trì trong giờ này."}
```

Status là `confirmed`, `false_alarm`, `needs_context`; note 5–600 ký tự. Các lần sau dùng revision mới nhất đã đọc. Conflict không có nghĩa model lỗi; nghĩa là dữ liệu review đã đổi từ lúc client đọc. Review không sửa nhãn gốc.

## Xử lý lỗi

422 khi DTO hoặc nguồn không hợp lệ; 404 khi ID không tồn tại hoặc không thuộc phiên; 409 khi chưa ready, key xung đột, revision cũ hoặc trạng thái không cho phép. Các lỗi quota/giới hạn cũng có thông báo cụ thể từ API. Client không nên retry mù mọi lỗi 4xx. Nếu kết nối đứt trước khi nhận ACK, giữ cùng key/payload để hỏi lại kết quả.
