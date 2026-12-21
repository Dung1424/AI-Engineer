# Repo 07 — Mây Notes (Call Center Intelligence & Grounded QA Workstation)

Ứng dụng xử lý cuộc gọi chăm sóc khách hàng chuẩn thực tế: đi từ **ghi âm / tải file audio → tự động chép lời bằng Cloudflare Whisper Large v3 Turbo → phân tích LLM có dẫn nguồn trích dẫn (Tóm tắt, Việc cần làm, Điểm thống nhất, Chấm điểm nhân viên QA Scorecard 5 tiêu chí 100 điểm, Cảm xúc khách hàng 3 chặng) → QA Reviewer đối chiếu & hiệu chỉnh điểm (Audit Trail) → Che PII & Xuất báo cáo Markdown/JSON/CSV**.

**Bắt đầu học:** [Bản chất và bài thực hành](docs/LEARNING_GUIDE.md) → [Kiến trúc](docs/ARCHITECTURE.md) → [Kế hoạch triển khai](docs/IMPLEMENTATION_PLAN.md) → [Kết quả đánh giá](docs/EVALUATION.md).

## Repo này giải quyết việc gì?

Trong tổng đài CSKH thực tế, quản lý và đội QA không thể nghe thủ công 100% cuộc gọi để tìm các ca khách bức xúc hay đánh giá thái độ nhân viên. Mây Notes xây dựng đầy đủ vòng đời xử lý cuộc gọi có kiểm chứng (Grounded Call QA):

| Bạn làm trên giao diện | Kết quả được lưu |
| --- | --- |
| Tải file audio / Ghi âm trực tiếp Micro / Chọn 3 cuộc gọi mẫu | WAV mono 16 kHz chuẩn hóa bởi FFmpeg + gắn tên nhân viên; **hệ thống tự chép lời và phân tích ngay**, không cần chọn engine |
| (Tự động) Chép lời bằng **Cloudflare Whisper v3 Turbo** | Phiên bản bản chép vN kèm mốc thời gian & model fingerprint; tự loại câu "subscribe kênh…" do Whisper bịa |
| Nghe lại, tìm từ khóa, sửa chữ hoặc gán vai trò NV / KH | Phiên bản hiệu chỉnh mới & tự động phân tích lại QA/cảm xúc; giữ nguyên bản nguồn v cũ |
| (Tự động) Phân tích bằng **Cloudflare Llama 3.1** (thử lại 1 lần nếu JSON dở; nút *Phân tích lại* khi cần) | Tóm tắt, Action Items (`assignee`, `due`), **QA Scorecard 5 tiêu chí (0–100)** & **Cảm xúc khách hàng 3 chặng** (đều buộc trích dẫn đúng câu gốc) |
| Bấm vào bất kỳ câu trích dẫn hoặc tín hiệu cảm xúc nào | Định vị đoạn thoại và tua trình phát audio đến đúng giây phát biểu |
| QA Reviewer đối chiếu & chốt điểm QA (`admin` / `reviewer`) | Lưu trạng thái duyệt, `final_qa_score` và ghi nhận vào bảng **Audit Trail (`review_events`)** |
| Bật công tắc **Che PII** & Xuất Markdown / JSON / CSV | Che tự động SĐT Việt Nam, Email, CCCD/Thẻ trên màn hình và trong file xuất |

## Tài khoản phân quyền RBAC có sẵn (Local Demo)

Ứng dụng bảo vệ bởi xác thực **Argon2id**, cookie `HttpOnly`/`SameSite=Strict`, **CSRF constant-time** và 3 vai trò RBAC dùng chung kho cuộc gọi:

| Vai trò | Email | Mật khẩu | Quyền thao tác |
| --- | --- | --- | --- |
| **Quản trị (`admin`)** | `admin@may.vn` | `MayNotes1234!` | Toàn quyền + quản trị thành viên Đội ngũ (`/api/admin/users`) |
| **QA Reviewer (`reviewer`)** | `qa@may.vn` | `MayNotes1234!` | Nạp audio, chép lời, phân tích, phê duyệt & chốt điểm QA, xóa bản ghi |
| **Nhân viên (`agent`)** | `agent@may.vn` | `MayNotes1234!` | Nạp audio, chép lời, xem điểm QA & góp ý coaching (không tự chốt điểm hay xóa) |

