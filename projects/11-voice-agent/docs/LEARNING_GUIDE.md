# Học Repo 11 từ đầu — Tổng đài AI đàm thoại thời gian thực

Mục tiêu của Repo 11 là giúp bạn tự giải thích và nắm vững kiến trúc **Real-time Voice Agent**: vì sao thoại 2 chiều phải dùng WebRTC thay vì HTTP từng câu, cách ngắt lời tức thì phía server không bị nói chồng, và cách giữ an toàn dữ liệu khi AI nói chuyện trực tiếp với khách hàng.

## Buổi 1 — Vì sao cần LiveKit WebRTC & Silero VAD?

Khi bạn gọi điện cho trợ lý AI bằng HTTP thông thường, hai sự cố lập tức xảy ra:
- **Vọng âm (Echo):** loa máy tính phát tiếng AI, micro thu lại chính tiếng đó và gửi ngược lên máy chủ khiến AI tự trả lời chính mình.
- **Nói chồng khi ngắt lời (Barge-in):** AI đang nói câu dài, bạn chen ngang *"khoan đã, tra đơn 901 giúp anh"* nhưng audio cũ vẫn tiếp tục phát đè lên câu trả lời mới.

**Giải pháp trong Repo 11:**
- Trình duyệt kết nối phòng **LiveKit WebRTC** có bật sẵn khử vọng âm (`echoCancellation`) và lọc ồn (`noiseSuppression`).
- Máy chủ chạy **Silero VAD ONNX** trên luồng 16kHz; ngay khi thấy khách bắt đầu nói (`START_OF_SPEECH`), server xóa sạch hàng đợi phát (`audio_source.clear_queue()`) để AI im bặt trong `< 150ms`.

*Thực hành:* Bấm **Bắt đầu cuộc gọi**, đợi AI chào 1 giây rồi nói chen ngang và quan sát bộ đếm `barge_in_count` tăng lên mà không hề bị nói đè 2 giọng.

## Buổi 2 — Zero-Regex NLU & Trí nhớ đa lượt (`DialogState`)

Người gọi điện hiếm khi nói gọn một câu đủ 4 thông tin. Họ thường nói rải rác qua 3–4 lượt (*"đặt lịch giúp anh"* → *"14 giờ ngày mai"* → *"anh Trần Minh 0912345678"*), thậm chí đọc khẩu ngữ *"đơn chín không một"*.

- Mở [policy.py](../backend/src/voice_agent/domain/policy.py) xem cách `normalize_spoken_transcript` chuẩn hóa số và mã đơn.
- Mở [dialog_state.py](../backend/src/voice_agent/domain/dialog_state.py) và [agent.py](../backend/src/voice_agent/providers/agent.py) xem cách Llama 3.3 70B trả JSON có cấu trúc rồi hợp nhất dần vào `DialogState` lưu trong SQLite mà không tự bịa mã đơn chưa được nhắc.

## Buổi 3 — Cổng xác nhận bằng lời & Chống bịa đặt (`Grounding`)

Trong tổng đài có thao tác ghi thật (đặt lịch kỹ thuật viên, tạo phiếu hoàn tiền `1.200.000đ`), nghe nhầm một con số có thể gây sai sót nghiêm trọng.

- Mọi công cụ đọc (`lookup_order`, `check_policy`) được chạy ngay để trả lời nhanh.
- Mọi công cụ ghi (`book_appointment`, `create_refund_request`) bắt buộc đi qua **Cổng xác nhận bằng lời (`pending_confirmation`)**: AI đọc lại thông tin để khách xác nhận ở lượt kế tiếp rồi mới mở transaction `BEGIN IMMEDIATE` ghi DB.
- Sau khi LLM soạn lời đáp, `verify_response_grounding` kiểm tra lại để đảm bảo AI không bao giờ nói *"em đã đặt xong"* khi tool ghi chưa chạy thành công.

## Buổi 4 — Làm sạch văn nói & Tối ưu độ trễ câu đầu (TTFA)

Mở [domain/speech.py](../backend/src/voice_agent/domain/speech.py) để xem hai kỹ thuật nhỏ nhưng quyết định cảm giác "tự nhiên" của tổng đài AI:
1. `clean_for_speech`: xóa dấu Markdown, chuyển `anh/chị` → `anh chị` (tránh TTS đọc *"anh trên chị"*), đổi `14:00` → `14 giờ` và tiền tệ sang chữ tiếng Việt.
2. `split_into_clauses` + **prefetch song song**: tách câu trả lời thành từng vế ngắn để phát vế 1 ngay lập tức trong lúc tải nền vế 2, giúp giảm rõ rệt thời gian im lặng trước khi khách nghe thấy tiếng đầu tiên.
