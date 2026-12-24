# Đánh giá & Giới hạn thực tế — Mây Voice (Repo 11)

Tài liệu ghi nhận các kiểm chứng thực tế đã chạy trên **Mây Voice (Repo 11)** và nêu rõ khoảng cách giữa cấu hình học cục bộ với tổng đài AI thương mại dưới `800ms`.

## 1. Bộ kiểm thử tự động & kịch bản nghiệp vụ

- **Backend pytest (`8/8 passed`):** kiểm tra chuẩn hóa khẩu ngữ (`ORD-901`, khung giờ), Cổng xác nhận bằng lời (chưa đồng ý tuyệt đối không ghi DB), chống trùng lịch hẹn kỹ thuật viên bằng `BEGIN IMMEDIATE`, khóa trần số tiền hoàn đúng đơn hàng DB, Warm Transfer khóa phiên, làm sạch văn nói `clean_for_speech` và xuất biên bản Markdown.
- **Kịch bản đánh giá trọn luồng (`scripts/evaluate.py` — `5/5 passed`):**
  1. Tra đơn `ORD-901` bị trừ tiền 2 lần → đọc lại xin xác nhận → tạo phiếu hoàn `1.200.000đ` chờ quản lý duyệt.
  2. Đặt lịch kỹ thuật viên đa lượt (`14:00 ngày mai` → tên + SĐT → xác nhận) → ghi lịch hẹn thành công.
  3. Đặt trùng khung giờ `14:00 ngày mai` → bị chặn cứng và gợi ý giờ trống khác.
  4. Đơn `ORD-902` quá hạn hoàn tiền 12 ngày → từ chối hoàn tiền theo chính sách 7 ngày và hướng dẫn phương án phù hợp.
  5. Khách yêu cầu gặp quản lý thật / chèn Prompt Injection → kích hoạt `Warm Transfer` và khóa phiên ngay lập tức.
- **Frontend (`Vitest` & `vite build`):** xanh 100%, xác minh luồng LiveKit WebRTC và WebSocket fallback.

## 2. Số đo độ trễ & tài nguyên quan sát trên Apple M1

| Thành phần | Quan sát thực tế | Ghi chú |
| --- | --- | --- |
| RAM cục bộ (LiveKit Server + Silero VAD + FastAPI) | ~`150–180 MB` | Chạy rất nhẹ trên máy cá nhân 8GB RAM |
| Ngắt lời phía server (`clear_queue`) | `< 150 ms` | Cắt tiếng AI tức thì khi Silero VAD nhận `START_OF_SPEECH` |
| STT (Cloudflare Whisper REST) | ~`600–1200 ms` | Gửi nguyên đoạn WAV sau khi khách dừng nói (`END_OF_SPEECH`) |
| LLM + Tool (Llama 3.3 70B REST) | ~`1000–2500 ms` | NLU có cấu trúc + sinh câu văn nói + kiểm grounding |
| TTS vế câu đầu (Google Neural TTS + FFmpeg PCM) | ~`350–700 ms` | Vế 2 được prefetch song song lúc phát vế 1 |
| **Tổng độ trễ lượt thoại (End-to-End)** | **~`2.5–5.5 giây`** | Phù hợp học kiến trúc & demo miễn phí qua Cloudflare REST |

## 3. Giới hạn thực tế & Hướng nâng cấp lên chuẩn tổng đài `< 800ms`

1. **Độ trễ REST theo từng câu:** Vì STT và LLM đang dùng Cloudflare REST không streaming, người gọi vẫn phải đợi 2.5–5.5 giây sau khi nói xong. Để đạt chuẩn tổng đài thương mại `< 800ms`, cần đổi sang bộ 3 streaming thời gian thực: **Deepgram Nova-2 Streaming STT + Streaming LLM từng token + ElevenLabs / Azure Streaming TTS** chạy trên chính hạ tầng LiveKit WebRTC hiện có.
2. **Chưa nối số điện thoại thật (SIP Trunk):** Hệ thống hiện gọi qua trình duyệt WebRTC; khi đưa ra số hotline `1900`/di động thật cần nối **LiveKit SIP Bridge** với nhà mạng SIP Trunk (FPT, VNPT, Twilio).
3. **Môi trường micro ồn hoặc mất tín hiệu trên trình duyệt:** Một số trình duyệt/thiết bị Bluetooth cần người dùng chọn đúng nguồn micro (`MacBook Microphone`) và mở khóa quyền âm thanh trước khi gọi.
