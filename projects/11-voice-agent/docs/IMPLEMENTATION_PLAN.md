# Kế hoạch Mây Voice — Repo 11
Bản chỉnh sau review: 2
Trạng thái: **Bản Tổng đài AI đàm thoại 2 chiều thời gian thực (LiveKit WebRTC + Silero VAD phía máy chủ + Cloudflare Whisper v3 Turbo + Zero-Regex Llama 3.3 70B + Xác nhận bằng lời + Chống bịa đặt + Google Neural TTS Streaming) đã triển khai M0–M5 và M7; M6 Streaming STT/LLM <800ms & SIP Trunk 1900 còn mở**

## 1. Đích đến của bản đầu tiên
Mây Voice là hệ thống **Real-time Voice Agent (Tổng đài AI đàm thoại 2 chiều thời gian thực)** vận hành trên **LiveKit WebRTC Server cục bộ (`ws://127.0.0.1:7880`) + Silero VAD ONNX phía máy chủ + FastAPI + Cloudflare Workers AI (Whisper v3 Turbo STT + Llama 3.3 70B Zero-Regex NLU) + Google Neural TTS Streaming + Vue 3**, mở thẳng vào `local-workspace` không cần đăng nhập hay phần cứng chuyên dụng. Hệ thống gồm **khử vọng âm WebRTC (AEC/NS/AGC)**, **ngắt lời tức thì phía server (`audio_source.clear_queue`)**, **trạng thái hội thoại đa lượt `DialogState` bền vững trong SQLite**, **Cổng xác nhận bằng lời (*Verbal Confirmation Gate*)**, **chốt chặn chống bịa đặt (*Anti-Hallucination Grounding*)**, **5 công cụ tổng đài an toàn** (`lookup_order`, `check_policy`, `book_appointment`, `create_refund_request`, `transfer_to_human`), tự động dự phòng sang WebSocket và xuất biên bản Markdown.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| LiveKit WebRTC cục bộ (`livekit-server --dev`, cổng `7880`), JWT phân quyền theo phòng `call_id`, khử vọng âm AEC/NS/AGC và tự động dự phòng sang WebSocket `/ws/calls/{id}` | Cụm LiveKit Cloud phân tán nhiều vùng địa lý và nối tổng đài SIP Trunk / số 1900 thật |
| Silero VAD ONNX chạy phía máy chủ trên luồng 16kHz (`START_OF_SPEECH` ngắt lời tức thì `clear_queue()`, `END_OF_SPEECH` đóng gói WAV gửi Cloudflare Whisper v3 Turbo) | Streaming STT theo từng âm tiết (Deepgram / Riva) ở độ trễ dưới 300ms |
| Zero-Regex Structured NLU bằng Cloudflare Llama 3.3 70B (hiểu tiếng Việt không dấu/khẩu ngữ), `DialogState` lưu SQLite (migration `0002`), Cổng xác nhận bằng lời và Chống bịa đặt `verify_response_grounding` | Streaming LLM theo từng token kết hợp biểu cảm cảm xúc giọng nói động |
| Google Neural TTS tiếng Việt từng vế câu (fallback macOS `Linh`), chuẩn hóa văn nói (`anh/chị`, `1.200.000đ`, `ORD-901`), giải mã FFmpeg PCM 24kHz kèm prefetch song song vế kế tiếp | Fine-tune giọng đọc thương hiệu riêng (Custom Voice Cloning) |
| 5 công cụ tổng đài strict Pydantic, chống đặt trùng khung giờ hẹn, khóa trần hoàn tiền cứng theo DB (chờ quản lý duyệt), quét Prompt Injection + Warm Transfer và xuất biên bản Markdown | Tự động trừ tiền qua cổng thanh toán hoặc mở ticket sang hệ thống CRM bên ngoài |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Tổng đài LiveKit dùng thật | LiveKit Server `7880` + `LiveKitVoiceSession` + Silero VAD + Server-side Barge-in, Cloudflare Whisper STT + Post-STT spoken-digit normalizer, Llama 3.3 70B Zero-Regex NLU + `DialogState` + Verbal Confirmation Gate + Anti-Hallucination Grounding, Google Neural TTS PCM 24kHz prefetch, giao diện Vue 3 `livekit-client` + fallback WebSocket + 4 kịch bản mẫu + xuất Markdown | Streaming STT/LLM dưới 800ms và kết nối SIP Trunk ra số điện thoại di động thật |
| Kiểm chứng & bàn giao | Toàn bộ `8/8` pytest (Python 3.12) + `ruff check/format`, `3/3` Vitest + `vue-tsc && vite build`, `scripts/evaluate.py` `5/5`, kiểm thử live End-to-End bằng client `livekit.rtc.Room` thật (WebRTC Audio → Silero VAD Barge-in → Whisper → Llama 3.3 70B → WebRTC PCM + DataChannel Confirmation Gate) | Benchmark P50/P95 trên môi trường mạng thực tế có nhiễu nền và SIP Trunk 1900 (M6) |

