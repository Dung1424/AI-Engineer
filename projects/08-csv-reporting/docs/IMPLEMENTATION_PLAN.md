# Kế hoạch Mây Reports — Repo 08
Bản chỉnh sau review: 2
Trạng thái: **Bản Trạm báo cáo CSV/Excel tự động có dẫn nguồn chuẩn thực tế (chế độ workspace local mở thẳng không cần đăng nhập) đã triển khai M1–M5 và M7; M6 đo độ chính xác phân loại văn bản tự do trên bộ dữ liệu doanh nghiệp thật còn mở**

## 1. Đích đến của bản đầu tiên
Mây Reports là trạm làm việc **Phân tích CSV/Excel & Báo cáo tự động có dẫn nguồn (CSV & Excel Grounded Reporting Workstation)** bằng **Go thuần + SQLite + Vue 3** mở thẳng vào workspace local cố định (`local-workspace`), gồm **đọc trực tiếp nhiều file CSV và Excel `.xlsx` bằng Go stdlib**, **chuẩn hóa Unicode NFC tiếng Việt** (tránh lệch dấu Mac NFD vs Windows NFC), **tự phát hiện quan hệ để Union (gộp kỳ) hoặc Left Join (ghép 2 bảng theo khóa)**, **tính toán chính xác tuyệt đối bằng `math/big.Rat` & làm tròn tỷ trọng `%` tổng đúng `100,0%` (Largest Remainder)**, **Batch AI Enrichment gom nhóm cột văn bản tự do có lọc ô trống & SQLite cache**, **hỏi thêm bằng tiếng Việt (NL-to-Query)**, **Báo cáo điều hành Cloudflare AI có kiểm định `fact_id`** và **xuất Word `.docx` chuẩn quản trị A4 (Times New Roman, 4 thẻ KPI, bảng 6 cột có Tổng cộng `100,0%`, chữ ký) / In PDF / Markdown / CSV / JSON**.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Workspace local cố định `local-workspace`, tải lẫn 1–5 file `.xlsx` và `.csv` (tối đa 5.000 dòng/bảng, 2–30 cột) | Đăng nhập đa người dùng, phân quyền RBAC theo phòng ban và xử lý file hàng triệu dòng trên DuckDB/PostgreSQL |
| Đọc `.xlsx` thuần Go (`sharedStrings`, `inlineStr`, ngày serial Excel), chuẩn hóa Unicode NFC, tự Union/Left Join, phát hiện dòng trùng và ngoại lai IQR | Chọn nhiều sheet trong cùng một workbook `.xlsx` và kết nối trực tiếp database nội bộ (PostgreSQL/BigQuery) |
| Go `math/big.Rat` tính chính xác, nhóm theo tháng đúng chiều thời gian, làm tròn tỷ trọng `%` tổng đúng `100,0%` (Largest Remainder) và truy vết từng dòng gốc | Công thức động tự định nghĩa giữa nhiều cột (`amount * quantity`) hoặc quy đổi đa ngoại tệ theo tỷ giá thời điểm |
| Cloudflare Llama 3.1 thực hiện đủ 3 vai trò có kiểm định JSON: Batch AI phân loại cột văn bản tự do (có lọc rác & cache SQLite), NL-to-Query tiếng Việt và Executive Brief gắn `fact_id` | Fine-tune mô hình phân loại chuyên ngành riêng hoặc tự động gửi báo cáo định kỳ qua Email/Slack |
| Xuất Word `.docx` chuẩn quản trị A4 (Times New Roman, 4 thẻ KPI, 6 cột + Tổng cộng `100,0%`, chữ ký), In PDF, Markdown, CSV chống công thức và JSON gốc | Nạp biểu mẫu Word hành chính cố định tùy biến theo từng cơ quan/doanh nghiệp |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Trạm báo cáo dùng thật | Đọc lẫn `.xlsx`/`.csv`, Unicode NFC, Auto Union/Left Join, Zero-click Auto-Report 3 góc nhìn, `big.Rat` + làm tròn `100,0%`, Batch AI Enrichment có SQLite `ai_text_cache`, NL-to-Query, Executive Brief gắn `fact_id`, giao diện Report-first Vue 3 và xuất Word `.docx` chuẩn quản trị | Chọn đa sheet `.xlsx`, template Word hành chính cố định theo đơn vị và hạ tầng queue/database phân tán |
| Kiểm chứng & bàn giao | Toàn bộ `go test -race` + `go vet` + `go mod verify`, `13/13` Vitest + `vite build`, đối chiếu `scripts/evaluate.py` với Python Decimal, smoke test live với Cloudflare AI thật và kiểm tra trực quan file Word `.docx` | Đánh giá độ chính xác phân loại văn bản tự do (macro-F1) trên tập phản hồi doanh nghiệp thật (M6) |

