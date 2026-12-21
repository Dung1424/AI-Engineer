# Kế hoạch Mây Notes — Repo 07
Bản chỉnh sau review: 1
Trạng thái: **Bản Call Center Intelligence & Grounded QA Workstation chuẩn thực tế đã triển khai M1–M5 và M7; M6 đo độ lệch AI–QA trên cuộc gọi tổng đài thật còn mở**

## 1. Đích đến của bản đầu tiên
Mây Notes là trạm làm việc **Xử lý cuộc gọi & Kiểm soát chất lượng tổng đài có dẫn nguồn (Call Center Intelligence & Grounded QA Workstation)** gồm xác thực Argon2id + RBAC 3 vai trò (`admin`, `reviewer`, `agent`), **chép lời tự động bằng `Cloudflare Whisper Large v3 Turbo`** (đã gỡ Whisper local/Ollama), **Ghi âm trực tiếp bằng Micro trình duyệt**, **Phân tích Cloudflare Llama 3.1 kèm Quote Grounding Validator**, **Chấm điểm nhân viên QA Scorecard 5 tiêu chí (100 điểm)**, **Phân tích cảm xúc khách hàng 3 chặng & rủi ro leo thang**, **Hàng đợi ưu tiên QA**, **Che PII tự động (SĐT/Email/CCCD)**, **Hiệu chỉnh điểm QA có Audit Trail** và **Xuất báo cáo Markdown / JSON / CSV**.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Tài khoản Argon2id, CSRF constant-time, RBAC 3 vai trò (`admin`/`reviewer`/`agent`) và Audit Trail `review_events` | SSO doanh nghiệp và đồng bộ danh bạ tổng đài PBX/SIP |
| Cloudflare Whisper Large v3 Turbo + ghi âm Micro (`MediaRecorder`) + tự chép lời và phân tích ngay sau upload | Streaming ASR thời gian thực (WebSocket live caption) và dual-channel telephony |
| Cloudflare Llama 3.1 trích tóm tắt, việc cần làm (`assignee`/`due`), QA Scorecard 5 tiêu chí & Cảm xúc 3 chặng có trích dẫn nguyên văn | Fine-tune rubric riêng cho từng ngành ngân hàng/bảo hiểm trên hàng nghìn cuộc gọi |
| Hàng đợi lọc ưu tiên QA (Rủi ro cao / Cảm xúc xấu / QA < 70 / Chờ duyệt), che PII và xuất Markdown / JSON / CSV | Tích hợp tự động đẩy ticket sang CRM (Salesforce/Zendesk) |
| Kiểm thử toàn luồng Cloudflare ASR WER + Cloudflare LLM thật trên 3 mẫu Việt/Anh (`30 pytest`, `13 Vitest`) | Đánh giá MAE giữa AI và QA Reviewer trên tập ghi âm tổng đài thật có nhiễu (M6) |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Trạm Call QA dùng thật | Auth/RBAC 3 vai trò, Migration `0002`, Cloudflare ASR + Micro recorder, QA Scorecard 5 tiêu chí, Customer Sentiment 3 chặng, Quote Grounding, PII Redaction, Markdown/JSON/CSV export, UI 3 cột mượt | Streaming audio thời gian thực và hạ tầng hàng đợi phân tán nhiều worker |
| Kiểm chứng & bàn giao | 30 test backend, 13 test frontend, benchmark thật chứng minh Cloudflare Whisper giảm 44%–100% lỗi tiếng Việt và chấm đúng diễn biến hạ hỏa, 3 tài khoản RBAC mẫu và đồng bộ lên ứng dụng học | Kiểm định độ lệch điểm AI–QA trên dữ liệu tổng đài thực tế |

