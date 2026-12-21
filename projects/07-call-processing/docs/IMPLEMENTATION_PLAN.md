# Kế hoạch Mây Notes — Repo 07
Bản chỉnh sau review: 2
Trạng thái: **Bản Call Center Intelligence & Grounded QA Workstation chuẩn thực tế (chế độ workspace local mở thẳng không cần đăng nhập) đã triển khai M1–M5 và M7; M6 đo độ lệch AI–QA trên cuộc gọi tổng đài thật còn mở**

## 1. Đích đến của bản đầu tiên
Mây Notes là trạm làm việc **Xử lý cuộc gọi & Kiểm soát chất lượng tổng đài có dẫn nguồn (Call Center Intelligence & Grounded QA Workstation)** mở thẳng vào workspace local cố định (`local-workspace`) toàn quyền, gồm **chép lời tự động bằng `Cloudflare Whisper Large v3 Turbo`** (đã gỡ Whisper local/Ollama), **Ghi âm trực tiếp bằng Micro trình duyệt**, **Phân tích Cloudflare Llama 3.1 kèm Quote Grounding Validator**, **Bộ tiêu chí QA động (Dynamic QA Rubric: 3 mẫu CSKH/Sales/Bảo hành, sửa trọng số 100 điểm, mô tả mốc điểm Scoring Anchor & Luật điểm liệt Fatal Error có dẫn chứng)**, **Phân tích cảm xúc khách hàng 3 chặng & rủi ro leo thang**, **Hàng đợi ưu tiên QA**, **Che PII tự động (SĐT/Email/CCCD)**, **Hiệu chỉnh điểm QA có Audit Trail** và **Xuất báo cáo Markdown / JSON / CSV**.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Chế độ workspace local dùng chung `local-workspace`, mở vào thẳng toàn quyền + Audit Trail `review_events` | SSO doanh nghiệp, đăng nhập đa người dùng và đồng bộ danh bạ tổng đài PBX/SIP |
| Cloudflare Whisper Large v3 Turbo + ghi âm Micro (`MediaRecorder`) + tự chép lời và phân tích ngay sau upload & sau khi hiệu chỉnh bản chép | Streaming ASR thời gian thực (WebSocket live caption) và dual-channel telephony |
| Cloudflare Llama 3.1 trích tóm tắt, việc cần làm (`assignee`/`due`), **QA Scorecard theo bộ tiêu chí động (`qa_rubrics`, 3 preset, Scoring Anchors, Fatal Error)** & Cảm xúc 3 chặng có trích dẫn nguyên văn | Fine-tune mô hình riêng trên hàng nghìn cuộc gọi có gán nhãn doanh nghiệp |
| Hàng đợi lọc ưu tiên QA (Rủi ro cao / Cảm xúc xấu / QA < 70 / Chờ duyệt), che PII và xuất Markdown / JSON / CSV | Tích hợp tự động đẩy ticket sang CRM (Salesforce/Zendesk) |
| Kiểm thử toàn luồng Cloudflare ASR WER + Cloudflare LLM thật + QA Rubric động trên 3 mẫu Việt/Anh (`28 pytest`, `16 Vitest`) | Đánh giá MAE giữa AI và QA Reviewer trên tập ghi âm tổng đài thật có nhiễu (M6) |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Trạm Call QA dùng thật | Workspace local mở thẳng, Migration `0003` (`qa_rubrics` + QA/Sentiment + Audit Trail `review_events`), Cloudflare ASR + Micro recorder, Bộ tiêu chí QA động (3 preset, Scoring Anchors, Fatal Error), Customer Sentiment 3 chặng, Quote Grounding, PII Redaction, Markdown/JSON/CSV export, UI 3 cột cuộn độc lập + popover Trạng thái AI | Streaming audio thời gian thực, SSO đa tenant và hạ tầng hàng đợi phân tán nhiều worker |
| Kiểm chứng & bàn giao | 28 test backend, 16 test frontend, benchmark thật chứng minh Cloudflare Whisper giảm 44%–100% lỗi tiếng Việt và chấm đúng diễn biến hạ hỏa, sẵn dữ liệu mẫu trên `local-workspace` | Kiểm định độ lệch điểm AI–QA trên dữ liệu tổng đài thực tế |

