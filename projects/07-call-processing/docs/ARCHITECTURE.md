# Kiến trúc Repo 07 — Mây Notes (Call Center Intelligence & Grounded QA)

Đây là modular monolith chuẩn thực tế cho hệ thống kiểm soát chất lượng cuộc gọi tổng đài: giao diện Vue 3 (3 cột mượt không chớp trang) gọi FastAPI qua Vite proxy `/api`; lớp API thực thi xác thực Argon2id, CSRF và phân quyền RBAC 3 vai trò; `JobManager` điều phối bất đồng bộ chuỗi tự động: upload → chép lời (`cloudflare_whisper`) → phân tích (`cloudflare_llm`); kết quả bắt buộc qua bộ kiểm chứng trích dẫn (`validate_report`) trước khi lưu vào SQLite WAL.

## Các lớp

| Lớp | File/thư mục | Trách nhiệm |
| --- | --- | --- |
| Giao diện | `frontend/src/App.vue`, `composables/useCalls.ts`, `components/{AuthPanel,TranscriptPanel,NotesPanel,UploadDialog}.vue` | Đăng nhập, ghi âm Micro (`MediaRecorder`), hàng đợi ưu tiên QA, đồng bộ audio ↔ bản chép, thẻ điểm QA 5 tiêu chí, cảm xúc 3 chặng, che PII và xuất báo cáo |
| HTTP & Bảo mật | `api/routes.py`, `api/auth_routes.py`, `api/dependencies.py`, `api/middleware.py` | Hợp đồng REST, cookie `HttpOnly`/`SameSite=Strict`, CSRF constant-time, kiểm Origin, giới hạn dung lượng body và kiểm vai trò `admin`/`reviewer`/`agent` |
| Xác thực | `services/auth.py`, `services/passwords.py`, `repositories/auth.py` | Hash mật khẩu Argon2id, tạo/thu hồi phiên đăng nhập và quản trị thành viên trong cùng workspace |
| Điều phối nghiệp vụ | `services/calls.py`, `services/jobs.py` | Chuẩn hóa audio, kiểm khả năng provider, đặt job có idempotency (`request_id`) + CAS (`revision`), chạy nền tuần tự và kiểm định đầu ra |
| Quy tắc miền | `domain/schemas.py`, `domain/validation.py`, `domain/call_rules.py`, `domain/pii.py` | Schema QA Scorecard 5 tiêu chí & Customer Sentiment 3 chặng, kiểm trích dẫn nguyên văn chống bịa, chấm điểm offline deterministic, che PII (SĐT/Email/CCCD) và render Markdown/CSV |
| Tích hợp AI & Audio | `providers/audio.py`, `providers/cloudflare.py`, `providers/pipeline.py` | FFmpeg mono 16 kHz, Cloudflare Workers AI (`whisper-large-v3-turbo` & `llama-3.1-8b-instruct-fast`, có bộ khớp quote an toàn và lọc câu Whisper tự bịa) |
| Lưu trữ | `repositories/models.py`, `repositories/calls.py`, `database.py`, `migrations/` | 7 bảng SQLite WAL với Alembic `0002_auth_qa_audit`, transaction ngắn `BEGIN IMMEDIATE`, snapshot bất biến và Audit Trail |

## Luồng xử lý chính

```mermaid
flowchart TD
    UI["Vue 3 Call QA Workstation"] --> MW["FastAPI Middleware (Auth Cookie + CSRF)"]
    MW --> Auth["AuthService (Argon2id + RBAC)"]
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

## Database: 7 bảng SQLite WAL (Migration `0002`)

```mermaid
erDiagram
    users ||--o{ auth_sessions : opens
    calls ||--o{ transcripts : versions
    calls ||--o{ reports : owns
    transcripts ||--o{ reports : source
    calls ||--o{ jobs : processes
    calls ||--o{ review_events : audits
    reports ||--o{ review_events : logs
```

| Bảng | Vai trò và ràng buộc chính |
| --- | --- |
| `users` | Tài khoản `admin`/`reviewer`/`agent`, hash mật khẩu Argon2id, liên kết `workspace_id` dùng chung |
| `auth_sessions` | Phiên cookie đăng nhập lưu hash token, `csrf_token` và thời hạn hết phiên |
| `calls` | Kho cuộc gọi theo `workspace_id`, `agent_name`, audio WAV chuẩn hóa, `audio_hash` chống trùng, `revision`, `current_version` |
| `transcripts` | Snapshot bản chép bất biến (`reference`, `whisper`, `cloudflare_whisper`, `manual`) kèm nhãn vai trò người nói `speaker` |
| `reports` | Kết quả phân tích có dẫn nguồn gắn chặt `(call_id, transcript_version)` kèm cột chỉ mục `qa_score`, `final_qa_score`, `sentiment_label`, `sentiment_score`, `escalation_risk` |
| `review_events` | Nhật ký đối chiếu QA (Audit Trail): ai chốt điểm, vai trò gì, điểm chốt `final_qa_score`, nhận xét và mốc thời gian |
| `jobs` | Trạng thái tác vụ nền, chống chạy trùng bằng `request_id` + `payload_hash` và partial unique index chỉ cho 1 job active/cuộc gọi |

## Cơ chế chống bịa (Grounding Validator) & bảo mật bí mật

1. **Chống bịa trích dẫn (Quote Grounding):** Mọi nhận định trong `key_points`, `decisions`, `actions`, từng tiêu chí của `agent_scorecard` và từng tín hiệu của `customer_sentiment` đều phải kèm `segment_id` hợp lệ và câu `quote` nằm nguyên văn trong bản chép nguồn. Với Cloudflare LLM, bộ chuẩn hóa `_snap_quote` đối chiếu chính xác câu nguồn trước khi đưa vào `validate_report`.
2. **Bảo vệ bí mật:** API token Cloudflare chỉ dùng trực tiếp trong worker thread của `CloudflarePipeline` và không bao giờ được ghi ra file tạm hay log.
3. **Human-in-the-Loop QA Calibration:** Điểm AI (`qa_score`) và điểm chốt của con người (`final_qa_score`) được lưu tách biệt; chỉ `admin` và `reviewer` mới có quyền phê duyệt hoặc hiệu chỉnh điểm, mọi thay đổi đều ghi vào `review_events`.
