# Đọc code theo luồng sử dụng — Mây Voice (Repo 11)

Đọc theo đúng hành trình một câu nói của khách đi từ micro trình duyệt tới phòng LiveKit WebRTC, qua Silero VAD, Whisper, Llama 3.3 70B, SQLite và phát ngược lại giọng tổng đài PCM 24kHz.

## 1. Khởi động 3 dịch vụ cục bộ

[scripts/dev.py](../scripts/dev.py) kiểm tra 3 cổng (`7880`, `8020`, `5185`), chạy migration SQLite (`voice-agent init-db`), bật `livekit-server --dev`, khởi động FastAPI và chờ readiness rồi mới mở Vite.

Trong [main.py](../backend/src/voice_agent/main.py), `create_app` lắp ráp `Settings` → `Store` → `SpeechProvider` → `VoiceAgentBrain` → `VoiceService` → `LiveKitCallManager`, đồng thời dọn toàn bộ phòng LiveKit đang mở khi server tắt qua `lifespan`. Đọc thêm [config.py](../backend/src/voice_agent/config.py) và [cli.py](../backend/src/voice_agent/cli.py) để xem cách tách cấu hình môi trường khỏi logic nghiệp vụ.

## 2. Mở cuộc gọi & Cấp token phòng LiveKit WebRTC

[useVoiceSession.ts](../frontend/src/composables/useVoiceSession.ts) gọi [api.ts](../frontend/src/services/api.ts) tạo bản ghi cuộc gọi mới (`POST /api/calls`), sau đó xin JWT tại `POST /api/calls/{call_id}/livekit-token` trong [routes.py](../backend/src/voice_agent/api/routes.py).

Điểm đáng chú ý là backend cho AI Agent tham gia phòng trước khi trả token về trình duyệt để câu chào đầu tiên phát ra ngay khi khách nối máy. Nếu máy chưa chạy `livekit-server` ở cổng `7880`, frontend tự chuyển sang [ws.py](../backend/src/voice_agent/api/ws.py) làm kênh WebSocket dự phòng mà không vỡ giao diện.

## 3. Silero VAD 16kHz & Ngắt lời tức thì (Server-side Barge-in)

Mở [livekit_worker.py](../backend/src/voice_agent/services/livekit_worker.py) và theo dõi `LiveKitVoiceSession._consume_caller_audio`:

1. Nhận từng frame PCM 16kHz từ track micro của khách hàng.
2. Đưa liên tục vào mô hình `silero.VAD` ONNX.
3. Khi `START_OF_SPEECH` xuất hiện trong lúc AI đang nói → gọi ngay `audio_source.clear_queue()`, hủy task phát TTS hiện tại và ghi nhận `barge_in_count` vào DB.
4. Khi `END_OF_SPEECH` xuất hiện → gom các khung PCM của câu vừa nói thành file WAV gửi sang bước chép lời.

## 4. Chép lời, Chuẩn hóa khẩu ngữ & Zero-Regex NLU

- [speech.py](../backend/src/voice_agent/providers/speech.py): gửi WAV lên Cloudflare Whisper v3 Turbo, lọc chuỗi ảo giác khi nền im lặng (`_is_silence_hallucination`).
- [policy.py](../backend/src/voice_agent/domain/policy.py): `normalize_spoken_transcript` chuẩn hóa các cách đọc số/mã đơn bằng miệng (*"chín không một"* → `ORD-901`); `detect_injection_signals` và `wants_human_handoff` chặn tấn công lệnh giả mạo hoặc chuyển nhân viên thật.
- [dialog_state.py](../backend/src/voice_agent/domain/dialog_state.py) và [agent.py](../backend/src/voice_agent/providers/agent.py): `VoiceAgentBrain._understand_turn_with_llm` dùng Llama 3.3 70B trích xuất JSON cấu trúc rồi hợp nhất vào `DialogState` lưu bền vững theo từng cuộc gọi.

## 5. Cổng xác nhận bằng lời, Chống bịa đặt & Streaming TTS 24kHz

- Trong [agent.py](../backend/src/voice_agent/providers/agent.py) và [store.py](../backend/src/voice_agent/repositories/store.py): thao tác đọc (`lookup_order`, `check_policy`) chạy ngay; thao tác ghi (`book_appointment`, `create_refund_request`) bắt buộc đi qua `pending_confirmation` chờ khách chốt bằng lời ở lượt tiếp theo mới mở transaction `BEGIN IMMEDIATE` ghi SQLite.
- `verify_response_grounding` rà soát câu LLM vừa viết để chặn tuyệt đối việc báo "đã đặt lịch / đã hoàn tiền" khi tool chưa thực thi thành công.
- [domain/speech.py](../backend/src/voice_agent/domain/speech.py): `clean_for_speech` làm sạch ký hiệu Markdown, chuyển `anh/chị` → `anh chị`, `14:00` → `14 giờ`, tiền VND thành lời đọc tự nhiên và `split_into_clauses` cắt câu thành từng vế ngắn để `_stream_clauses_over_webrtc` phát song song (prefetch vế 2 trong khi phát vế 1).

## Đọc test để nắm hợp đồng bảo vệ

| File test | Hành vi được bảo vệ |
| --- | --- |
| [test_voice_agent.py](../backend/tests/test_voice_agent.py) | Chuẩn hóa khẩu ngữ, Cổng xác nhận bằng lời, chống trùng khung giờ, khóa trần hoàn tiền, Warm Transfer, làm sạch văn nói và export Markdown |
| [VoiceAgentUI.test.ts](../frontend/src/components/VoiceAgentUI.test.ts) | Hiển thị trạng thái cuộc gọi, nhật ký hội thoại và thao tác bảng bên phải |
| [evaluate.py](../scripts/evaluate.py) | Đánh giá tự động 5 kịch bản thoại đa lượt (ORD-901, đặt lịch, trùng giờ, ORD-902 quá hạn, Warm Transfer) |
