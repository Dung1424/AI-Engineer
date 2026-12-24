# Chuẩn bị môi trường & Model — Mây Voice (Repo 11)

Mây Voice phối hợp **4 lớp model / công cụ**: LiveKit Server + Silero VAD chạy **100% cục bộ miễn phí**, Cloudflare Workers AI lo chép lời (STT) và hiểu hội thoại đa lượt (LLM), còn Google Neural TTS (kèm giọng macOS `Linh` dự phòng offline) lo tổng hợp giọng tổng đài.

## Yêu cầu hệ thống

- **Python 3.10–3.12** (trên macOS nên dùng `brew install python@3.12` vì `livekit-agents` yêu cầu Python >= 3.10).
- **LiveKit Server cục bộ:** `brew install livekit` (chạy chế độ `--dev` trên cổng `7880`, không tốn phí cloud).
- **FFmpeg:** `brew install ffmpeg` (giải mã âm thanh TTS sang PCM 24kHz đẩy lên WebRTC AudioSource).
- **Node.js >= 22.12** cho giao diện Vue 3 (`livekit-client`).

## Các model đang dùng

| Thành phần | Model / Công cụ | Nơi chạy | Dự phòng khi offline |
| --- | --- | --- | --- |
| Truyền thoại 2 chiều | LiveKit Server (`7880`) + WebRTC AEC/NS | Cục bộ (RAM ~30 MB) | Tự chuyển WebSocket `/ws/calls/{id}` |
| Phát hiện giọng & Ngắt lời | `silero.VAD` ONNX (16kHz) | Cục bộ (CPU ~120 MB) | Nút Ngắt lời thủ công trên giao diện |
| Speech-to-Text (STT) | `@cf/openai/whisper-large-v3-turbo` | Cloudflare Workers AI | Nhập câu thoại nhanh hoặc kịch bản mẫu |
| NLU & Trả lời đa lượt | `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | Cloudflare Workers AI | Chế độ **Luồng mẫu offline** xác định |
| Text-to-Speech (TTS) | Google Neural TTS (`vi-VN`) | HTTP streaming theo vế câu | Giọng macOS `Linh` (`say` → WAV 16kHz) |

## Biến môi trường (`backend/.env`)

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `VOICE_DATABASE_PATH` | `runtime/voice.sqlite3` | Đường dẫn SQLite lưu 5 bảng cuộc gọi, đơn hàng, lịch hẹn, phiếu hoàn tiền |
| `VOICE_CLOUDFLARE_ACCOUNT_ID` | *(trống)* | Account ID Cloudflare Workers AI |
| `VOICE_CLOUDFLARE_API_TOKEN` | *(trống)* | API Token Cloudflare Workers AI |
| `VOICE_CLOUDFLARE_LLM_MODEL` | `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | Model NLU đa lượt & soạn lời tổng đài |
| `VOICE_CLOUDFLARE_STT_MODEL` | `@cf/openai/whisper-large-v3-turbo` | Model nhận diện giọng nói tiếng Việt |
| `VOICE_LIVEKIT_URL` | `ws://127.0.0.1:7880` | Địa chỉ LiveKit Server cục bộ |
| `VOICE_LIVEKIT_API_KEY` / `SECRET` | `devkey` / `secret` | Cặp khóa phát JWT cho chế độ `--dev` cục bộ |

## Khởi động nhanh 1 lệnh

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/11-voice-agent
python3 scripts/dev.py
```

Lệnh sẽ tự chạy migration SQLite, bật LiveKit (`7880`), FastAPI (`8020`) và Vue 3 (`5185`).