### Một hành trình để nghiệm thu
1. Mở thẳng **http://127.0.0.1:5182/** vào không gian làm việc `local-workspace` với thanh trạng thái **Cloudflare AI sẵn sàng** ngay trên đầu trang.
2. Chọn mẫu **2 bảng liên kết: Đơn hàng + Khách hàng** (hoặc tải cùng lúc `05-excel-orders-nfc.xlsx` + `01-join-customers.csv`) để xem hệ thống tự chuẩn hóa NFC, tự ghép bảng theo `customer_id`, tự tính 3 góc nhìn và tự viết Báo cáo điều hành.
3. Chuyển nhanh giữa các góc nhìn (**Danh mục**, **Diễn biến theo tháng**, **Phân khúc khách hàng**) và bấm trực tiếp vào một nhóm hoặc nút **Dòng nguồn** để đối chiếu từng dòng dữ liệu gốc.
4. Mở mẫu **Phản hồi & hủy đơn (cột ghi chú tự do)**, bấm **AI phân loại nhóm** để xem Cloudflare AI lọc bỏ ô trống, gom lô, lưu SQLite cache và trả ngay bảng thống kê tỷ trọng tổng đúng **`100,0%`**.
5. Bấm **Tải báo cáo → Word (.docx)** để mở tệp báo cáo quản trị A4 hoàn chỉnh (4 thẻ KPI, khung tóm tắt, bảng 6 cột kèm dòng **Tổng cộng `100,0%`** và chữ ký cuối trang).

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue 3 Report-first Workstation"] --> HTTP["Go net/http API & local-workspace"]
  HTTP --> WS["Workspace Service (ImportFiles / AutoReport / Enrich / Ask)"]
  WS --> Ingest["Ingest (CSV + pure-Go XLSX + NFC + Union/Left Join)"]
  WS --> Analytics["Analytics (big.Rat + Month Sort + 100,0% Largest Remainder)"]
  WS --> CF["Cloudflare Workers AI (Batch Classify / NL-to-Query / Brief)"]
  HTTP --> Worker["Async Brief Worker (Idempotency + Fact Validator)"]
  Worker --> CF
  Worker --> Store["SQLite Store (datasets / analyses / notes / ai_text_cache)"]
  WS --> Store
  HTTP --> Docx["Pure-Go OOXML Word (.docx) & Markdown/CSV/JSON Export"]
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | Tải nhiều file CSV/Excel, hiển thị báo cáo chuẩn Report-first, gợi ý AI phân loại cột văn bản tự do, chuyển góc nhìn nhanh, hỏi tiếng Việt, soi dòng nguồn Evidence và menu Tải báo cáo gọn | Không tự tính tổng/tỷ trọng hay thay đổi snapshot đã lưu |
| API & Export | Hợp đồng REST (`/api/datasets/upload`, `/enrich`, `/ask`, `/analyses/*`, `/export`), gắn `local-workspace`, kiểm Host/Origin và dựng Word `.docx` chuẩn quản trị bằng Go thuần | Không chạy SQL trực tiếp và không tự tính toán số liệu |
| Workspace & Worker | Điều phối nạp & ghép bảng, Zero-click AutoReport 3 góc nhìn, Batch AI Enrichment (lọc ô trống + cache + lô 25 mục), NL-to-Query và worker nền viết Executive Brief | Không giữ transaction DB trong lúc gọi Cloudflare AI |
| Ingest & Domain | Đọc CSV và `.xlsx` thuần Go, chuẩn hóa Unicode NFC (`nfc.go`), tự nhận biết Union/Left Join, lập hồ sơ cột (`free_text`, `dates`, `outliers`) và kiểm định `ExecutiveBrief` / `fact_id` | Thuần Go stdlib, không phụ thuộc HTTP, DB hay LLM |
| Analytics | Kiểm định truy vấn, lọc số/ngày/chữ NFC, sắp tháng tăng dần, tính chính xác bằng `math/big.Rat` và làm tròn tỷ trọng `100,0%` (`roundSharesTo100`) | Thuần xác định, tuyệt đối không gọi LLM hay làm tròn sớm |
| Cloudflare Provider | Gọi `@cf/meta/llama-3.1-8b-instruct-fast` cho `ClassifyTexts`, `PlanQuery` và `WriteBrief` với kiểm định JSON và retry an toàn | Không tự ghi DB và không bao giờ tính tổng số liệu |
| SQLite Store | Lưu 4 bảng (`datasets`, `analyses`, `notes`, `ai_text_cache`) trong transaction ngắn với chống trùng hash, idempotency và CAS revision | Không gọi model AI trong transaction |

