# Công nghệ & Cấu hình Cloudflare Workers AI

## 1. Lớp xử lý xác định bằng Go thuần (chạy offline 100%)

* **Backend:** Go `net/http`, `encoding/csv`, `archive/zip` + `encoding/xml` (đọc trực tiếp Excel `.xlsx` và xuất Word `.docx` không cần thư viện ngoài), `math/big.Rat` (tính toán chính xác tuyệt đối) và `modernc.org/sqlite` (SQLite thuần Go).
* **Chuẩn hóa tiếng Việt & làm tròn chuẩn báo cáo:** `domain.NormalizeNFC` chuẩn hóa Unicode NFD (macOS) sang NFC (Windows); `roundSharesTo100` bảo đảm tổng tỷ trọng các nhóm luôn đúng `100,0%`.
* **Chế độ dự phòng không cần AI:** Luôn giữ chế độ **Mẫu xác định (`template`)** để dựng tóm tắt có dẫn nguồn ngay cả khi chưa cấu hình token Cloudflare AI.

## 2. Cấu hình Cloudflare Workers AI

Repo sử dụng model mặc định `@cf/meta/llama-3.1-8b-instruct-fast` cho 3 tác vụ có kiểm định JSON chặt:

1. **Batch AI Enrichment (`ClassifyTexts`):** Phân loại cột văn bản tự do theo lô 25 mục (đã lọc ô trống/ngắn và tra cứu SQLite `ai_text_cache` trước).
2. **Hỏi đáp tiếng Việt (`PlanQuery`):** Chỉ nhận schema cột + tối đa 6 giá trị mẫu (không gửi toàn bộ dữ liệu gốc) để dịch thành Query JSON.
3. **Báo cáo điều hành (`WriteBrief`):** Chỉ nhận danh sách `facts` đã được Go tính và định dạng sẵn, bắt buộc gắn `fact_id` hợp lệ.

Tạo file `backend/.env` từ `backend/.env.example`:

```bash
REPORT_CLOUDFLARE_ACCOUNT_ID=<account_id_cua_ban>
REPORT_CLOUDFLARE_API_TOKEN=<api_token_cua_ban>
REPORT_CLOUDFLARE_MODEL=@cf/meta/llama-3.1-8b-instruct-fast
```

Script `python3 scripts/dev.py` tự động nạp `backend/.env` trước khi khởi động API Go và giao diện Vue. Không commit file `.env` lên Git.
