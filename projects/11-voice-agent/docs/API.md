# API, LiveKit WebRTC & WebSocket — Mây Voice (Repo 11)

REST Prefix `/api` ([Swagger](http://127.0.0.1:8020/api/docs)), phòng **LiveKit WebRTC** tại `ws://127.0.0.1:7880` và kênh dự phòng WebSocket tại `/ws/calls/{call_id}`. Mở thẳng `local-workspace` không cần đăng nhập.

## REST Endpoints

| Method | Path | Chức năng |
| --- | --- | --- |
| GET | `/api/health/ready` | Kiểm tra API và SQLite (migration `0002`) sẵn sàng |
| GET | `/api/provider` | Trạng thái LiveKit WebRTC (`livekit_available`, `vad_engine`), Cloudflare Whisper STT, Llama 3.3 70B, TTS và số công cụ (`5`) |
| GET | `/api/workspace` | Kho đơn hàng, lịch hẹn, khung giờ trống, phiếu hoàn tiền, lịch sử cuộc gọi và kịch bản mẫu |
| POST | `/api/workspace/reset` | Đặt lại sạch 4 đơn hàng mẫu, xóa lịch hẹn/phiếu hoàn tiền và lịch sử gọi thử |
| POST | `/api/calls` | Tạo cuộc gọi mới (`caller_name`, `mode`: `cloudflare \| demo`, `voice`: Nữ/Nam) |
| POST | `/api/calls/{id}/livekit-token` | Cho AI Agent tham gia phòng LiveKit `call_id` và cấp JWT cho trình duyệt kết nối WebRTC |
| GET | `/api/calls/{id}` | Chi tiết cuộc gọi, `dialog_state`, transcript từng lượt, công cụ đã gọi, độ trễ và tóm tắt |
| POST | `/api/calls/{id}/text-turn` | Gửi 1 lượt thoại dạng chữ qua REST (tiện test tự động) |
| POST | `/api/calls/{id}/end` | Đóng phòng LiveKit (nếu đang mở), kết thúc cuộc gọi và sinh bản tóm tắt hậu kiểm |
| GET | `/api/calls/{id}/export?format=markdown` | Tải biên bản cuộc gọi dạng Markdown (`.md`) hoặc JSON |
| POST | `/api/tts/preview` | Tạo thử file âm thanh từ Google Neural TTS tiếng Việt (fallback macOS `Linh`) |

## Kênh LiveKit WebRTC (Chính)

- **Audio Caller → Agent:** Trình duyệt bật micro với `echoCancellation`, `noiseSuppression`, `autoGainControl` gửi trực tiếp qua WebRTC tới `LiveKitVoiceSession` → `rtc.AudioStream` 16kHz → **Silero VAD** phát hiện `START_OF_SPEECH` (ngắt lời tức thì `audio_source.clear_queue()`) và `END_OF_SPEECH` (chuyển WAV → Cloudflare Whisper STT).
- **Audio Agent → Caller:** Từng vế câu TTS được giải mã sang PCM 24kHz qua FFmpeg và đẩy thẳng vào `rtc.AudioSource` (track `agent-voice`).
- **DataChannel JSON (2 chiều, reliable):**
  - **Client → Agent:** `text_utterance`, `barge_in`, `set_voice`, `end_call`.
  - **Agent → Client:** `session_ready`, `state`, `user_transcript`, `assistant_response`, `turn_complete`, `barge_in_ack`, `call_ended`, `notice`, `error`.

## Kênh WebSocket dự phòng (`/ws/calls/{call_id}`)

Tự động kích hoạt khi LiveKit Server chưa chạy trên cổng `7880`:
- **Client → Server:** `audio_utterance` (base64 audio từ micro), `text_utterance`, `barge_in`, `end_call`.
- **Server → Client:** `session_ready`, `state`, `user_transcript`, `assistant_response`, `audio_chunk` (từng vế câu audio base64), `turn_complete`, `barge_in_ack`, `call_ended`.
