# Nguồn dữ liệu và quyền riêng tư

## Audio đóng kèm

Hai file `backend/data/samples/vietnamese.wav` và `english.wav` là audio tổng hợp từ các câu thoại tự viết hư cấu về kiểm tra đơn hàng. JSON cùng tên chứa text và mốc thời gian từng câu. Chúng không chứa cuộc gọi khách hàng, danh tính hay đơn hàng thật.

Audio được tạo bằng gTTS 2.5.4 gọi dịch vụ Google TTS, rồi FFmpeg chuyển thành PCM16 mono 16 kHz, ghép các câu với khoảng lặng 0,3 giây. Các mốc reference lấy theo độ dài từng câu tạo ra, không phải Whisper dự đoán. `reference-gtts` và `self-authored-gtts-v1` giúp phân biệt nguồn này với ASR.

Script kiểm frame/amplitude để không chấp nhận file im lặng như một mẫu lời nói. Voice hệ thống macOS đã thử trước đó nhưng không tạo lời nói trong môi trường kiểm; WAV cuối cùng là gTTS, không được mô tả là giọng Linh/Samantha hoặc tái tạo offline.

Tái tạo là thao tác tùy chọn, cần mạng và gửi **các câu hư cấu trong script** tới dịch vụ TTS:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/07-call-processing
backend/.venv/bin/python -m pip install -e 'backend[samples]'
backend/.venv/bin/python scripts/prepare_samples.py
```

Không cần chạy bước này khi clone: WAV đã có. Kết quả dịch vụ TTS có thể đổi theo thời gian; hãy chạy lại evaluation nếu tái tạo. Không dùng script này để gửi bản chép khách hàng nhạy cảm đi nơi khác.

## Dữ liệu ứng dụng

Upload của bạn được chuẩn hóa local bằng FFmpeg; giữ WAV chuẩn hóa trong SQLite, không giữ file raw upload sau khi xử lý. Whisper đọc file local; baseline chỉ đọc bản chép. Nếu bật adapter Ollama, văn bản được gửi qua HTTP tới service loopback đã cấu hình. Không tích hợp ASR cloud hoặc telemetry nội dung trong code repo.

Database chưa mã hóa; thư mục tạm chứa audio trong lúc xử lý. Truy cập dựa cookie ẩn danh của trình duyệt, không phải tài khoản. Cookie hết hạn/xóa không đồng nghĩa dữ liệu tự xóa. Nút xóa bản ghi xóa các hàng liên quan; SQLite/ổ đĩa/backup không bảo đảm xóa vật lý mọi dấu vết. Chỉ dùng dữ liệu phù hợp phạm vi học local.

## Model và thư viện

Whisper tải từ kho chính thức của OpenAI; dependency, code và model có giấy phép/điều khoản upstream cần đọc khi phân phối. FFmpeg là binary riêng trên máy. Ollama/Qwen là tùy chọn chưa chạy thật trong lần kiểm. [MODEL_SETUP](MODEL_SETUP.md) liên kết tới tài liệu chính thức và ghi phiên bản/hash đã dùng; không đưa model lớn, executable, database hay node_modules lên Git.
