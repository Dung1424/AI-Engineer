# Báo cáo triển khai — Mây Reports (Repo 08)

## Tóm tắt kết quả đã hoàn thành

Repo 08 (`projects/08-csv-reporting`) đã được nâng cấp toàn diện thành **Mây Reports — Trạm báo cáo CSV/Excel tự động có dẫn nguồn** vận hành trực tiếp trên `local-workspace` không cần đăng nhập:

1. **Đọc trực tiếp CSV & Excel `.xlsx` thuần Go + Chuẩn hóa Unicode NFC:**
   - Hỗ trợ tải cùng lúc 1–5 file lẫn `.xlsx`, `.csv`, `.tsv`; tự nhận diện dấu phân cách, giải nén OOXML `.xlsx` (hỗ trợ `sharedStrings`, `inlineStr`, ngày serial Excel) hoàn toàn bằng thư viện chuẩn Go.
   - Chuẩn hóa toàn bộ tên cột, ô dữ liệu và giá trị lọc từ Unicode tổ hợp NFD (macOS) sang NFC (Windows), giúp tự động **Union (gộp nhiều kỳ)** hoặc **Left Join (ghép 2 bảng theo khóa duy nhất)** chính xác 100%.
2. **Tính toán chính xác tuyệt đối & Tỷ trọng luôn đúng `100,0%`:**
   - Mọi phép tính (`count`, `sum`, `mean`, `min`, `max`) chạy bằng số hữu tỷ `math/big.Rat` trong Go, không bao giờ để AI tự cộng trừ.
   - Diễn biến theo tháng (`YYYY-MM`) tự sắp xếp theo trình tự thời gian tăng dần; tỷ trọng `%` làm tròn bằng thuật toán phần dư lớn nhất (`roundSharesTo100`) để tổng các nhóm luôn khớp `100,0%`.
   - Tự lập hồ sơ chất lượng dữ liệu: ô trống, dòng trùng lặp, giá trị ngoại lai (IQR outlier) và cột văn bản tự do (`free_text`).
3. **Đủ 3 vai trò thực chiến của Cloudflare Workers AI (`@cf/meta/llama-3.1-8b-instruct-fast`):**
   - **Batch AI Enrichment (`POST /api/datasets/{id}/enrich`):** Lọc bỏ ô trống/ngắn để tiết kiệm token, khử trùng lặp, tra cứu bảng SQLite `ai_text_cache` trước, rồi gửi theo lô 25 mục để gom nhóm cột văn bản tự do thành cột `<cột>_ai_group` và tự chạy thống kê Go ngay.
   - **NL-to-Query (`POST /api/datasets/{id}/ask`):** Chỉ đọc schema và vài giá trị mẫu để dịch câu hỏi tiếng Việt sang Query JSON; Go kiểm định và tính toán.
   - **Zero-click Auto-Report & Grounded Executive Brief:** Tải file là tự tính tối đa 3 góc nhìn cốt lõi và tự viết Báo cáo điều hành gắn `fact_id` có kiểm chứng.
4. **Xuất Word `.docx` chuẩn quản trị & Giao diện Report-first:**
   - Sinh trực tiếp file Word `.docx` bằng Go thuần (Times New Roman, `word/styles.xml`, 4 thẻ KPI tổng quan, khung Callout tóm tắt điều hành, bảng 6 cột `STT | Hạng mục | Số dòng | Giá trị | Tỷ trọng | Ghi chú`, dòng **Tổng cộng `100,0%`**, lưu ý chất lượng không trùng lặp và khối chữ ký cuối trang).
   - Giao diện Vue 3 đặt **Báo cáo chuẩn** làm mặc định với menu **Tải báo cáo** gọn (Word `.docx`, In/Lưu PDF, Markdown, CSV, JSON), nút chuyển góc nhìn nhanh, thanh gợi ý AI phân loại cột và hộp thoại soi từng dòng gốc (**Evidence**).

## Bằng chứng kiểm thử & chạy thật

- **Backend Go:** `go test -race -count=1 ./...`, `go vet ./...`, `go mod verify` xanh toàn bộ trên 6 package.
- **Frontend Vue:** `13/13 Vitest passed`, `vue-tsc --noEmit && vite build` sạch lỗi.
- **Đối chiếu & Live Cloudflare AI:**
  - `scripts/evaluate.py` khớp tuyệt đối số liệu Go với Python Decimal (`3.730.000` và `3/10`).
  - Live test trộn `05-excel-orders-nfc.xlsx` + `01-join-customers.csv`: Left Join khớp `10/10` dòng, NFD/NFC gom đúng 3 thành phố (`Hà Nội`, `TP.HCM`, `Đà Nẵng`).
  - Live test `06-excel-feedback-freetext.xlsx`: Cloudflare AI phân loại 10 dòng, bỏ qua 2 ô trống/ngắn, tổng tỷ trọng `100,0%`, chạy lại trúng `9/9` cache SQLite, xuất file Word `.docx` (5,8 KB) và đã kiểm tra trực quan bằng ảnh render QuickLook.