### Một hành trình để nghiệm thu
1. Đăng nhập `qa@may.vn` (`MayNotes1234!`) — vai trò QA Reviewer (hoặc `admin@may.vn` để quản lý Đội ngũ, `agent@may.vn` để trải nghiệm góc nhìn nhân viên).
2. Mở cuộc gọi mẫu **Khách bức xúc giao trễ — Nhân viên hạ hỏa** và xem **QA Scorecard 5 tiêu chí** (0–100 điểm) cùng **Diễn biến cảm xúc 3 chặng** (`Tiêu cực → Trung tính → Tích cực`).
3. Bấm vào bất kỳ **Đoạn nguồn** nào trên thẻ tiêu chí hoặc tín hiệu cảm xúc để trình phát audio tua thẳng tới đúng giây đó trong hội thoại.
4. Bật công tắc **Che PII (SĐT/Email)** để ẩn số điện thoại `0912345678` và email, sau đó bấm **Xuất Markdown** hoặc **Xuất CSV** kiểm tra dữ liệu đã được bảo vệ.
5. Nhập điểm QA chốt và nhận xét trong form **Phê duyệt & hiệu chỉnh điểm QA**, lưu lại rồi mở tab **Lịch sử & Audit** để kiểm tra nhật ký audit.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue 3 Call QA Workstation"] --> MW["FastAPI Middleware (Auth + CSRF)"]
  MW --> Auth["AuthService (Argon2id + RBAC)"]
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
| Vue/composables | AuthPanel, ghi âm Micro, hàng đợi ưu tiên QA, đồng bộ audio ↔ bản chép, thẻ QA Scorecard & cảm xúc 3 chặng, che PII và retry giữ `request_id` | Không tự chấm điểm hay sửa trạng thái duyệt ở phía trình duyệt |
| API/dependencies | Hợp đồng HTTP (`/api/workspace`, `/api/calls/*`, `/api/auth/*`, `/api/admin/users`), CSRF constant-time và kiểm vai trò RBAC | Không chạy SQL trực tiếp hay tin vai trò từ client |
| AuthService | Hash Argon2id, phiên cookie, tạo và liệt kê thành viên trong cùng workspace | Không đọc/ghi bảng cuộc gọi hay báo cáo QA |
| CallService & JobManager | Chuẩn hóa audio, kiểm sẵn sàng provider, đặt job idempotent, chạy nền tuần tự và kiểm định trích dẫn | Không giữ khóa DB khi FFmpeg hoặc model AI đang chạy |
| Domain & Grounding | Schema QA Scorecard/Sentiment, kiểm câu trích dẫn nguyên văn, luật dự phòng xác định (vai trò, điểm QA, cảm xúc), che PII và render Markdown/CSV | Thuần Python, không phụ thuộc HTTP hay DB |
| AI & Audio Providers | FFmpeg 16 kHz, Cloudflare Whisper/LLM (không ghi token ra file tạm) | Không tự quyết định phiên bản hiện hành hay ghi DB |
| Repositories | Lưu 7 bảng (`users`, `auth_sessions`, `calls`, `transcripts`, `reports`, `review_events`, `jobs`) với transaction `BEGIN IMMEDIATE` | Không gọi model AI trong transaction |
| create_app | Lắp ghép dependency, kiểm `migration_head()` động và thiết lập readiness | Không chứa logic xử lý audio hay chấm điểm |

## 3. Các mốc
### M0 — Nền tảng Audio, Grounded Notes và CAS/Idempotency
**Trạng thái:** completed — Chuẩn hóa FFmpeg 16 kHz, ghi chú có dẫn nguồn nguyên văn (ban đầu dùng Whisper local và baseline trích đoạn, nay đã thay bằng Cloudflare), phiên bản bất biến và idempotency `request_id`.

- Đảm bảo âm thanh chuẩn hóa, không ghi đè dữ liệu cũ và bảo toàn bản chép nguồn theo từng báo cáo.

**Qua mốc:** Baseline vận hành ổn định với 25 test backend và 12 test frontend. Commit dự kiến: `feat(call-qa): complete m0`.

### M1 — Xác thực Argon2id, CSRF, RBAC 3 vai trò và Migration `0002`
**Trạng thái:** completed — Migration `0002_auth_qa_audit` (tự sao lưu SQLite trước khi nâng cấp), bảng `users`, `auth_sessions`, `review_events`, phân quyền `admin`/`reviewer`/`agent`, bảo vệ CSRF constant-time và CLI `create-user`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Chặn `agent` phê duyệt điểm QA, xóa cuộc gọi và quản trị người dùng với mã `403`.

**Qua mốc:** Tách biệt rõ 3 vai trò và ghi đầy đủ nhật ký audit khi chốt điểm QA. Commit dự kiến: `feat(call-qa): complete m1`.

### M2 — Cloudflare Whisper Large v3 Turbo, ghi âm Micro & tự xử lý sau upload
**Trạng thái:** completed — Tích hợp Cloudflare `@cf/openai/whisper-large-v3-turbo` chạy trong worker thread không ghi token ra đĩa, thêm ghi âm Micro (`MediaRecorder`) và chuỗi tự động chép lời → phân tích ngay sau upload; Whisper local và Ollama đã được gỡ.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Kéo WER tiếng Việt mẫu ngắn từ `0,1316` xuống `0,0000` và giảm `44%` lỗi trên cuộc gọi khiếu nại 81 giây.

