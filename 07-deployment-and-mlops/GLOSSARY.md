# Từ vựng Chặng 7 — Triển khai Production & MLOps

- **Multi-stage Docker Build:** Tách giai đoạn biên dịch (`builder`) khỏi giai đoạn chạy (`runtime`) để loại bỏ trình biên dịch, cache và giảm mạnh dung lượng image.
- **Liveness vs Readiness Probe:** `Liveness` kiểm tra tiến trình còn sống; `Readiness` kiểm tra model/index đã nạp xong để Load Balancer bắt đầu đẩy traffic (zero-downtime).
- **Evaluation Gate:** Cổng kiểm tra định lượng trong CI/CD chặn bản phát hành nếu metric (như `Recall@k`, `Abstention`, `Faithfulness`) tụt dưới ngưỡng sàn.
- **Shadow / Canary Deployment:** Chạy thử phiên bản mới song song hoặc trên 5–10% lưu lượng thật trước khi mở 100%.
- **TTFT (Time To First Token):** Thời gian từ lúc gửi yêu cầu tới khi người dùng nhìn thấy token đầu tiên khi dùng streaming.
- **p95 / p99 Latency:** Mức độ trễ mà 95% hoặc 99% số yêu cầu hoàn thành nhanh hơn mốc đó — phản ánh độ trễ đuôi dài chính xác hơn `mean`.
- **PSI (Population Stability Index):** Thước đo độ trôi phân phối dữ liệu đầu vào (`>= 0.25` báo hiệu drift nặng).
- **Immutable Tag (SHA / Semver):** Đánh thẻ phiên bản Docker cố định không bị ghi đè như `:latest`, bảo đảm có thể rollback tức thì.
