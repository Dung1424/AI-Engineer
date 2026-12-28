# Bài luyện tập tổng hợp Chặng 7 — Triển khai, MLOps & System Design

Hãy tự trả lời và viết nháp phép tính trước khi mở [Đáp án chi tiết](WORKBOOK_ANSWERS.md).

---

## Bài 1 — Tối ưu Docker & Tránh OOM (Phần 01 & 03)
Một dịch vụ FastAPI nạp model Embedding tốn `700 MB` RAM trên mỗi worker và chạy trên container có giới hạn `2 GB RAM`.
1. Nếu cấu hình `uvicorn --workers 4`, điều gì sẽ xảy ra ngay khi container khởi động?
2. Bạn nên sửa lại cấu hình Docker và số worker như thế nào?

## Bài 2 — Tính toán VRAM GPU & Chọn Quantization (Phần 05)
Đội bạn muốn tự host một model **32B** phục vụ khoảng **8 người dùng đồng thời** (context tối đa `8.192` token) trên **1 chiếc GPU RTX 4090 (24 GB VRAM)**.
1. Chạy ở `FP16` hay `FP8` có vừa chiếc GPU 24 GB này không? Tính nhẩm trọng số.
2. Nếu lượng tử hóa sang `AWQ 4-bit (~0.6 byte/param)` kèm `vLLM` + `PagedAttention`, liệu có khả thi không và cần lưu ý giới hạn tham số nào của `vLLM`?

## Bài 3 — Thiết kế Model Routing & Prompt Caching (Phần 06)
Hệ thống CSKH nhận `200.000 lượt/ngày`, trong đó:
- `40%` là khách chỉ gửi mã đơn (`ORD-123`) hoặc bấm nút tra cứu sẵn.
- `45%` là câu hỏi ngắn thông thường (chính sách, giờ mở cửa — có nhiều câu trùng lặp).
- `15%` là khiếu nại phức tạp cần đọc nhiều tài liệu & tra nhiều công cụ.

Hãy thiết kế luồng **Routing + Caching** để cắt giảm trên **70% chi phí token** mà không giảm chất lượng ca khó.

## Bài 4 — Nâng cấp Embedding & Phát hành không Downtime (Phần 07)
Hệ thống RAG đang chạy thật với `MiniLM (384d)` trên 80.000 chunk. Bạn muốn nâng cấp sang `BGE-M3 (1024d)` và đồng thời thay đổi Prompt trả lời từ `v1.4` sang `v1.5`.
1. Trình bày quy trình **Blue-Green Index** để đổi từ 384d sang 1024d với **0 giây downtime**.
2. Nên phát hành đồng thời cả 2 thay đổi (Index mới + Prompt mới) hay tách riêng? Dùng chiến lược **Shadow / Canary** ra sao?

## Bài 5 — Mini AI System Design (Phần 08)
Thiết kế kiến trúc cho một hệ thống **Phân tích Video an ninh 16 camera bãi xe** (`1080p @ 25 FPS`) cần:
- Đếm xe ra vào & đo tốc độ,
- Báo xâm nhập vùng cấm ban đêm (tránh báo động giả do mèo/bóng cây),
- Lưu đoạn clip bằng chứng 10 giây và tóm tắt sự kiện cuối ca.

Hãy phác thảo theo đúng **5 bước AI System Design**: SLA & Tải → Model & FPS mục tiêu → Luồng Online/Worker → Chống báo động giả → Xử lý khi GPU quá tải.