### Một hành trình để nghiệm thu
1. Mở thẳng **http://127.0.0.1:5181/** vào giao diện 3 cột cuộn độc lập với đầy đủ quyền thao tác trong `local-workspace`.
2. Mở cuộc gọi mẫu **Khách bức xúc giao trễ — Nhân viên hạ hỏa** và xem **QA Scorecard 5 tiêu chí** (0–100 điểm) cùng **Diễn biến cảm xúc 3 chặng** (`Tiêu cực → Trung tính → Tích cực`).
3. Bấm vào bất kỳ **Đoạn nguồn** nào trên thẻ tiêu chí hoặc tín hiệu cảm xúc để trình phát audio tua thẳng tới đúng giây đó trong hội thoại.
4. Bật công tắc **Che PII** để ẩn số điện thoại `0912345678` và email, sau đó bấm **Xuất Markdown** hoặc **Xuất CSV** kiểm tra dữ liệu đã được bảo vệ.
5. Nhập điểm QA chốt và nhận xét trong form **Phê duyệt & hiệu chỉnh điểm QA**, lưu lại rồi mở tab **Lịch sử & Audit** để kiểm tra nhật ký `review_events`.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue 3 Call QA Workstation"] --> MW["FastAPI Middleware (Origin + Body Limit + local-workspace)"]
  MW --> Service["CallService"]
  Service --> FF["FFmpeg Mono 16 kHz"]
  FF --> Repo["CallRepository (SQLite WAL)"]
  Service --> JM["JobManager (CAS + Idempotency)"]
  JM --> Pipe["CloudflarePipeline"]
  Pipe --> CF["Cloudflare Workers AI (Whisper v3 + Llama 3.1)"]
  CF --> Val["Quote Grounding & QA Validator"]
  Val --> Repo
  Repo --> PII["PII Redaction & Markdown/CSV Export"]
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | Ghi âm Micro, hàng đợi ưu tiên QA, cấu hình Bộ tiêu chí QA động (`RubricModal`), popover Trạng thái AI & Model, đồng bộ audio ↔ bản chép, thẻ QA Scorecard & cảnh báo điểm liệt, cảm xúc 3 chặng, che PII và retry giữ `request_id` | Không tự chấm điểm hay sửa trạng thái duyệt ở phía trình duyệt |
| API/middleware | Hợp đồng HTTP (`/api/workspace`, `/api/rubric`, `/api/calls/*`), gắn `owner_id = "local-workspace"`, kiểm Origin và giới hạn dung lượng body | Không chạy SQL trực tiếp hay chứa logic AI |
| CallService & JobManager | Chuẩn hóa audio, kiểm sẵn sàng provider, đặt job idempotent, tự chép lời/phân tích lại, chạy nền tuần tự và kiểm định trích dẫn | Không giữ khóa DB khi FFmpeg hoặc model AI đang chạy |
| Domain & Grounding | Bộ tiêu chí QA động (`rubrics.py`), schema QA Scorecard/Fatal Error/Sentiment, kiểm câu trích dẫn nguyên văn, luật dự phòng xác định (vai trò, điểm QA, cảm xúc), che PII và render Markdown/CSV | Thuần Python, không phụ thuộc HTTP hay DB |
| AI & Audio Providers | FFmpeg 16 kHz, Cloudflare Whisper/LLM nạp rubric động vào prompt (không ghi token ra file tạm) | Không tự quyết định phiên bản hiện hành hay ghi DB |
| Repositories | Lưu 6 bảng (`qa_rubrics`, `calls`, `transcripts`, `reports`, `review_events`, `jobs`) với transaction `BEGIN IMMEDIATE` | Không gọi model AI trong transaction |
| create_app | Lắp ghép dependency, kiểm `migration_head()` động và thiết lập readiness (`scope: local_workspace`) | Không chứa logic xử lý audio hay chấm điểm |

## 3. Các mốc
### M0 — Nền tảng Audio, Grounded Notes và CAS/Idempotency
**Trạng thái:** completed — Chuẩn hóa FFmpeg 16 kHz, ghi chú có dẫn nguồn nguyên văn (ban đầu dùng Whisper local và baseline trích đoạn, nay đã thay bằng Cloudflare), phiên bản bất biến và idempotency `request_id`.

- Đảm bảo âm thanh chuẩn hóa, không ghi đè dữ liệu cũ và bảo toàn bản chép nguồn theo từng báo cáo.

**Qua mốc:** Baseline vận hành ổn định với bộ kiểm thử backend và frontend. Commit dự kiến: `feat(call-qa): complete m0`.

### M1 — Lược đồ QA/Sentiment, Review Audit Trail và Migration `0002`
**Trạng thái:** completed — Migration `0002_auth_qa_audit` (tự sao lưu SQLite trước khi nâng cấp) bổ sung `calls.agent_name`, các cột chỉ mục `qa_score`/`final_qa_score`/`sentiment_*`/`escalation_risk` trên `reports` và bảng nhật ký `review_events`, vận hành trực tiếp trên workspace local cố định `local-workspace`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Bảo vệ request bằng kiểm Origin, giới hạn dung lượng body và ghi đầy đủ nhật ký `review_events` mỗi lần đối chiếu & chốt điểm QA.

**Qua mốc:** Mở ứng dụng là vào thẳng kho cuộc gọi `local-workspace` toàn quyền và lưu trọn vẹn lịch sử audit QA. Commit dự kiến: `feat(call-qa): complete m1`.

### M2 — Cloudflare Whisper Large v3 Turbo, ghi âm Micro & tự xử lý sau upload
**Trạng thái:** completed — Tích hợp Cloudflare `@cf/openai/whisper-large-v3-turbo` chạy trong worker thread không ghi token ra đĩa, thêm ghi âm Micro (`MediaRecorder`) và chuỗi tự động chép lời → phân tích ngay sau upload (cũng như tự phân tích lại sau khi hiệu chỉnh bản chép); Whisper local và Ollama đã được gỡ.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Kéo WER tiếng Việt mẫu ngắn từ `0,1316` xuống `0,0000` và giảm `44%` lỗi trên cuộc gọi khiếu nại 81 giây.

