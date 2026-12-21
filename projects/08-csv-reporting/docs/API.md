# API repo 08 (Mây Reports)

Base mặc định `http://127.0.0.1:8017/api`; Vue gọi cùng origin qua Vite proxy. Bản học local dùng cố định không gian `local-workspace` (không cần đăng nhập).

| Method/path | Đầu vào | Kết quả |
| --- | --- | --- |
| GET `/workspace` | Không | Danh sách báo cáo, 5 bộ mẫu chuẩn, trạng thái Cloudflare AI |
| POST `/datasets/upload` | Multipart `files` (1–5 file `.xlsx`/`.csv`/`.tsv`), `title`, `delimiter` | 201 dataset (đã chuẩn hóa NFC, tự Union/Left Join) + `primary_analysis` + `auto_note` |
| POST `/samples/{name}` | `multi-orders-customers`, `support-feedback`, `ecommerce-3months`, `sales`, `data-quality` | 201 bộ mẫu + tự động chạy báo cáo chuẩn |
| GET `/datasets/{id}?page=1` | Trang 1–100 | Hồ sơ cột (`free_text`, `outliers`, `dates`), 50 dòng/trang, danh sách snapshot |
| POST `/datasets/{id}/analyses` | Query JSON | 201 snapshot phân tích (`big.Rat`, tỷ trọng `100,0%`) |
| POST `/datasets/{id}/ask` | `{"question": "..."}` | 201 bản dịch Query JSON từ Cloudflare AI + snapshot Go tính |
| POST `/datasets/{id}/enrich` | `{"column": "customer_note", "categories": []}` | 200 cột phân loại mới `<cột>_ai_group` (có lọc rác + SQLite cache) + snapshot Go tính |
| GET `/analyses/{id}` | Không | Snapshot và danh sách Báo cáo điều hành (`notes`) |
| GET `/analyses/{id}/evidence` | `scope`, `group_id`, `page` | Dòng gốc của phạm vi snapshot (`used`, `group`, `excluded`, `filtered`) |
| POST `/analyses/{id}/notes` | `request_id`, `provider` (`cloudflare` hoặc `template`) | 202 job viết Báo cáo điều hành hoặc replay |
| PUT `/notes/{id}/review` | `revision`, `status`, `note` | Lưu ghi chú đối chiếu theo CAS revision |
| GET `/analyses/{id}/export?format=...` | `docx`, `markdown`, `csv` hoặc `json` | Tệp báo cáo Word `.docx` chuẩn A4, Markdown, CSV chống công thức hoặc JSON gốc |
| DELETE `/datasets/{id}` | Không | 204 xóa cascade báo cáo/notes; từ chối nếu có note đang chạy |
| GET `/health/ready` | Không | Kiểm tra kết nối SQLite |

## Quy tắc truy vấn & số liệu chính xác

* **Metric:** `count`, `sum`, `mean`, `min`, `max` (khi `count` thì `value_column` rỗng).
* **Nhóm theo tháng:** đặt `group_by` là cột ngày và `group_by_period = "month"` (tự sắp xếp tăng dần theo thời gian `YYYY-MM`).
* **Tỷ trọng `%`:** làm tròn theo thuật toán phần dư lớn nhất (Largest Remainder) để tổng các nhóm không âm luôn đúng `100,0%`.
* **Chống bịa số & chống SQL injection:** không nhận SQL hay trường JSON thừa; AI chỉ sinh cấu hình JSON hoặc bám danh sách `fact_id` Go đã tính.