## 3. Các mốc
### M0 — Nền tảng Go Exact Analytics, Snapshot và Evidence
**Trạng thái:** completed — Dựng nền tảng đọc CSV, tính toán chính xác bằng `math/big.Rat`, đối soát dòng dùng/bị loại, snapshot bất biến và truy vết dòng nguồn.

- Đảm bảo không làm tròn sớm dấu phẩy động và không biến ô sai số thành 0.

**Qua mốc:** `go test -race` và `scripts/evaluate.py` khớp tuyệt đối với Python Decimal. Commit dự kiến: `feat(csv-reporting): complete m0`.

### M1 — Thay Ollama bằng Cloudflare AI, Chế độ `local-workspace` & NL-to-Query
**Trạng thái:** completed — Gỡ bỏ hoàn toàn adapter Ollama, chuyển sang `local-workspace` mở thẳng không cần đăng nhập và tích hợp Cloudflare Llama 3.1 cho hỏi đáp tiếng Việt (`POST /api/datasets/{id}/ask`) và Báo cáo điều hành gắn `fact_id`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Chỉ gửi schema và vài giá trị mẫu khi dịch câu hỏi; Go kiểm định và tính toán 100% số liệu.

**Qua mốc:** NL-to-Query và Executive Brief chạy thật trên Cloudflare AI, vượt qua toàn bộ kiểm định JSON và chống `fact_id` ảo. Commit dự kiến: `feat(csv-reporting): complete m1`.

### M2 — Multi-File Auto Union/Left Join, Excel `.xlsx` thuần Go & Chuẩn hóa Unicode NFC
**Trạng thái:** completed — Cho phép tải 1–5 file lẫn `.xlsx` và `.csv`, đọc trực tiếp Excel `.xlsx` bằng Go stdlib (`sharedStrings`, `inlineStr`, ngày serial Excel), chuẩn hóa toàn bộ chữ tiếng Việt NFD→NFC và tự động gộp kỳ (Union) hoặc ghép bảng (Left Join) kèm tỷ lệ khớp.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Chữ tiếng Việt xuất từ macOS (NFD) và Windows (NFC) khớp 100% khi gom nhóm và ghép bảng.

**Qua mốc:** Upload lẫn `05-excel-orders-nfc.xlsx` + `01-join-customers.csv` tự Left Join khớp 10/10 dòng và gom đúng 3 thành phố NFC. Commit dự kiến: `feat(csv-reporting): complete m2`.

### M3 — Batch AI Enrichment (Phân loại cột văn bản tự do có lọc rác & SQLite cache)
**Trạng thái:** completed — Tự nhận diện cột văn bản tự do (`free_text`), bổ sung endpoint `POST /api/datasets/{id}/enrich` lọc bỏ ô trống/ngắn, khử trùng lặp, tra cứu bảng `ai_text_cache` rồi gửi theo lô 25 văn bản cho Cloudflare AI tạo cột `<cột>_ai_group` và tự chạy thống kê Go ngay.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Chạy lại trên cùng dữ liệu trúng cache SQLite, không tốn thêm token AI.

