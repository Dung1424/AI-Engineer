# Báo cáo triển khai — Mây Voice (Repo 11)

Tài liệu ghi nhận kết quả xây dựng và nâng cấp hoàn chỉnh **Repo 11 (`11-voice-agent` — Mây Voice)**: Tổng đài AI đàm thoại 2 chiều thời gian thực chạy trên **LiveKit WebRTC Server cục bộ + Silero VAD phía máy chủ + Zero-Regex Llama 3.3 70B + Google Neural TTS Streaming**.

## 1. Các hạng mục đã hoàn thiện (M0–M5, M7 + Nâng cấp LiveKit WebRTC)

- **LiveKit WebRTC cục bộ (`livekit-server --dev`, cổng `7880`) & Silero VAD ONNX phía máy chủ:**
  - `scripts/dev.py` khởi chạy trọn bộ 3 dịch vụ cục bộ (`LiveKit 7880` + `FastAPI 8020` + `Vue 3 5185`) bằng 1 lệnh duy nhất.
  - Trình duyệt kết nối qua `livekit-client` với khử vọng âm (`echoCancellation`), lọc ồn (`noiseSuppression`) và tự cân bằng âm lượng (`autoGainControl`), đồng thời tự dự phòng sang WebSocket nếu LiveKit chưa chạy.
  - `LiveKitVoiceSession` đọc track micro 16kHz qua **Silero VAD** (`livekit-plugins-silero`): ngay khi phát hiện `START_OF_SPEECH`, server lập tức gọi `audio_source.clear_queue()` và hủy lượt đang nói (*server-side barge-in*), ghi nhận `barge_in_count` và ngữ cảnh câu bị ngắt.
  - Từng vế câu TTS được giải mã sang PCM 24kHz qua FFmpeg (kèm *prefetch* song song vế kế tiếp để không khựng giữa câu) và đẩy thẳng vào `rtc.AudioSource` (track `agent-voice`).
  - Tiêu thụ tài nguyên đo thực tế trên Apple M1 8GB RAM: `livekit-server` **~46 MB RAM**, backend FastAPI + LiveKit Agent + Silero VAD **~105 MB RAM**.
- **Speech Pipeline (Cloudflare Whisper STT + Google Neural TTS + Speech Normalizer):**
  - Nhận diện giọng nói tiếng Việt qua `@cf/openai/whisper-large-v3-turbo`, tự chuẩn hóa biến thể đọc số/mã đơn tiếng Việt (*Post-STT spoken-digit normalizer*).
  - Lọc sạch Markdown, đổi dấu `/` (`anh/chị` → *anh chị*), giờ (`14:00` → *14 giờ*), tiền tệ (`1.200.000đ` → *1 triệu 200 nghìn đồng*) sang văn nói tự nhiên; dùng Google Vietnamese Neural TTS (~500–750ms vế đầu) với fallback macOS `Linh`.
- **Voice Agent Brain (Zero-Regex Llama 3.3 70B + Safety Engine):**
  - Lưu `DialogState` đa lượt trong SQLite (migration `0002`), bật **Xác nhận bằng lời (*Verbal Confirmation Gate*)** trước mọi lệnh ghi DB (`book_appointment`, `create_refund_request`) và kiểm tra **Chống bịa đặt (*Anti-Hallucination Grounding*)**.
  - 5 công cụ tổng đài an toàn: `lookup_order`, `check_policy`, `book_appointment` (chống trùng lịch), `create_refund_request` (khóa trần theo DB, chờ quản lý duyệt), `transfer_to_human` (*Warm Transfer* khi gặp bức xúc hoặc Prompt Injection).

## 2. Kết quả kiểm thử & xác minh live

| Bộ kiểm thử | Lệnh / Kịch bản | Kết quả |
| --- | --- | --- |
| Lint & Format Python | `ruff check backend scripts` & `ruff format --check` | Xanh 100% (29 file sạch) |
| Backend Unit, REST, WS & LiveKit JWT | `pytest backend/tests -q` (Python 3.12) | **8 / 8 passed** |
| End-to-End Evaluation | `python scripts/evaluate.py` | **5 / 5 cases passed** |
| Frontend Unit & Production Build | `npm --prefix frontend test && npm --prefix frontend run build` | **3 / 3 Vitest passed**, `vue-tsc` + `vite build` xanh |
| **Live LiveKit WebRTC E2E (Âm thanh thật → Silero VAD → Whisper → Llama 3.3 70B → WebRTC PCM)** | Client `livekit.rtc.Room` thật kết nối `ws://127.0.0.1:7880`, nhận lời chào WebRTC (39 voiced frames), nói chen tiếng Việt *"Kiểm tra giúp anh đơn hàng 9 0 1"* | **Silero VAD** kích hoạt ngắt lời tức thì (`barge_in_ack count=1`) → Whisper STT (`2701ms`) → Llama 3.3 70B gọi `lookup_order` (`3924ms`) → TTS câu đầu `748ms` phát `+1,809` voiced frames qua WebRTC |
| **Live LiveKit DataChannel + Confirmation Gate** | Gửi `"tạo yêu cầu hoàn tiền giúp anh"` qua DataChannel trên cùng cuộc gọi | Nhớ ngữ cảnh `ORD-901`, gọi `lookup_order` + `check_policy` (`3213ms`), TTS câu đầu `502ms`, bật `pending_confirmation = "refund"` (chưa ghi DB trước khi khách xác nhận), đóng cuộc gọi sạch qua `end_call` |

## 3. Hạng mục mở (M6)

- **M6 (Streaming STT/LLM/TTS <800ms & SIP Trunk 1900):** Nối thêm Streaming STT (Deepgram), Streaming LLM theo token và SIP Trunk (LiveKit SIP / Stringee / Twilio) để nhận cuộc gọi từ số điện thoại di động thực tế.
