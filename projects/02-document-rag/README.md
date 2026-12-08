# Repo 02 · Mây Knowledge — Hỏi đáp tài liệu có nguồn

Bạn đưa tài liệu vào kho, lập chỉ mục rồi đặt câu hỏi. Giao diện cho biết đoạn nào được tìm thấy, đoạn nào được đưa vào context và nguồn nào được dùng trong câu trả lời. Bấm nguồn để xem đúng trang và phần văn bản được tô sáng.

**Chạy thử:** [Giao diện local](http://127.0.0.1:5175/) · [API và schema](http://127.0.0.1:8011/api/docs). Hai địa chỉ chỉ hoạt động khi server đang chạy trên máy.

## Chạy ứng dụng

Cần Python 3.9–3.13 và Node từ 22.12. Mỗi repo có venv riêng; không dùng venv của repo 01. Môi trường thực tế đã kiểm được ghi trong [ENVIRONMENT.md](docs/ENVIRONMENT.md).

Cài backend một lần:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/02-document-rag/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp -n .env.example .env
rag-workspace init-db
```

`cp -n` giữ file cấu hình nếu đã có. Trong `.env`, tên model Ollama đang để trống; chế độ mặc định vẫn chạy được.

Cài frontend một lần:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/02-document-rag/frontend
npm ci
```

Sau đó, mỗi lần dùng chỉ cần mở một Terminal và chạy:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/02-document-rag
python3 scripts/dev.py
```

Script dùng Python trong `backend/.venv`, áp dụng migration rồi mở backend **8011** và frontend **5175**. Nhấn **Ctrl+C** để dừng các process của phiên này. Nếu cổng đang bận, script báo lỗi để bạn xử lý; repo 01 tiếp tục dùng cổng riêng.

## Thử trong 5 phút

1. Chọn **Dùng 8 tài liệu mẫu**. Đây là chính sách của một thư viện giả lập, không phải quy định thực tế.
2. Chọn **TF-IDF** và **Lập chỉ mục**. Đợi kho báo sẵn sàng.
3. Hỏi: **“Thư viện mở cửa thứ Bảy lúc mấy giờ?”** ở chế độ **Trích đoạn · không LLM**.
4. Mở **Đoạn tìm thấy** để so sánh kết quả tìm kiếm với context; bấm nguồn để xem phần được tô sáng.
5. Thêm TXT/MD/PDF có chữ của bạn, cập nhật chỉ mục rồi hỏi tiếp. Checkbox bên trái giới hạn các tài liệu được tìm kiếm.

Tải lại trang rồi vào **Lịch sử** để mở lượt hỏi đã lưu. Thêm hoặc xóa tài liệu làm chỉ mục cũ hết hạn; hệ thống yêu cầu lập lại trước khi nhận câu hỏi mới. Tải lại cùng nội dung file không tạo bản sao và không làm chỉ mục hết hạn.

## Hai lựa chọn độc lập

| Công đoạn | Chế độ chạy ngay | Chế độ dùng model |
| --- | --- | --- |
| Tìm đoạn liên quan | TF-IDF và cosine: so khớp từ/cụm từ | Sentence Transformers với multilingual E5: vector từ mạng neural |
| Tạo câu trả lời | Trích nguyên đoạn tìm được, có nguồn; không gọi LLM | Ollama local: tổng hợp từ context và trả citation ID |

Mặc định **TF-IDF + trích đoạn** giúp quan sát toàn bộ đường đi mà chưa tải model. Đây là baseline truy xuất và trích đoạn; muốn thử RAG có câu trả lời do LLM sinh, cấu hình Ollama theo [MODEL_SETUP.md](docs/MODEL_SETUP.md). Có thể dùng TF-IDF cùng Ollama hoặc E5 cùng chế độ trích đoạn để kiểm từng phần riêng.

**Điểm cần hiểu:** tìm thấy đoạn cùng chủ đề chưa đủ để biết câu hỏi có đáp án. Ví dụ kho có giờ mở cửa nhưng thiếu lịch Tết từng năm. Baseline vẫn có thể đưa đoạn giờ mở cửa cho câu hỏi về Tết. Kết quả đánh giá đã giữ nguyên lỗi này trong [EVALUATION.md](docs/EVALUATION.md).

## Code được chia ở đâu?

| Phần | Trách nhiệm |
| --- | --- |
| `backend/src/document_rag/api` | Nhận HTTP, kiểm schema, xác định phiên |
| `backend/src/document_rag/services` | Parse, chia đoạn, lập chỉ mục, retrieval và điều phối trả lời |
| `backend/src/document_rag/repositories` | Truy vấn và giao dịch SQLAlchemy, kiểm revision |
| `backend/src/document_rag/providers` | TF-IDF, adapter E5 và adapter Ollama |
| `backend/src/document_rag/domain` | Giao ước dữ liệu và lỗi nghiệp vụ |
| `backend/migrations` | Thay đổi schema bằng Alembic |
| `frontend/src` | Vue 3/TypeScript, API client, composable và component |
| `backend/data` | Tám tài liệu giả lập và bộ câu hỏi đánh giá |

Đọc [READING_GUIDE.md](docs/READING_GUIDE.md) trước, rồi xem [kiến trúc và hai luồng xử lý](docs/ARCHITECTURE.md). API được mô tả tại [API.md](docs/API.md); tài liệu gốc tại [SOURCES.md](docs/SOURCES.md).

## Kiểm tra và đánh giá

Trong thư mục `backend`, với venv đã kích hoạt:

```bash
python -m pytest
python -m ruff check src tests
python -m ruff format --check src tests
python -m pip check
```

Trong `frontend`:

```bash
npm test
npm run build
```

Tại thư mục repo 02:

```bash
backend/.venv/bin/python scripts/evaluate.py --split dev
backend/.venv/bin/python scripts/evaluate.py --split test
```

Đánh giá dùng database tạm, không sửa kho trong trình duyệt, không gọi model. Báo cáo được tạo ở `backend/runtime/evaluation-*.json`. Snapshot dependency Python đã kiểm nằm ở [requirements-verified-py39.txt](backend/requirements-verified-py39.txt); frontend dùng `package-lock.json`.

## Phạm vi bản local

Nhận TXT/Markdown UTF-8 và PDF có lớp chữ, tối đa **3 MiB/file**, **20 trang/PDF**. Mặc định mỗi phiên có tối đa **40 tài liệu**, **1.000 đoạn**, **400.000 ký tự**. PDF scan cần OCR; repo này chưa làm OCR. Cửa sổ xem nguồn hiển thị văn bản đã trích xuất, không giữ bố cục PDF gốc.

Dữ liệu nằm trong `backend/runtime/rag.sqlite3`. Cookie xác định một không gian làm việc ẩn danh; xóa cookie hoặc đổi giữa `localhost` và `127.0.0.1` có thể mở phiên khác. Đây chưa phải đăng nhập và phân quyền người dùng thật. Code có migration, transaction ngắn, chống request trùng, kiểm nguồn và revision; trước khi phục vụ người dùng thực tế vẫn cần bổ sung các phần được ghi trong [ARCHITECTURE.md](docs/ARCHITECTURE.md).
