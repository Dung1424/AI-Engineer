# Đánh giá và bằng chứng chạy thật

> **Lưu ý:** Whisper local và Ollama đã được gỡ khỏi repo; ứng dụng chỉ dùng Cloudflare Workers AI. Cột/bảng so sánh với Whisper local bên dưới là số đo trước khi gỡ, giữ lại để tham khảo.

Lần kiểm mới nhất sau nâng cấp Call Center Intelligence & Grounded QA trên macOS Apple Silicon, Python 3.9.6, FFmpeg/ffprobe và Cloudflare Workers AI (`@cf/openai/whisper-large-v3-turbo` & `@cf/meta/llama-3.1-8b-instruct-fast`). Script `scripts/evaluate.py` chạy trực tiếp qua FastAPI `TestClient` trên `local-workspace`, migration `0002` và inference thật.

## So sánh Dual ASR & Phân tích QA/Cảm xúc trên 3 mẫu

| Mẫu cuộc gọi | Thời lượng | Whisper Local `base` WER | Thời gian Local ASR | Cloudflare Whisper v3 WER | Thời gian CF ASR | Điểm QA AI (CF LLM) | Cảm xúc KH (CF LLM) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `vietnamese` (gTTS ngắn) | 14,30s | `0,1316` | 6,97s | **`0,0000`** | **2,99s** | 70/100 | `positive` (80) |
| `vietnamese_escalation` (Linh, khách bức xúc + SĐT/email) | 80,86s | `0,2618` | 21,20s | **`0,1459`** | **10,36s** | 95/100 | `negative` (60) |
| `english` (gTTS ngắn) | 12,36s | `0,0000` | 5,12s | **`0,0000`** | **4,32s** | 100/100 | `positive` (80) |

### Quan sát thực tế rút ra từ phép đo

1. **Giảm mạnh lỗi nhận dạng tiếng Việt và nhanh gấp đôi:** Trên cuộc gọi tiếng Việt 14 giây, Cloudflare `whisper-large-v3-turbo` kéo WER từ `0,1316` xuống **`0,0000`** (hết hẳn lỗi "hôn qua", "mỡ vận đơn", "chiều máy" của bản `base` local). Trên cuộc gọi khiếu nại 81 giây chứa số đơn hàng, số điện thoại và email, WER giảm **44%** (từ `0,2618` xuống `0,1459`) và thời gian chạy giảm hơn một nửa (từ `21,2s` xuống `10,4s`).
2. **Phát hiện chính xác diễn biến hạ hỏa cảm xúc:** Trên mẫu `vietnamese_escalation`, Cloudflare Llama 3.1 trả ra:
   - **Điểm QA nhân viên:** `95–98/100` (ghi nhận xin lỗi kịp thời, đưa giải pháp giao hỏa tốc miễn phí + voucher, cam kết nhắn tin/email trước 17 giờ chiều nay).
   - **Diễn biến cảm xúc khách hàng 3 chặng:** `negative/frustrated` (đầu cuộc gọi, dọa hủy đơn) → `neutral` (giữa cuộc gọi) → `positive` (cuối cuộc gọi, yên tâm và cảm ơn), kèm cảnh báo `escalation_risk = high` để QA Reviewer ưu tiên nghe lại.
3. **100% đầu ra LLM đều vượt qua bộ kiểm trích dẫn (Quote Grounding):** Không có trích dẫn ảo hay tiêu chí vượt điểm tối đa nào lọt vào database.

## Kiểm thử tự động & kiểm chứng vận hành

- **Backend pytest (`26/26 passed`, `ruff check` sạch 0 lỗi):** kiểm tra truy cập trực tiếp `local-workspace`, CAS revision, idempotency `request_id`, FFmpeg chuẩn hóa thật, Cloudflare ASR/LLM qua `MockTransport`, tự chép lời/phân tích sau upload & sau khi hiệu chỉnh bản chép, suy luận vai trò người nói, validator điểm QA & cảm xúc, che PII (SĐT VN, Email, CCCD), xuất Markdown/JSON/CSV, Audit Trail `review_events` và xóa dây chuyền cascade.
- **Frontend Vitest (`15/15 passed`) & Vite production build (`vue-tsc --noEmit && vite build`):** kiểm tra reactive state `useCalls`, giữ bản nháp khi 409, polling & retry giữ `request_id`, tự động poll sau upload/hiệu chỉnh bản chép, hiển thị QA Scorecard 5 tiêu chí, cảm xúc 3 chặng, citation nhảy đoạn, chống XSS và mở form chốt điểm QA trực tiếp trên bản hiện hành.
- **Kiểm thử trực tiếp trên server thật (`127.0.0.1:5181` & `8016`):** xác nhận mở thẳng workspace `local-workspace`, nạp 3 mẫu cuộc gọi, chạy Cloudflare LLM tạo QA Scorecard + Sentiment thật, xuất Markdown đã xóa sạch `0912345678` và xuất CSV tổng hợp toàn workspace.

## Giới hạn cần lưu ý trước khi đưa vào tổng đài sản xuất

- Các mẫu kiểm thử hiện là audio tổng hợp rõ giọng; trước khi áp dụng cho tổng đài thật cần tập test cuộc gọi thực tế (có nhiễu đường dây, giọng vùng miền, nói chồng giọng/crosstalk) để đo WER và độ lệch điểm giữa AI và QA Reviewer (Inter-Rater Agreement / MAE).
- Việc phân tách người nói hiện dựa vào ngữ cảnh lời thoại + cho phép hiệu chỉnh thủ công; hệ thống tổng đài thực tế nên thu **dual-channel audio** (kênh trái = Nhân viên, kênh phải = Khách hàng) hoặc bổ sung model Speaker Diarization chuyên biệt.