## Chạy trên máy

Cần Python 3.9–3.12, Node >=22.12, npm, FFmpeg và ffprobe.

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/07-call-processing
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip
backend/.venv/bin/python -m pip install -r backend/requirements-lock.txt
backend/.venv/bin/python -m pip install --no-deps -e backend
npm --prefix frontend ci
cp backend/.env.example backend/.env   # điền CALL_CLOUDFLARE_ACCOUNT_ID và CALL_CLOUDFLARE_API_TOKEN
backend/.venv/bin/call-notes init-db
python3 scripts/dev.py
```

Tạo tài khoản mới qua CLI nếu cần:

```bash
backend/.venv/bin/call-notes create-user --email qa2@may.vn --name "QA Mới" --role reviewer
```

Mở **http://127.0.0.1:5181/**. API/Swagger: **http://127.0.0.1:8016/api/docs**.

## Kết quả chạy thật (Cloudflare Whisper + Cloudflare LLM)

> **Lưu ý:** Whisper local và Ollama đã được gỡ khỏi repo; ứng dụng chỉ dùng Cloudflare Workers AI. Cột/bảng so sánh với Whisper local bên dưới là số đo trước khi gỡ, giữ lại để tham khảo.

Chạy bằng `backend/.venv/bin/python scripts/evaluate.py` (không dùng giả lập):

| Mẫu cuộc gọi | Thời lượng | Whisper Local `base` WER | Cloudflare Whisper v3 WER | Thời gian CF ASR | Điểm QA AI | Cảm xúc KH |
| --- | --- | --- | --- | --- | --- | --- |
| Tiếng Việt ngắn (gTTS) | 14.3s | `0.1316` (6.97s) | **`0.0000`** | **2.99s** | 70/100 | Tích cực (80) |
| Tiếng Việt leo thang bức xúc (Linh) | 80.9s | `0.2618` (21.20s) | **`0.1459`** (-44% lỗi) | **10.36s** | 95/100 | Tiêu cực → Hạ hỏa |
| Tiếng Anh (gTTS) | 12.4s | `0.0000` (5.12s) | **`0.0000`** | **4.32s** | 100/100 | Tích cực (80) |

## Kiểm tra lại

```bash
backend/.venv/bin/python -m pytest backend/tests -q
backend/.venv/bin/ruff check backend/src backend/tests backend/migrations scripts
npm --prefix frontend test -- --run
npm --prefix frontend run build
backend/.venv/bin/python scripts/evaluate.py
```

## Tài liệu trong repo

| Tài liệu | Bạn sẽ hiểu |
| --- | --- |
| [LEARNING_GUIDE](docs/LEARNING_GUIDE.md) | Âm thanh, ASR, Grounded QA & bài tập tự kiểm |
| [ARCHITECTURE](docs/ARCHITECTURE.md) | Kiến trúc phân lớp, 7 bảng SQLite, Cloudflare ASR/LLM, PII & Audit Trail |
| [IMPLEMENTATION_PLAN](docs/IMPLEMENTATION_PLAN.md) | Kế hoạch nâng cấp M0–M7 và ranh giới phụ thuộc |
| [IMPLEMENTATION_REPORT](docs/IMPLEMENTATION_REPORT.md) | Báo cáo kết quả kiểm chứng và bằng chứng chạy thật |
| [EVALUATION](docs/EVALUATION.md) | WER Cloudflare Whisper (có đối chiếu số đo Whisper local cũ) & đánh giá QA/Sentiment |
| [CODE_WALKTHROUGH](docs/CODE_WALKTHROUGH.md) | Lộ trình đọc mã nguồn theo một yêu cầu thực tế |