**Qua mốc:** Chép lời tiếng Việt nhanh và chính xác trên cả 3 mẫu (đối chiếu số đo Whisper local trước khi gỡ trong EVALUATION). Commit dự kiến: `feat(call-qa): complete m2`.

### M3 — Cloudflare LLM Call Analyzer, Bộ tiêu chí QA động (Rubric + Fatal Error) & Cảm xúc 3 chặng
**Trạng thái:** completed — Tích hợp `@cf/meta/llama-3.1-8b-instruct-fast` nạp động bộ tiêu chí QA từ bảng `qa_rubrics` (Migration `0003`, 3 mẫu CSKH / Sales / Bảo hành, chỉnh trọng số 100 điểm, mô tả mốc điểm Scoring Anchor và Luật điểm liệt Fatal Error bắt buộc có trích dẫn nguyên văn) cùng tóm tắt, hành động (`assignee`/`due`), cảm xúc khách hàng 3 chặng (`opening → middle → closing`) và rủi ro leo thang.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Mọi điểm số và tín hiệu cảm xúc đều gắn trích dẫn nhảy thẳng tới giây tương ứng trong audio.

**Qua mốc:** 100% đầu ra vượt qua bộ kiểm định trích dẫn và điểm hợp lệ. Commit dự kiến: `feat(call-qa): complete m3`.

### M4 — Giao diện Vue 3 Call QA Workstation 3 cột, Cấu hình Rubric QA, Che PII & Xuất Markdown/CSV
**Trạng thái:** completed — Nâng cấp UI 3 cột cuộn độc lập gọn gàng gồm KPI tổng quan, hàng đợi lọc ưu tiên QA, nút **Tiêu chí QA** (`RubricModal.vue` chọn 3 preset, sửa tiêu chí/mốc điểm/luật điểm liệt, kiểm tổng = 100đ trực tiếp), hộp cảnh báo **Vi phạm điểm liệt** có nút nhảy giây audio, popover Trạng thái AI & Model thật trên Topbar, tìm kiếm trong bản chép, nhãn vai trò NV/KH, công tắc che PII (SĐT/Email/CCCD), xuất Markdown/JSON/CSV và form hiệu chỉnh điểm QA.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Loại bỏ tình trạng chớp màn hình khi chuyển cuộc gọi và giữ mọi thao tác gọn gàng trên 1 màn hình làm việc.

**Qua mốc:** 16/16 Vitest và `vue-tsc + vite build` sạch lỗi. Commit dự kiến: `feat(call-qa): complete m4`.

### M5 — Đánh giá thực nghiệm Cloudflare ASR + Cloudflare LLM và Kiểm thử toàn luồng
**Trạng thái:** completed — Hoàn thiện 28 bài kiểm thử backend (`pytest` + `ruff`), 16 bài kiểm thử frontend (`vitest`), tạo mẫu gọi leo thang tiếng Việt 80,9 giây và chạy `scripts/evaluate.py` với model thật.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Ghi nhận đầy đủ bằng chứng chạy thật trong `docs/EVALUATION.md` và `backend/runtime/evaluation_report.json`.

**Qua mốc:** Toàn bộ test tự động và phép đo thực tế đều đạt. Commit dự kiến: `feat(call-qa): complete m5`.

### M6 — Đo độ lệch AI–QA (MAE) trên tập cuộc gọi tổng đài thật có nhiễu
**Trạng thái:** in_progress — Chờ bộ ghi âm tổng đài thật (nhiều giọng vùng miền, nhiễu nền, nói chồng giọng) có nhãn điểm từ QA Reviewer để hiệu chuẩn trọng số rubric và ngưỡng rủi ro leo thang.

- Xây dựng tập đánh giá thực tế tối thiểu 50 cuộc gọi có gán nhãn QA độc lập.

**Qua mốc:** MAE giữa điểm AI và QA Reviewer < 8 điểm/100 và recall phát hiện ca rủi ro cao >= 90%. Commit dự kiến: `feat(call-qa): complete m6`.

### M7 — Đồng bộ tài liệu và dữ liệu mẫu `local-workspace`
**Trạng thái:** completed — Cập nhật toàn bộ tài liệu kiến trúc/kế hoạch/báo cáo của Repo 07 theo chế độ mở thẳng `local-workspace`, gộp sẵn kho cuộc gọi local hiện có và đồng bộ đầy đủ sơ đồ, bản đồ code, hướng dẫn chạy.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Đảm bảo người học mở ứng dụng là vào thẳng trạm làm việc QA với đầy đủ cuộc gọi và báo cáo đã phân tích.

**Qua mốc:** Toàn bộ test backend, frontend và production build đều xanh. Commit dự kiến: `feat(call-qa): complete m7`.
