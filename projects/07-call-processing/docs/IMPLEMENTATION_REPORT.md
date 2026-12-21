# Báo cáo triển khai — Mây Notes (Repo 07)

## Tóm tắt kết quả đã hoàn thành

Repo 07 (`projects/07-call-processing`) đã được nâng cấp hoàn chỉnh từ bản ghi chú cuộc gọi cục bộ đơn giản thành **Mây Notes — Call Center Intelligence & Grounded QA Workstation** đạt chuẩn thực tế:

1. **Bảo mật & phân quyền RBAC 3 vai trò (`admin`, `reviewer`, `agent`):**
   - Migration `0002_auth_qa_audit.py` bổ sung `users`, `auth_sessions`, `review_events` (Audit Trail), `calls.agent_name` và các cột QA/Sentiment trên `reports`, có tự động sao lưu SQLite trước khi nâng cấp.
   - Xác thực Argon2id, cookie `HttpOnly`/`SameSite=Strict`, kiểm CSRF constant-time và CLI `call-notes create-user`.
2. **Cloudflare ASR & Ghi âm trực tiếp:**
   - Tích hợp Cloudflare `@cf/openai/whisper-large-v3-turbo` chạy trong worker thread (không ghi token ra file tạm). Whisper local và Ollama đã được gỡ khỏi repo.
   - Bổ sung ghi âm trực tiếp từ Micro trình duyệt (`MediaRecorder`) tối đa 120 giây kèm nghe thử trước khi lưu.
3. **Phân tích cuộc gọi có dẫn nguồn (Cloudflare Llama 3.1):**
   - Sinh tóm tắt tổng quan, ý chính, điểm thống nhất, việc cần làm (`assignee`, `due`), gán vai trò người nói (`agent`/`customer`), **QA Scorecard 5 tiêu chí (100 điểm)** và **Cảm xúc khách hàng 3 chặng (`opening → middle → closing`) + rủi ro leo thang**.
   - Bộ kiểm định trích dẫn (`validate_report` + `_snap_quote`) đảm bảo 100% câu dẫn xuất hiện nguyên văn trong bản chép nguồn.
4. **Vận hành QA & bảo vệ dữ liệu:**
   - Công tắc **Che PII** tự động ẩn SĐT Việt Nam, Email, CCCD/Thẻ trên giao diện và trong file xuất Markdown / JSON / CSV.
   - Giao diện Vue 3 Call QA Workstation 3 cột mượt không chớp trang, hàng đợi ưu tiên QA, tìm kiếm trong bản chép, hiệu chỉnh điểm QA (`final_qa_score`) kèm Audit Trail và quản trị Đội ngũ.

## Bằng chứng kiểm thử & chạy thật

- **Backend:** `30/30 pytest passed`, `ruff check` sạch 0 lỗi.
- **Frontend:** `13/13 vitest passed`, `vue-tsc --noEmit && vite build` thành công.
- **Benchmark thực tế (`scripts/evaluate.py`):**
  - (Số đo trước khi gỡ Whisper local) `vietnamese`: Local WER `0,1316` → Cloudflare Whisper WER **`0,0000`** (2,99s).
  - `vietnamese_escalation` (80,9s): Local WER `0,2618` → Cloudflare Whisper WER **`0,1459`** (-44% lỗi, 10,36s); Cloudflare LLM chấm QA `95–98/100` và phát hiện đúng diễn biến cảm xúc hạ hỏa (`negative → neutral → positive`, `escalation_risk = high`).
  - `english`: Local WER `0,0000` → Cloudflare Whisper WER **`0,0000`**.
- **Tài khoản demo đã khởi tạo trên DB local:** `admin@may.vn`, `qa@may.vn`, `agent@may.vn` (mật khẩu `MayNotes1234!`).
