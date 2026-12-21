# Kiến trúc Repo 07 — Mây Notes (Call Center Intelligence & Grounded QA)

Đây là modular monolith chuẩn thực tế cho hệ thống kiểm soát chất lượng cuộc gọi tổng đài chạy trực tiếp ở chế độ workspace local cố định (`local-workspace`): giao diện Vue 3 (3 cột cuộn độc lập gọn gàng, mở vào thẳng không cần đăng nhập) gọi FastAPI qua Vite proxy `/api`; lớp middleware kiểm Origin, giới hạn dung lượng body và gắn `X-Request-ID`; `JobManager` điều phối bất đồng bộ chuỗi tự động: upload → chép lời (`cloudflare_whisper`) → phân tích (`cloudflare_llm`); kết quả bắt buộc qua bộ kiểm chứng trích dẫn (`validate_report`) trước khi lưu vào SQLite WAL.

## Các lớp

| Lớp | File/thư mục | Trách nhiệm |
| --- | --- | --- |
| Giao diện | `frontend/src/App.vue`, `composables/useCalls.ts`, `components/{TranscriptPanel,NotesPanel,UploadDialog,RubricModal}.vue` | Ghi âm Micro (`MediaRecorder`), hàng đợi ưu tiên QA, đồng bộ audio ↔ bản chép, cấu hình bộ tiêu chí QA động + luật điểm liệt (`RubricModal`), popover Trạng thái AI & Model thật trên Topbar, thẻ điểm QA & cảnh báo điểm liệt, cảm xúc 3 chặng, che PII và xuất báo cáo |
| HTTP & Middleware | `api/routes.py`, `api/middleware.py` | Hợp đồng REST dùng chung workspace `local-workspace` (cuộc gọi, `GET/PUT /api/rubric`), kiểm Origin, giới hạn dung lượng body, `X-Request-ID`, `Cache-Control: no-store` và `X-Content-Type-Options: nosniff` |
| Điều phối nghiệp vụ | `services/calls.py`, `services/jobs.py` | Chuẩn hóa audio, kiểm khả năng provider, đặt job có idempotency (`request_id`) + CAS (`revision`), tự chép lời & tự phân tích lại khi upload/hiệu chỉnh, chạy nền tuần tự và kiểm định đầu ra |
| Quy tắc miền | `domain/schemas.py`, `domain/rubrics.py`, `domain/validation.py`, `domain/call_rules.py`, `domain/pii.py` | Bộ tiêu chí QA động (3 preset, mốc điểm, luật điểm liệt), schema QA Scorecard & Customer Sentiment 3 chặng, kiểm trích dẫn nguyên văn chống bịa (kể cả dẫn chứng điểm liệt), suy luận vai trò người nói, chấm điểm dự phòng xác định, che PII (SĐT/Email/CCCD) và render Markdown/CSV |
| Tích hợp AI & Audio | `providers/audio.py`, `providers/cloudflare.py`, `providers/pipeline.py` | FFmpeg mono 16 kHz, Cloudflare Workers AI (`whisper-large-v3-turbo` & `llama-3.1-8b-instruct-fast` nạp rubric động vào prompt, khớp quote an toàn và lọc câu Whisper tự bịa) |
| Lưu trữ | `repositories/models.py`, `repositories/calls.py`, `database.py`, `migrations/` | 6 bảng nghiệp vụ SQLite WAL với Alembic `0003_qa_rubric`, transaction ngắn `BEGIN IMMEDIATE`, cấu hình rubric động, snapshot bất biến và Audit Trail `review_events` |

## Luồng xử lý chính

```mermaid
flowchart TD
    UI["Vue 3 Call QA Workstation"] --> MW["FastAPI Middleware (Origin + Body Limit + local-workspace)"]
    MW --> Service["CallService"]
    Service --> FF["FFmpeg Chuẩn hóa 16 kHz"]
    FF --> Repo["CallRepository (SQLite WAL)"]
    Service --> JM["JobManager (Idempotency + CAS)"]
    JM --> Pipe["CloudflarePipeline"]
    Pipe --> CF["Cloudflare Workers AI (Whisper v3 / Llama 3.1)"]
    CF --> Val["Quote Grounding & QA Validator"]
    Val --> Repo
    Repo --> Export["PII Redaction + Markdown / JSON / CSV"]
```

## Database: 6 bảng SQLite WAL (Migration `0003`)

```mermaid
erDiagram
    qa_rubrics ||--o{ calls : scores_workspace
    calls ||--o{ transcripts : versions
    calls ||--o{ reports : owns
    transcripts ||--o{ reports : source
    calls ||--o{ jobs : processes
    calls ||--o{ review_events : audits
    reports ||--o{ review_events : logs
```

| Bảng | Vai trò và ràng buộc chính |
| --- | --- |
| `qa_rubrics` | Cấu hình bộ tiêu chí QA động theo `owner_id`: tên bộ tiêu chí, danh sách tiêu chí (tổng `max_score = 100`, kèm `scoring_guide`) và danh sách luật điểm liệt `fatal_rules` |
| `calls` | Kho cuộc gọi dùng chung `owner_id = 'local-workspace'`, `agent_name`, audio WAV chuẩn hóa, `audio_hash` chống trùng, `revision`, `current_version` |
| `transcripts` | Snapshot bản chép bất biến (`reference`, `cloudflare_whisper`, `manual`) kèm nhãn vai trò người nói `speaker` |
| `reports` | Kết quả phân tích có dẫn nguồn gắn chặt `(call_id, transcript_version)` kèm cột chỉ mục `qa_score`, `final_qa_score`, `sentiment_label`, `sentiment_score`, `escalation_risk` |
| `review_events` | Nhật ký đối chiếu QA (Audit Trail): người duyệt (`local@may.vn`), điểm chốt `final_qa_score`, trạng thái, nhận xét và mốc thời gian |
| `jobs` | Trạng thái tác vụ nền, chống chạy trùng bằng `request_id` + `payload_hash` và partial unique index chỉ cho 1 job active/cuộc gọi |

## Cơ chế chống bịa (Grounding Validator) & bảo mật bí mật

1. **Chống bịa trích dẫn (Quote Grounding & Fatal Error):** Mọi nhận định trong `key_points`, `decisions`, `actions`, từng tiêu chí của `agent_scorecard`, từng tín hiệu của `customer_sentiment` và đặc biệt là mọi **vi phạm điểm liệt (`fatal_violations`)** đều phải kèm `segment_id` hợp lệ và câu `quote` nằm nguyên văn trong bản chép nguồn. Nếu LLM báo vi phạm điểm liệt nhưng không có câu trích dẫn khớp bản chép qua `_snap_quote`, vi phạm đó bị loại để tránh kéo oan điểm nhân viên về 0.
2. **Bảo vệ bí mật:** API token Cloudflare chỉ dùng trực tiếp trong worker thread của `CloudflarePipeline` và không bao giờ được ghi ra file tạm hay log.
3. **Human-in-the-Loop QA Calibration:** Điểm AI (`qa_score`) và điểm chốt của con người (`final_qa_score`) được lưu tách biệt; mọi lượt đối chiếu và hiệu chỉnh điểm đều được ghi lịch sử vào `review_events`.