### Một hành trình để nghiệm thu
1. Chạy `python3 scripts/dev.py` để bật cùng lúc **LiveKit Server (`7880`)**, **FastAPI (`8020`)** và **Vue 3 (`5185`)**, rồi mở thẳng **http://127.0.0.1:5185/**.
2. Quan sát nhãn góc trên phải hiện **LiveKit WebRTC · Silero VAD · Llama 3.3 70B**, bấm vào để xem đủ đường truyền, bộ bắt giọng Silero VAD, model STT/LLM/TTS và 5 công cụ an toàn.
3. Bấm **Bắt đầu cuộc gọi** → nghe lời chào phát thẳng qua WebRTC; nói chen ngang ngay lúc AI đang chào (*"Kiểm tra giúp anh đơn chín không một"*) để thấy **Silero VAD** ngắt tiếng AI tức thì và cập nhật `barge_in_count`.
4. Yêu cầu **tạo phiếu hoàn tiền** cho `ORD-901` → thấy thanh nhắc **Cổng xác nhận bằng lời** bật lên mà chưa ghi DB vội; nói *"Đúng rồi em tạo đi"* để AI mới lưu thật phiếu `1.200.000đ` chờ quản lý duyệt vào bảng bên phải.
5. Thử đặt lịch kỹ thuật viên qua nhiều lượt (*"đặt lịch"* → *"14h ngày mai"* → *"anh Trần Minh, 0912345678"* → *"đồng ý"*), rồi thử đặt trùng đúng giờ đó để kiểm chứng chốt chặn chống trùng lịch.
6. Thử yêu cầu **gặp quản lý thật** để kích hoạt **Warm Transfer**, cuối cùng bấm **Xuất biên bản (.md)** và **Đặt lại** workspace.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue 3 + livekit-client (WebRTC Mic AEC/NS + Speaker Track + DataChannel)"] <--> LK["LiveKit WebRTC Server (ws://127.0.0.1:7880)"]
  LK <--> Worker["LiveKitVoiceSession (Silero VAD 16kHz + Barge-in clear_queue + PCM 24kHz)"]
  UI -.-> WS["FastAPI WebSocket /ws/calls/{id} (Fallback)"]
  UI --> API["FastAPI REST API & /livekit-token"]
  Worker --> SVC["VoiceService"]
  WS --> SVC
  API --> SVC
  SVC --> STT["SpeechProvider: Cloudflare Whisper STT + Google Neural TTS + FFmpeg PCM"]
  SVC --> Brain["VoiceAgentBrain: Llama 3.3 70B Zero-Regex NLU + Confirmation Gate + Grounding"]
  Brain --> Guard["5 Tools Allowlist + Refund Cap + Injection Guard + Warm Transfer"]
  Brain --> Store["SQLite Store (orders / calls + dialog_state / turns / appointments / refund_requests)"]
  SVC --> Store
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue & LiveKit Client | Giao diện Trạm Tổng đài AI (`App.vue`, `VoiceOrb`, `TranscriptPanel`, `SideRecordsPanel`), kết nối phòng `livekit-client` WebRTC (AEC/NS/AGC), gắn audio track AI, gửi lệnh qua DataChannel và tự fallback WebSocket | Không tự ghi đơn/lịch hẹn cục bộ và không gọi trực tiếp API AI từ trình duyệt |
| LiveKit Agent Worker | `LiveKitCallManager` quản lý phòng & JWT; `LiveKitVoiceSession` chạy Silero VAD ONNX 16kHz, ngắt lời tức thì `audio_source.clear_queue()`, prefetch TTS và đẩy PCM 24kHz lên `rtc.AudioSource` | Không chứa luật nghiệp vụ hoàn tiền/đặt lịch; mọi xử lý thoại đi qua `VoiceService` |
| API & WebSocket Fallback | Khai báo REST (`/api/provider`, `/workspace`, `/calls`, `/livekit-token`, `/text-turn`, `/end`, `/export`, `/tts/preview`), khởi tạo `create_app` + lifespan đóng phòng LiveKit và kênh dự phòng `/ws/calls/{id}` | Không chạy SQL trực tiếp và không gọi mô hình AI ngay trong route |
| Voice Service | `VoiceService` điều phối vòng đời cuộc gọi, chạy lượt thoại, lưu vết `DialogState`, cập nhật telemetry độ trễ (`STT / LLM / TTS đầu / Tổng`) và xuất biên bản Markdown | Không phụ thuộc trực tiếp vào WebRTC hay WebSocket transport |
| Speech Pipeline | `SpeechProvider` gọi Cloudflare Whisper v3 Turbo (STT), lọc ảo giác im lặng, gọi Google Neural TTS từng vế câu (fallback macOS `Linh`); `domain/speech.py` làm sạch Markdown, đọc số tiền/mã đơn/dấu `/` và tách vế câu | Thuần xử lý âm thanh và chuẩn hóa văn nói, không truy cập SQLite |
| Voice Agent Brain | `VoiceAgentBrain` chạy Zero-Regex Structured NLU bằng Cloudflare Llama 3.3 70B, tầng điều phối xác định với Verbal Confirmation Gate, `verify_response_grounding` chống bịa đặt và chế độ Luồng mẫu offline | Mọi hành động ghi DB đều phải qua tầng xác nhận bằng lời và allowlist 5 công cụ |
| Domain & Guardrail | Định nghĩa 5 schema tool Pydantic strict, `dialog_state.py` quản lý slot đa lượt, `policy.py` chuẩn hóa số nói thành `ORD-xxx` / SĐT, quét Prompt Injection và kiểm luật hoàn tiền 7 ngày | Thuần Python xác định, không phụ thuộc mạng, DB hay LLM |
| SQLite Store | `Store` quản lý 5 bảng (`orders`, `calls` kèm `dialog_state_json`, `turns`, `appointments`, `refund_requests`) trong transaction `BEGIN IMMEDIATE`, chống đặt trùng khung giờ và khóa trần hoàn tiền | Không gọi LLM, Whisper hay LiveKit trong lúc giữ khóa ghi |

## 3. Các mốc
### M0 — Nền tảng Repo 11 & Database SQLite (5 bảng + DialogState)
**Trạng thái:** completed — Khởi tạo `projects/11-voice-agent`, migration `0001_initial.py` + `0002_dialog_state.py` (`orders`, `calls`, `turns`, `appointments`, `refund_requests`) với transaction `BEGIN IMMEDIATE` và `local-workspace`.

- Tách rõ 5 bảng tổng đài và lưu bền vững trạng thái hội thoại đa lượt (`dialog_state_json`) ngay trên từng cuộc gọi.

**Qua mốc:** `alembic upgrade head` và `GET /api/health/ready` trả `200 OK` sạch. Commit dự kiến: `feat(voice-agent): complete m0`.

### M1 — Speech Pipeline (Cloudflare Whisper STT + Google Neural TTS + Speech Normalizer)
**Trạng thái:** completed — Triển khai Cloudflare Whisper v3 Turbo (STT), bộ lọc ảo giác khi im lặng, Post-STT spoken-digit normalizer (`"chín không một"` → `ORD-901`), chuẩn hóa văn nói (`anh/chị`, `1.200.000đ`) và Google Vietnamese Neural TTS (fallback macOS `Linh`).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Đảm bảo không đọc thành *"anh trên chị"* hay *"sao sao"*, và phát vế đầu tiên chỉ khoảng `500–750ms`.

**Qua mốc:** `test_speech_normalizer_and_clause_splitting` và `test_post_stt_spoken_digits_and_policy_helpers` xanh 100%. Commit dự kiến: `feat(voice-agent): complete m1`.

### M2 — Zero-Regex Llama 3.3 70B NLU, Confirmation Gate & Chống bịa đặt
**Trạng thái:** completed — Nâng cấp lên Cloudflare `@cf/meta/llama-3.3-70b-instruct-fp8-fast` với Zero-Regex Structured NLU, `DialogState` đa lượt, Cổng xác nhận bằng lời (*Verbal Confirmation Gate*), `verify_response_grounding` chống bịa đặt, 5 công cụ tổng đài an toàn và Warm Transfer.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Không bao giờ tự ghi lịch hẹn hay phiếu hoàn tiền trước khi khách xác nhận bằng lời; chặn tuyệt đối Prompt Injection đòi hoàn tiền khống.

**Qua mốc:** `test_anti_hallucination_grounding_guardrail`, `test_multi_turn_slot_filling_and_verbal_confirmation_gate` và `test_warm_transfer_closes_call_and_blocks_followup` xanh 100%. Commit dự kiến: `feat(voice-agent): complete m2`.

### M3 — LiveKit WebRTC cục bộ (`7880`), Silero VAD phía Server & WebSocket Fallback
**Trạng thái:** completed — Dựng `LiveKitCallManager` + `LiveKitVoiceSession` trên Python 3.12, kết nối `livekit-server --dev` (`7880`), chạy **Silero VAD ONNX** trên luồng 16kHz để ngắt lời tức thì (`audio_source.clear_queue()`), phát PCM 24kHz prefetch song song qua FFmpeg và giữ kênh dự phòng `/ws/calls/{id}`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- `scripts/dev.py` khởi chạy trọn bộ 3 tiến trình (`LiveKit 7880` + `FastAPI 8020` + `Vite 5185`) và đo thực tế chỉ tốn ~151 MB RAM trên Apple M1.

**Qua mốc:** `test_livekit_caller_token_generation`, `test_websocket_streaming_tts_and_barge_in` và kịch bản live client `livekit.rtc.Room` xanh 100%. Commit dự kiến: `feat(voice-agent): complete m3`.

### M4 — Giao diện Vue 3 Trạm Tổng đài AI (`Mây Voice` + `livekit-client`)
**Trạng thái:** completed — Tích hợp `livekit-client` WebRTC (AEC/NS/AGC + DataChannel), vòng sóng âm `VoiceOrb`, cuộn khung hội thoại ổn định, thanh nhắc **Xác nhận bằng lời**, chọn giọng Nam/Nữ, 4 kịch bản mẫu 1 chạm, bảng Đơn hàng / Lịch hẹn / Phiếu hoàn tiền trực tiếp và Popover trạng thái LiveKit/Silero VAD.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Chống chồng tiếng khi ngắt lời và tự fallback sang WebSocket mượt mà nếu máy chưa bật LiveKit.

**Qua mốc:** `3/3` Vitest và `vue-tsc --noEmit && vite build` xanh hoàn toàn. Commit dự kiến: `feat(voice-agent): complete m4`.

### M5 — Kiểm thử tự động & Xác minh LiveKit WebRTC Audio-to-Audio Live
**Trạng thái:** completed — Hoàn tất `8/8` pytest (Python 3.12), `ruff check/format` sạch 29 file, `3/3` Vitest, `scripts/evaluate.py` `5/5`, và bài test live End-to-End dùng client `livekit.rtc.Room` phát tiếng Việt thật qua LiveKit → Silero VAD Barge-in (`barge_in_ack count=1`) → Cloudflare Whisper → Llama 3.3 70B → WebRTC PCM (`+1,809` voiced frames).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Xác minh đủ cả luồng âm thanh WebRTC lẫn DataChannel Confirmation Gate và tự Reset sạch workspace sau test.

**Qua mốc:** Toàn bộ `ruff`, `8/8` pytest, `3/3` Vitest, `vite build`, `evaluate.py` `5/5` và live LiveKit WebRTC E2E đều xanh 100%. Commit dự kiến: `feat(voice-agent): complete m5`.

### M6 — Streaming STT/LLM/TTS độ trễ dưới 800ms & Tích hợp SIP Trunk 1900
**Trạng thái:** in_progress — Chờ nối Streaming STT (Deepgram), Streaming LLM theo token và LiveKit SIP Bridge kết nối tổng đài SIP Trunk (Stringee/VNPT/Twilio) để nhận cuộc gọi từ số điện thoại thật và đo phân vị độ trễ P50/P95 trên mạng thực tế.

- Giữ nguyên kiến trúc phòng LiveKit và 5 công cụ an toàn hiện tại khi cắm thêm đường truyền SIP Trunk.

**Qua mốc:** Độ trễ phản hồi giọng nói P50 < 900ms, nghe gọi ổn định từ số di động thật qua SIP Trunk và tỷ lệ ngắt lời sạch đạt >= 95%. Commit dự kiến: `feat(voice-agent): complete m6`.

### M7 — Đồng bộ tài liệu, sơ đồ kiến trúc và bản đồ code lên App học (Hoàn thiện 11/11 Repo)
**Trạng thái:** completed — Cập nhật trọn bộ README, Kiến trúc, API, Kế hoạch triển khai, Báo cáo triển khai, sơ đồ Mermaid và bản đồ code (`project-code-map.json`, `project-guides.json`, `project-diagrams.json`) của Mây Voice (Repo 11) lên ứng dụng học tập AI Path.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Hoàn thiện 11/11 dự án có đủ 5 tab Blueprint tương tác trên ứng dụng học tập AI Path.

**Qua mốc:** Toàn bộ test và build của `learning-app` xanh 100%. Commit dự kiến: `feat(voice-agent): complete m7`.
