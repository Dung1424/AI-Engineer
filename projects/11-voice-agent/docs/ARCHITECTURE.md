# Kiến trúc Repo 11 — Mây Voice (Real-time Voice Agent)

Ứng dụng vận hành trên kiến trúc chuẩn sản phẩm: **LiveKit WebRTC Server cục bộ (`ws://127.0.0.1:7880`)** kết hợp **Silero VAD phía máy chủ**, **FastAPI**, **Cloudflare Workers AI (Whisper v3 Turbo STT + Llama 3.3 70B Zero-Regex NLU)**, **Google Neural TTS Streaming** giải mã PCM 24kHz qua FFmpeg, **SQLite (`voice.sqlite3`)** và tự động dự phòng sang **WebSocket full-duplex** khi LiveKit không chạy.

## Các lớp

| Lớp | File chính | Trách nhiệm |
| --- | --- | --- |
| Vue / LiveKit Client | `frontend/src/App.vue`, `composables/useVoiceSession.ts`, `components/*` | Kết nối phòng `livekit-client` WebRTC (AEC + NS + AGC), gắn track âm thanh AI, DataChannel lệnh/sự kiện, hiển thị trạng thái LiveKit/Silero VAD và tự fallback WebSocket |
| LiveKit Agent Worker | `services/livekit_worker.py` | Quản lý phiên `LiveKitVoiceSession` trong từng phòng gọi, chạy **Silero VAD** trên `rtc.AudioStream` 16kHz, ngắt lời tức thì (`audio_source.clear_queue()`), phát TTS PCM 24kHz lên `rtc.AudioSource` |
| API & WebSocket Fallback | `api/routes.py`, `api/ws.py`, `main.py` | Cấp LiveKit JWT (`POST /api/calls/{id}/livekit-token`), REST API, xuất biên bản Markdown và kênh WebSocket dự phòng `/ws/calls/{id}` |
| Voice Service | `services/voice_service.py` | Điều phối vòng đời cuộc gọi, lượt thoại, trạng thái hội thoại đa lượt (`DialogState`), lưu độ trễ từng chặng (`STT / LLM / TTFA / Total`) |
| Speech Provider | `providers/speech.py`, `domain/speech.py` | Gọi Cloudflare Whisper v3 Turbo (STT), Post-STT spoken-digit normalizer, Google Neural TTS tiếng Việt từng vế câu (fallback macOS `Linh`), lọc Markdown và chuẩn hóa văn nói |
| Voice Agent Brain | `providers/agent.py` | Zero-Regex Structured NLU bằng Cloudflare **Llama 3.3 70B**, Deterministic Safety Engine, **Verbal Confirmation Gate** và **Anti-Hallucination Grounding Guardrail** |
| Domain & Guardrail | `domain/schemas.py`, `domain/policy.py`, `domain/fixtures.py` | 5 schema công cụ Pydantic strict, quét Prompt Injection, nhận diện yêu cầu chuyển máy và luật hoàn tiền 7 ngày |
| SQLite Store | `repositories/store.py`, `repositories/models.py` | Transaction `BEGIN IMMEDIATE` cho 5 bảng (`orders`, `calls` kèm `dialog_state_json`, `turns`, `appointments`, `refund_requests`), chống đặt trùng lịch và khóa trần hoàn tiền |

```mermaid
flowchart TD
  UI["Vue 3 + livekit-client (WebRTC Mic AEC/NS + Speaker Track + DataChannel)"] <--> LK["LiveKit WebRTC Server (ws://127.0.0.1:7880)"]
  LK <--> Worker["LiveKitVoiceSession (Silero VAD 16kHz + Barge-in clear_queue + PCM 24kHz AudioSource)"]
  UI -.->|Fallback| WS["FastAPI WebSocket /ws/calls/{id}"]
  UI --> API["FastAPI REST API + /livekit-token"]
  Worker --> SVC["VoiceService"]
  WS --> SVC
  API --> SVC
  SVC --> STT["SpeechProvider: Cloudflare Whisper STT + Google Neural TTS + FFmpeg PCM"]
  SVC --> Brain["VoiceAgentBrain: Llama 3.3 70B Zero-Regex NLU + Confirmation Gate + Grounding"]
  Brain --> Guard["5 Tools Allowlist + Refund Cap + Injection Guard + Warm Transfer"]
  Brain --> Store["SQLite Store (orders / calls + dialog_state / turns / appointments / refund_requests)"]
  SVC --> Store
```
