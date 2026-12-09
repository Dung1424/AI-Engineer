# Repo 07 — Xử lý cuộc gọi với Mây Notes

Ứng dụng local giúp đi từ bản ghi âm đến bản chép lời, ghi chú có nguồn và kết quả đối chiếu của người dùng. Backend Python chia lớp, database SQLite có migration; giao diện Vue 3/TypeScript. Chưa cần Docker hoặc dịch vụ cloud.

**Bắt đầu học:** [Bản chất và bài thực hành](docs/LEARNING_GUIDE.md) → [Kiến trúc](docs/ARCHITECTURE.md) → [Đọc code theo một yêu cầu](docs/CODE_WALKTHROUGH.md).

## Repo này giải quyết việc gì?

Ví dụ một khách gọi hỏi đơn hàng. Người hỗ trợ nói sẽ kiểm tra mã vận đơn và gửi email. Ứng dụng nhận audio, chép lại lời nói kèm mốc thời gian, giúp nghe và sửa từ sai rồi trích ý chính, việc cần theo dõi và điểm đã thống nhất. Mỗi ý có câu trích để quay về nguồn.

| Bạn làm trên giao diện | Kết quả được lưu |
| --- | --- |
| Tải bản ghi hoặc chọn mẫu | WAV mono 16 kHz sau chuẩn hóa |
| Chạy Whisper | Một phiên bản bản chép mới, kèm model fingerprint |
| Nghe lại và sửa câu chữ | Phiên bản hiệu chỉnh mới; giữ bản cũ |
| Tạo ghi chú | Báo cáo nháp gắn đúng phiên bản nguồn |
| Bấm đoạn dẫn | Mở bản chép nguồn, tua audio tới mốc bắt đầu |
| Đối chiếu | Trạng thái và ghi chú của người dùng |
| Mở lịch sử / xuất JSON | Báo cáo cùng bản chép nguồn của chính nó |

**Đã chạy thật:** FFmpeg, Whisper base đa ngôn ngữ trên CPU và baseline TF-IDF trích đoạn. Có hai mẫu audio giọng máy Việt/Anh kèm tham chiếu. Bản tham chiếu được gắn nhãn riêng, không giả làm kết quả Whisper.

**Ollama:** có adapter JSON schema, kiểm nguồn, timeout và kiểm thử bằng HTTP giả lập; chưa chạy inference LLM thật trong môi trường đã kiểm. Việc khởi động bản Ollama tải thử bị chặn khi cần tạo khóa cấu hình trong thư mục người dùng. Baseline vẫn dùng được. Xem [chuẩn bị model](docs/MODEL_SETUP.md) và [kết quả đánh giá](docs/EVALUATION.md).

## Chạy trên máy

