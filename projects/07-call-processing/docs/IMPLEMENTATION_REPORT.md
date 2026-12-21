# Báo cáo triển khai — Mây Notes (Repo 07)

## Tóm tắt kết quả đã hoàn thành

Repo 07 (`projects/07-call-processing`) đã được nâng cấp hoàn chỉnh thành **Mây Notes — Call Center Intelligence & Grounded QA Workstation** chạy trực tiếp trên workspace local cố định (`local-workspace`) không cần đăng nhập:

1. **Workspace local mở thẳng toàn quyền & Review Audit Trail:**
   - Mở ứng dụng là vào thẳng giao diện làm việc dùng chung `local-workspace` với đầy đủ quyền thao tác (nạp audio, ghi âm micro, chép lời, phân tích, phê duyệt & hiệu chỉnh điểm QA, xuất báo cáo, xóa cuộc gọi).
   - Migration `0002_auth_qa_audit.py` bổ sung `review_events` (Audit Trail), `calls.agent_name` và các cột QA/Sentiment trên `reports`; Migration `0003_qa_rubric.py` bổ sung bảng `qa_rubrics` lưu bộ tiêu chí chấm điểm QA động, có tự động sao lưu SQLite trước khi nâng cấp.
   - Middleware giữ kiểm Origin, giới hạn dung lượng body, `X-Request-ID`, `Cache-Control: no-store` và `X-Content-Type-Options: nosniff`.
2. **Cloudflare ASR & Ghi âm trực tiếp:**
   - Tích hợp Cloudflare `@cf/openai/whisper-large-v3-turbo` chạy trong worker thread (không ghi token ra file tạm), tự động chép lời & phân tích sau khi upload và tự phân tích lại sau khi hiệu chỉnh bản chép. Whisper local và Ollama đã được gỡ khỏi repo.
   - Bổ sung ghi âm trực tiếp từ Micro trình duyệt (`MediaRecorder`) tối đa 120 giây kèm nghe thử trước khi lưu.
3. **Phân tích cuộc gọi có dẫn nguồn & Bộ tiêu chí QA động (Cloudflare Llama 3.1):**
   - Hỗ trợ **Bộ tiêu chí QA động (`GET/PUT /api/rubric`)** với 3 mẫu dựng sẵn (**CSKH tổng đài**, **Tư vấn & Bán hàng (Sales)**, **Bảo hành & Tài chính**), cho phép thêm/sửa/xóa tiêu chí (bắt buộc tổng `max_score = 100`), chỉnh **mô tả mốc chấm điểm (Scoring Anchor)** và thiết lập **Luật điểm liệt (Fatal Error)** ngay trên giao diện (`RubricModal.vue`).
   - Sinh tóm tắt tổng quan, ý chính, điểm thống nhất, việc cần làm (`assignee`, `due`), gán vai trò người nói (`agent`/`customer`), **QA Scorecard theo bộ tiêu chí đang áp dụng** (tự kéo về `0/100 · Điểm liệt (Fatal)` nếu có vi phạm điểm liệt kèm trích dẫn nguyên văn) và **Cảm xúc khách hàng 3 chặng (`opening → middle → closing`) + rủi ro leo thang**.
   - Bộ kiểm định trích dẫn (`validate_report` + `_snap_quote`) đảm bảo 100% câu dẫn (kể cả dẫn chứng điểm liệt) xuất hiện nguyên văn trong bản chép nguồn.
4. **Vận hành QA & bảo vệ dữ liệu:**
   - Công tắc **Che PII** tự động ẩn SĐT Việt Nam, Email, CCCD/Thẻ trên giao diện và trong file xuất Markdown / JSON / CSV.
   - Giao diện Vue 3 Call QA Workstation 3 cột cuộn độc lập gọn gàng, popover Trạng thái AI & Model thật trên Topbar, hàng đợi ưu tiên QA, tìm kiếm trong bản chép, hiệu chỉnh điểm QA (`final_qa_score`) kèm Audit Trail `review_events`.

## Bằng chứng kiểm thử & chạy thật

- **Backend:** `28/28 pytest passed`, `ruff check` sạch 0 lỗi.
- **Frontend:** `16/16 vitest passed`, `vue-tsc --noEmit && vite build` thành công.
- **Benchmark thực tế (`scripts/evaluate.py`):**
  - (Số đo trước khi gỡ Whisper local) `vietnamese`: Local WER `0,1316` → Cloudflare Whisper WER **`0,0000`** (2,99s).
  - `vietnamese_escalation` (80,9s): Local WER `0,2618` → Cloudflare Whisper WER **`0,1459`** (-44% lỗi, 10,36s); Cloudflare LLM chấm QA `95–98/100` và phát hiện đúng diễn biến cảm xúc hạ hỏa (`negative → neutral → positive`, `escalation_risk = high`).
  - `english`: Local WER `0,0000` → Cloudflare Whisper WER **`0,0000`**.
- **Dữ liệu local hiện tại (`backend/runtime/calls.sqlite3`):** đã gộp toàn bộ 10 cuộc gọi duy nhất về `owner_id = 'local-workspace'` và gỡ bỏ 2 bảng `users`, `auth_sessions`.
