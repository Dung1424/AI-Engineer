# Repo 11 — Tổng đài AI đàm thoại 2 chiều thời gian thực (Mây Voice)

**Mây Voice** là hệ thống **Real-time Voice Agent** (tổng đài AI nghe – hiểu – gọi công cụ – trả lời bằng giọng nói 2 chiều) chạy trên **LiveKit WebRTC Server cục bộ (`livekit-server --dev`) + Silero VAD phía máy chủ + FastAPI + Cloudflare Whisper v3 Turbo (STT) + Cloudflare Llama 3.3 70B (`DialogState` + Xác nhận bằng lời + Chống bịa đặt) + Google Neural TTS Streaming + Vue 3**.

Không cần phần cứng chuyên dụng — chạy 100% cục bộ trên máy cá nhân (tự động dự phòng sang WebSocket nếu LiveKit chưa bật) và có sẵn 4 nút kịch bản mẫu 1 chạm.

## Kiến trúc nổi bật

- **LiveKit WebRTC + Silero VAD phía server & Ngắt lời tức thì (*Barge-in*):** Khử vọng âm (AEC), lọc tạp âm (NS) và phát hiện giọng nói bằng **Silero VAD ONNX** ở phía máy chủ; ngay khi khách cất tiếng chen lời, server xóa ngay hàng đợi âm thanh (`clear_queue`) trong tích tắc và hủy lượt đang nói.
- **Zero-Regex NLU & `DialogState` bền vững:** Dùng Cloudflare **Llama 3.3 70B** hiểu tự nhiên cả tiếng Việt không dấu/khẩu ngữ, lưu ngữ cảnh đa lượt trong SQLite, bật **Xác nhận bằng lời (*Verbal Confirmation Gate*)** trước mọi thao tác ghi đơn/đặt lịch và chặn bịa đặt (*Anti-Hallucination Grounding*).
- **Streaming TTS từng vế câu & Chuẩn hóa văn nói:** Lọc sạch Markdown, chuyển dấu gạch chéo (`anh/chị` → *anh chị*), mã đơn (`ORD-901`) và tiền tệ (`1.200.000đ` → *1 triệu 200 nghìn đồng*) sang văn nói tự nhiên, phát trực tiếp PCM 24kHz lên track WebRTC và đo chi tiết **STT / LLM+Tool / TTS câu đầu / Tổng (ms)**.
- **5 công cụ tổng đài an toàn & Chốt chặn tài chính:** `lookup_order`, `check_policy`, `book_appointment` (chống trùng khung giờ), `create_refund_request` (khóa trần theo DB, chỉ tạo phiếu chờ quản lý duyệt), `transfer_to_human` (*Warm Transfer* khi khách bức xúc hoặc gặp Prompt Injection).
- **Chọn giọng tổng đài Nam / Nữ:** Chuyển linh hoạt giữa *Hoài My (Nữ)* và *Nam Minh (Nam)*.

## Cài và chạy local

Yêu cầu: **LiveKit Server** (`brew install livekit`), **Python 3.10–3.12** (`brew install python@3.12`), **FFmpeg** (`brew install ffmpeg`) và **Node.js >=22.12**:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/11-voice-agent
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip setuptools wheel
backend/.venv/bin/python -m pip install -e "backend[dev]"
npm --prefix frontend install
python3 scripts/dev.py
```

Lệnh `python3 scripts/dev.py` tự khởi động đồng thời 3 dịch vụ cục bộ:
- **LiveKit WebRTC Server:** `ws://127.0.0.1:7880` (`devkey` / `secret`)
- **Backend FastAPI + Silero VAD Worker:** [Swagger API](http://127.0.0.1:8020/api/docs)
- **Giao diện Mây Voice (Vue 3):** [http://127.0.0.1:5185/](http://127.0.0.1:5185/) (`local-workspace`, không cần đăng nhập)

## Kiểm tra

```bash
backend/.venv/bin/ruff check backend scripts
backend/.venv/bin/python -m pytest backend/tests -q
npm --prefix frontend test
npm --prefix frontend run build
backend/.venv/bin/python scripts/evaluate.py
```