Cần Python 3.9–3.12, Node >=22.12, npm, FFmpeg và ffprobe. Bộ phiên bản khóa đã được kiểm trên macOS Apple Silicon, Python 3.9.6. Máy/phiên bản Python khác có thể cần giải lại dependency từ `pyproject.toml` nếu wheel cũ không hỗ trợ.

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/07-call-processing
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip
backend/.venv/bin/python -m pip install -r backend/requirements-lock.txt
backend/.venv/bin/python -m pip install --no-deps -e backend
npm --prefix frontend ci
ffmpeg -version
ffprobe -version
backend/.venv/bin/call-notes prepare-whisper
python3 scripts/dev.py
```

`prepare-whisper` cần mạng để tải một lần khoảng 145 MB, kiểm SHA-256 trước khi dùng. Sau đó audio được xử lý local, không dùng API nhận dạng cloud. Trong workspace hiện tại model đã có. Hai mẫu WAV được đóng kèm nên không cần tạo lại bằng dịch vụ TTS.

Mở **http://127.0.0.1:5181/**. API/Swagger: **http://127.0.0.1:8016/api/docs**. Script áp dụng migration trước khi chạy, không tự tải model, không tự tắt process chiếm cổng. Nhấn Ctrl+C để dừng cả hai server.

Nếu cần cổng khác:

```bash
python3 scripts/dev.py --api-port 8026 --web-port 5191
```

Không cần activate venv khi gọi đường dẫn Python trực tiếp như trên. Nếu muốn làm trong backend:

```bash
cd backend
source .venv/bin/activate
call-notes init-db
python -m pytest -q
deactivate
```

## Một vòng dùng thử

1. Chọn **Mẫu tiếng Việt**. Đọc nhãn “Tham chiếu · giọng máy”: đây là câu gốc dùng tạo audio.
2. Chọn ngôn ngữ Việt, bấm **Chép lại bằng Whisper**. Đợi job hoàn tất, nghe các đoạn liên quan mã vận đơn và hẹn gọi.
3. Bấm hiệu chỉnh, sửa từ sai và lưu. Mốc thời gian giữ từ bản nguồn; thao tác này chưa căn chỉnh lại từng từ.
4. Bấm **Tạo ghi chú** bằng baseline. Bấm một câu dẫn để quay lại đoạn audio tương ứng.
5. Ghi nhận sau khi nghe lại rồi lưu đối chiếu. Thử mở phiên bản cũ và xuất JSON để xem nguồn đi kèm.

## Phạm vi bản local

Nhận một track mono/stereo, WAV/MP3/M4A/FLAC/OGG/AAC và container âm thanh tương thích; tối đa **15 MiB, 0,2–180 giây**. Giải mã được mới chấp nhận, không tin phần mở rộng file; không tự cắt phần quá dài. Tối đa 20 bản ghi/phiên, 60 job/bản ghi, 8 job đang chờ/chạy toàn ứng dụng. Một worker xử lý lần lượt.

Phiên trình duyệt ẩn danh được tách bằng cookie HttpOnly, dữ liệu lưu trong `backend/runtime/calls.sqlite3`. Xóa cookie sẽ mất quyền mở dữ liệu của phiên cũ; database không tự xóa theo hạn cookie. Đây chưa phải đăng nhập người dùng hoặc hệ thống lưu giữ dữ liệu doanh nghiệp.

Chưa có diarization (ai nói), live streaming, phân loại cảm xúc, chấm điểm nhân viên hay tự gửi email/thực thi việc cần làm. Ghi chú không có nghĩa là công việc đã được thực hiện. Chuẩn hóa âm thanh không khử ồn và không làm cho mọi lời nói trở nên chính xác.

Kiến trúc có các cơ chế cần học trước khi mở rộng production: migration, transaction ngắn, CAS revision, idempotency, job timeout, snapshot và dẫn nguồn. Hàng đợi chạy trong process, một API worker; restart đánh dấu job còn dở là interrupted, không tự tiếp tục. [Kiến trúc](docs/ARCHITECTURE.md) giải thích các giới hạn này.

## Kiểm tra lại

```bash
backend/.venv/bin/python -m pytest backend/tests -q
backend/.venv/bin/ruff check backend/src backend/tests backend/migrations scripts
backend/.venv/bin/python -m pip check
npm --prefix frontend test
npm --prefix frontend run build
backend/.venv/bin/python scripts/evaluate.py
```

Lệnh cuối chạy model thật trên hai audio giọng máy, mất nhiều thời gian hơn unit test; lưu kết quả vào `backend/runtime/evaluation_report.json`. Bộ pytest dùng pipeline giả cho kiểm tra giao thức/DB và FFmpeg thật cho kiểm âm thanh; adapter Ollama dùng HTTP giả lập. Không lấy test giả lập làm bằng chứng về độ chính xác model.

## Tài liệu trong repo

| Tài liệu | Bạn sẽ hiểu |
| --- | --- |
| [LEARNING_GUIDE](docs/LEARNING_GUIDE.md) | Âm thanh, ASR, summary, ví dụ và bài tự kiểm |
| [ARCHITECTURE](docs/ARCHITECTURE.md) | Các lớp, 4 bảng, job và luồng lỗi |
| [CODE_WALKTHROUGH](docs/CODE_WALKTHROUGH.md) | Nên mở file nào trước, dữ liệu đi đâu |
| [MODEL_SETUP](docs/MODEL_SETUP.md) | Whisper/Ollama, cấu hình và lỗi thường gặp |
| [EVALUATION](docs/EVALUATION.md) | Kết quả chạy thật và phạm vi có thể kết luận |
| [DATA_SOURCES](docs/DATA_SOURCES.md) | Nguồn audio, quyền riêng tư, tái tạo mẫu |

Tên file, biến và khóa dữ liệu dùng tiếng Anh; giải thích và giao diện dùng tiếng Việt.