**Qua mốc:** Chép lời tiếng Việt nhanh và chính xác trên cả 3 mẫu (đối chiếu số đo Whisper local trước khi gỡ trong EVALUATION). Commit dự kiến: `feat(call-qa): complete m2`.

### M3 — Cloudflare LLM Call Analyzer, QA Scorecard 5 tiêu chí & Customer Sentiment 3 chặng
**Trạng thái:** completed — Tích hợp `@cf/meta/llama-3.1-8b-instruct-fast` tạo tóm tắt, hành động (`assignee`/`due`), bảng điểm nhân viên 5 tiêu chí (100 điểm), cảm xúc khách hàng 3 chặng (`opening → middle → closing`), rủi ro leo thang và kiểm trích dẫn nguyên văn (`validate_report`).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Mọi điểm số và tín hiệu cảm xúc đều gắn trích dẫn nhảy thẳng tới giây tương ứng trong audio.

**Qua mốc:** 100% đầu ra vượt qua bộ kiểm định trích dẫn và điểm hợp lệ. Commit dự kiến: `feat(call-qa): complete m3`.

### M4 — Giao diện Vue 3 Call QA Workstation 3 cột, Che PII & Xuất Markdown/CSV
**Trạng thái:** completed — Nâng cấp UI 3 cột mượt không chớp trang gồm KPI tổng quan, hàng đợi lọc ưu tiên QA, tìm kiếm trong bản chép, nhãn vai trò NV/KH, công tắc che PII (SĐT/Email/CCCD), xuất Markdown/JSON/CSV, form hiệu chỉnh điểm QA và quản trị Đội ngũ.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Loại bỏ tình trạng chớp màn hình khi chuyển cuộc gọi và giữ mọi thao tác gọn gàng trên 1 màn hình làm việc.

**Qua mốc:** 13/13 Vitest và `vue-tsc + vite build` sạch lỗi. Commit dự kiến: `feat(call-qa): complete m4`.

### M5 — Đánh giá thực nghiệm Cloudflare ASR + Cloudflare LLM và Kiểm thử toàn luồng
**Trạng thái:** completed — Hoàn thiện 30 bài kiểm thử backend (`pytest` + `ruff`), 13 bài kiểm thử frontend (`vitest`), tạo mẫu gọi leo thang tiếng Việt 80,9 giây và chạy `scripts/evaluate.py` với model thật.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Ghi nhận đầy đủ bằng chứng chạy thật trong `docs/EVALUATION.md` và `backend/runtime/evaluation_report.json`.

**Qua mốc:** Toàn bộ test tự động và phép đo thực tế đều đạt. Commit dự kiến: `feat(call-qa): complete m5`.

### M6 — Đo độ lệch AI–QA (MAE) trên tập cuộc gọi tổng đài thật có nhiễu
**Trạng thái:** in_progress — Chờ bộ ghi âm tổng đài thật (nhiều giọng vùng miền, nhiễu nền, nói chồng giọng) có nhãn điểm từ QA Reviewer để hiệu chuẩn trọng số rubric và ngưỡng rủi ro leo thang.

- Xây dựng tập đánh giá thực tế tối thiểu 50 cuộc gọi có gán nhãn QA độc lập.

**Qua mốc:** MAE giữa điểm AI và QA Reviewer < 8 điểm/100 và recall phát hiện ca rủi ro cao >= 90%. Commit dự kiến: `feat(call-qa): complete m6`.

### M7 — Đồng bộ tài liệu, 3 tài khoản RBAC mẫu và ứng dụng học tập
**Trạng thái:** completed — Cập nhật toàn bộ tài liệu kiến trúc/đánh giá của Repo 07, khởi tạo 3 tài khoản phân quyền mẫu, nạp sẵn 3 cuộc gọi mẫu đã phân tích và đồng bộ đầy đủ sơ đồ, bản đồ code, hướng dẫn chạy lên `learning-app`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Đảm bảo người học mở ứng dụng học là thấy ngay kiến trúc mới, bản đồ module và lệnh chạy thực tế.

**Qua mốc:** Toàn bộ test `learning-app` xanh và server chạy ổn định. Commit dự kiến: `feat(call-qa): complete m7`.