**Qua mốc:** Phân loại thành công mẫu `support-feedback` và `06-excel-feedback-freetext.xlsx`, lượt 2 đạt cache hit 100%. Commit dự kiến: `feat(csv-reporting): complete m3`.

### M4 — Giao diện Report-first Vue 3, Tỷ trọng `100,0%` & Xuất Word `.docx` chuẩn quản trị
**Trạng thái:** completed — Thiết kế lại giao diện lấy **Báo cáo chuẩn** làm trung tâm (Zero-click AutoReport 3 góc nhìn, menu **Tải báo cáo** gọn, thanh gợi ý AI phân loại cột, dòng **Tổng cộng `100,0%`**), làm tròn tỷ trọng bằng Largest Remainder, sắp diễn biến theo tháng tăng dần và nâng cấp xuất Word `.docx` chuẩn A4 (Times New Roman, `word/styles.xml`, 4 thẻ KPI, khung tóm tắt, bảng 6 cột có **Tổng cộng** và chữ ký).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Đã render ảnh thực tế file `.docx` qua QuickLook để kiểm tra trực quan bố cục, căn lề và độ rộng cột.

**Qua mốc:** `13/13` Vitest, `vue-tsc && vite build` và kiểm tra trực quan file Word `.docx` đều đạt chuẩn. Commit dự kiến: `feat(csv-reporting): complete m4`.

### M5 — Kiểm thử tự động toàn luồng & Dữ liệu mẫu thực chiến
**Trạng thái:** completed — Bổ sung 5 bộ mẫu tích hợp sẵn (gồm 2 bảng liên kết và phản hồi tự do), bộ file test `.xlsx`/`.csv` trong `test-data/`, bộ unit/integration test Go (`go test -race`) và kiểm thử đối chiếu `scripts/evaluate.py` cùng smoke test live với Cloudflare AI thật.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Mọi luồng chính (XLSX+CSV Join, NFC, Largest Remainder `100,0%`, Batch AI Enrichment + cache, NL-to-Query, Executive Brief, Word `.docx`) đều có test tự động bao phủ.

**Qua mốc:** Toàn bộ test backend, frontend và live smoke test đều xanh. Commit dự kiến: `feat(csv-reporting): complete m5`.

### M6 — Đo chất lượng phân loại văn bản tự do (macro-F1) trên bộ dữ liệu doanh nghiệp thật
**Trạng thái:** in_progress — Chờ bộ phản hồi/ghi chú khách hàng thực tế có gán nhãn thủ công (tối thiểu 200 dòng đa lĩnh vực) để đo độ chính xác gom nhóm của `ClassifyTexts` và hiệu chuẩn danh mục gợi ý.

- Xây dựng tập benchmark độc lập để so sánh tỷ lệ đồng thuận giữa AI phân loại lô và chuyên viên vận hành.

**Qua mốc:** Macro-F1 >= 0,85 trên tập phản hồi doanh nghiệp thật và độ trễ trung bình dưới 3 giây mỗi lô 25 văn bản. Commit dự kiến: `feat(csv-reporting): complete m6`.

### M7 — Đồng bộ tài liệu, sơ đồ kiến trúc và bản đồ code lên App học
**Trạng thái:** completed — Cập nhật đầy đủ README, kiến trúc, hợp đồng API, hướng dẫn đọc code, kế hoạch triển khai, sơ đồ Mermaid và bản đồ code (`project-code-map.json`) của Repo 08 trên ứng dụng học tập.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Đảm bảo giao diện học Repo 08 đầy đủ các tab Mục đích, Luồng hoạt động, Kiến trúc & code, Kế hoạch triển khai và Chạy dự án giống Repo 01–07.

**Qua mốc:** Toàn bộ test và build của `learning-app` xanh 100%. Commit dự kiến: `feat(csv-reporting): complete m7`.
