# Chuẩn bị công cụ và model

## FFmpeg

Cần cả `ffmpeg` và `ffprobe` có trên PATH. macOS có thể cài qua Homebrew:

```bash
brew install ffmpeg
ffmpeg -version
ffprobe -version
```

Môi trường đã kiểm có FFmpeg/ffprobe 9.0.1. Repo dùng lệnh subprocess với danh sách tham số, chỉ protocol file/pipe, thư mục tạm do server quản lý. Chưa hỗ trợ video hoặc nhiều audio track.

## Whisper base

Whisper là model ASR có sẵn; repo dùng **base đa ngôn ngữ**, không phải `base.en`. CPU, float32, hai thread, task transcribe. Không yêu cầu GPU để chạy hai mẫu ngắn, cũng không huấn luyện trong repo này.

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/07-call-processing
backend/.venv/bin/call-notes prepare-whisper
```

Trọng số lưu `backend/runtime/whisper/base.pt`, kích thước kiểm được **145262807 byte**. SHA-256:

```text
ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205f891f668f8b0e6c6326e34e
```

Downloader dùng URL chính thức theo Whisper v20250625, HTTPS với certifi, tải file tạm, kiểm hash rồi thay atomically. Request không tự tải. Readiness nhẹ chỉ kiểm file/kích thước; trước inference kiểm đủ hash. Trạng thái “có model” không bảo đảm checkpoint chưa bị hỏng; nếu hash sai, chuẩn bị lại.

Nguồn: [OpenAI Whisper](https://github.com/openai/whisper), [mã loader v20250625](https://github.com/openai/whisper/blob/v20250625/whisper/__init__.py). Xem README upstream về model, giới hạn và giấy phép.

## Ollama tùy chọn

Baseline không cần Ollama. Muốn thử LLM, cài ứng dụng/CLI Ollama theo [trang chính thức](https://ollama.com/download), mở dịch vụ và tải model:

```bash
ollama pull qwen2.5:1.5b
ollama list
```

Nếu không dùng app tự mở dịch vụ, chạy `ollama serve` trong một Terminal riêng. Không mở hai service cùng cổng 11434. Adapter mặc định chỉ gọi `http://127.0.0.1:11434`, kiểm model đúng tên từ `/api/tags`. Refresh thư viện trên UI sau khi model sẵn sàng.

Adapter dùng `/api/generate`, stream false, `format` JSON schema, temperature 0, context 8192, output 1024, keep_alive 0. Giới hạn context bằng byte UTF-8 theo ngân sách thận trọng, không tokenizer model chính xác; quá ngân sách sẽ từ chối thay vì cắt mất nguồn. Có thể dùng baseline khi bản chép dài.

**Phạm vi kiểm thực tế:** bản Ollama CLI tải thử đã kiểm checksum nhưng không khởi động được vì môi trường không cho tạo khóa tại `~/.ollama/id_ed25519`. Chưa tải model Qwen và chưa kiểm inference Ollama thật. Không sửa HOME để lách quyền. Bộ kiểm HTTP giả chỉ chứng minh giao thức và kiểm lỗi; cần chạy bộ audio/text đại diện và nghe lại trước khi dùng output LLM.

Nguồn giao thức: [Generate API](https://docs.ollama.com/api/generate), [Structured outputs](https://docs.ollama.com/capabilities/structured-outputs). Model và ứng dụng Ollama có vòng đời riêng; cài xong chưa đồng nghĩa model mong muốn đã tải.

## Cấu hình

Sao chép `backend/.env.example` thành `backend/.env` nếu cần thay mặc định. Đường dẫn tương đối được tính từ backend root.

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `CALL_DATABASE_PATH` | `runtime/calls.sqlite3` | SQLite riêng repo |
| `CALL_WHISPER_DIRECTORY` | `runtime/whisper` | Nơi tìm base.pt |
| `CALL_FFMPEG_PATH` / `CALL_FFPROBE_PATH` | `ffmpeg` / `ffprobe` | Binary thực thi |
| `CALL_ASR_TIMEOUT_SECONDS` | `240` | Deadline subprocess ASR, 30–600 |
| `CALL_OLLAMA_URL` | `http://127.0.0.1:11434` | HTTP loopback, không user/password/path |
| `CALL_OLLAMA_MODEL` | `qwen2.5:1.5b` | Tên model khớp tags |
| `CALL_OLLAMA_TIMEOUT_SECONDS` | `120` | Timeout HTTP, 10–300 |

`scripts/dev.py` tự cấu hình allowed origins và proxy theo cổng được chọn. File .env, runtime, venv, node_modules và trọng số không đưa lên Git. Lockfile npm và Python cùng source, migration, hai WAV nhỏ và reference được giữ.

## Khi gặp lỗi

| Hiện tượng | Cách kiểm |
| --- | --- |
| Nút Whisper bị khóa | Chạy prepare-whisper, tải lại workspace; xem file model |
| FFmpeg chưa có | Kiểm cả ffmpeg/ffprobe trên PATH của process API |
| Lỗi 409 | Nguồn/revision đã thay đổi hoặc đang có job; đọc bản mới, bản nháp được giữ |
| Ollama chưa sẵn sàng | Dịch vụ có chạy không, model list có đúng tên không; tiếp tục bằng baseline |
| Job interrupted | Server đã dừng/restart; dữ liệu cũ giữ nguyên, chạy lại bằng yêu cầu mới |
| Model trả sai schema/nguồn | Không lưu output; thử baseline, không tắt validator để “chạy cho được” |
| Mẫu hiện chữ ngay khi thêm | Đó là reference có nhãn; bấm Whisper để chạy ASR thật |

Không cần cài gTTS khi sử dụng thường ngày. Chỉ khi chủ động tái tạo mẫu mới dùng extra samples và mạng, theo [nguồn dữ liệu](DATA_SOURCES.md).
