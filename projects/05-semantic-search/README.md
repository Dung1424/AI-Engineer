# Repo 05 — Tìm kiếm văn bản và ảnh

**Mục tiêu:** nhập một câu để tìm ghi chú có ý nghĩa gần nhất; mô tả bằng tiếng Anh để tìm ảnh; hoặc chọn một ảnh để tìm ảnh tương tự. Có giao diện Vue, API FastAPI, SQLite, model chạy thật trên máy và hướng dẫn đọc từng lớp.

Ví dụ: câu **“Mua rồi có trả lại được không?”** tìm chính sách đổi trả dù không lặp đúng câu chữ trong ghi chú. Kết quả mở được nội dung gốc và đoạn khớp nhất để đối chiếu.

## 1. Học được gì từ repo này?

| Bạn thực hiện | Điều cần hiểu |
| --- | --- |
| Thêm một ghi chú | Dữ liệu gốc khác với vector dùng để tìm |
| Tạo chỉ mục | Chia đoạn, mã hóa, chuẩn hóa và lưu embedding |
| Gõ câu tìm | Query phải dùng đúng không gian vector của dữ liệu |
| Xem thứ hạng | Cosine, top-k, ngưỡng và gộp nhiều đoạn về một tài liệu |
| Thêm/xóa dữ liệu | Revision giúp phát hiện chỉ mục cũ |
| Mở kết quả | Truy xuất có thể nhầm; cần kiểm chứng nguồn và đánh giá bằng dữ liệu thật |

Đọc [Bản chất embedding và tìm kiếm](docs/LEARNING_GUIDE.md) trước khi đi sâu vào code. Nếu đã hiểu ý tưởng, đọc [Kiến trúc](docs/ARCHITECTURE.md), rồi theo [Thứ tự đọc code](docs/CODE_WALKTHROUGH.md).

## 2. Chạy trên máy

Đã kiểm ngày **09/12/2026** trên macOS arm64, Python **3.9.6**, Node **26.0.0**, CPU. Node cần từ **22.12**. Mỗi repo có `.venv`, database và cổng riêng.

### Bước A — Backend và model

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/05-semantic-search/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements-lock.txt
python -m pip install -e '.[dev]' --no-deps
semantic-search prepare-models
```

Hai bộ model chiếm khoảng **1 GiB**. Chỉ lệnh chuẩn bị model cần tải mạng; lúc tìm kiếm, nội dung chạy local. Có thể chỉ tải văn bản trước bằng `semantic-search prepare-models --kind text`. Xem [Cách tải, xác minh và khắc phục lỗi model](docs/MODEL_SETUP.md).

`requirements-lock.txt` ghi môi trường đã kiểm trên Python 3.9/macOS arm64. Nếu dùng Python/OS khác, tạo môi trường riêng rồi cài `python -m pip install -e '.[dev]'`; kiểm thử lại trước khi coi đó là môi trường đã xác nhận.

### Bước B — Frontend

```bash
cd ../frontend
npm ci
```

### Bước C — Mở ứng dụng

```bash
cd ..
python3 scripts/dev.py
```

- Giao diện: **http://127.0.0.1:5179/**
- API: **http://127.0.0.1:8014/api/docs**
- Dừng: `Ctrl+C` trong terminal chạy script.

Script áp dụng migration trước khi chạy. Nếu cổng bận, script báo lỗi và không tắt ứng dụng khác. Chọn cổng khác khi cần:

```bash
python3 scripts/dev.py --api-port 8114 --web-port 5279
```

## 3. Thử một vòng trong 5 phút

1. Bấm **Thêm bộ dữ liệu mẫu** ở thư viện. Có 8 ghi chú tự viết và 4 ảnh; trong đó một ảnh hoa là phiên bản làm mờ của ảnh gốc để thử tìm ảnh tương tự. [Nguồn ảnh](docs/DATA_SOURCES.md).
2. Ở **Tìm văn bản**, bấm **Tạo chỉ mục**. Model chia văn bản theo giới hạn token, tạo vector và lưu chỉ mục.
3. Nhập **Mua rồi có trả lại được không?**, bấm **Tìm kiếm**. Mở kết quả để đọc đoạn khớp và toàn bộ ghi chú.
4. Chọn **Mô tả → ảnh**, tạo chỉ mục ảnh, rồi tìm `a pink flower in a garden` hoặc `a portrait of a female astronaut in an orange spacesuit`.
5. Mở ảnh hoa, bấm **Tìm ảnh tương tự**, rồi tìm. Ảnh nguồn được loại khỏi danh sách kết quả.
6. Thêm ghi chú mới. Chỉ mục văn bản chuyển sang **Cần tạo chỉ mục**; tìm kiếm được mở lại sau khi tạo chỉ mục mới. Chỉ mục ảnh vẫn dùng được.
7. Mở **Xem một lượt tìm đi qua đâu** để xem số vector, số chiều, phiên bản và cách xếp hạng của chính lượt tìm đó.

Ngưỡng mặc định **−1** cho xem toàn bộ ứng viên trước khi lấy top-k. Tăng ngưỡng để học tác dụng của bộ lọc; không dùng một ngưỡng chung cho mọi model hay loại truy vấn.

## 4. Công nghệ và dữ liệu

| Phần | Triển khai |
| --- | --- |
| Văn bản | Sentence Transformers 3.4.1, multilingual MiniLM L12 v2, 384 chiều |
| Ảnh và mô tả ảnh | OpenCLIP 2.32.0, ViT-B/32 OpenAI, QuickGELU, 512 chiều |
| Tìm kiếm | NumPy, cosine trên vector L2; duyệt chính xác toàn bộ ứng viên |
| Backend | FastAPI → service → provider/repository; Pydantic, SQLAlchemy, Alembic |
| Frontend | Vue 3, TypeScript, Vite; API client và composable tách riêng |
| Lưu trữ | SQLite: tài nguyên, ảnh đã làm sạch, vector, revision và model fingerprint |

Văn bản tiếng Việt đã được thử thực tế. Mô tả tìm ảnh dùng **tiếng Anh**; không có bước tự dịch ngầm. Hai không gian vector được tách riêng. Caption/tên ảnh dùng để hiển thị, không tham gia embedding ảnh.

## 5. Kiểm tra

Từ thư mục repo:

```bash
backend/.venv/bin/pytest backend/tests -q
backend/.venv/bin/ruff check backend scripts
backend/.venv/bin/ruff format --check backend scripts
cd frontend
npm test
npm run build
```

Chạy đánh giá model thật từ thư mục repo, sau khi tải đủ model:

```bash
backend/.venv/bin/python scripts/evaluate.py
```

Kiểm thêm phần cuối văn bản dài bằng `backend/.venv/bin/python scripts/check_chunking.py` (đã chạy thật: 8 đoạn, giữ được marker cuối).

Lệnh đánh giá dùng database tạm riêng, không sửa thư viện đang mở. Báo cáo nằm ở `backend/runtime/evaluation_report.json`. Lệnh trả mã **1 nếu có ca sai**, kể cả khi luồng kỹ thuật vẫn hoạt động đúng. Lần kiểm đầu đạt **9/10 top-1** trên bộ mẫu rất nhỏ; câu về thời gian giao hàng xếp nhầm sang đổi trả. Đọc [Đánh giá và giới hạn](docs/EVALUATION.md) để hiểu kết quả này.

## 6. Giới hạn của bản local

Nhận tối đa **40 văn bản**, mỗi văn bản 4.000 ký tự; **24 ảnh**, mỗi ảnh 5 MiB / 20 MP; tối đa **256 đoạn văn bản** khi lập chỉ mục. Ảnh JPEG/PNG/WebP tĩnh được chuyển thành JPEG tối đa cạnh 1.280px, bỏ metadata. Chỉ lưu ảnh đã chuyển đổi để hiển thị và mã hóa nhất quán.

Tìm kiếm duyệt toàn bộ vector, phù hợp bộ dữ liệu nhỏ ở repo này. Một process model xử lý một yêu cầu tại một thời điểm, giới hạn thời gian mặc định 120 giây; mỗi lượt nạp rồi giải phóng model nên có độ trễ khởi động. Chỉ chạy một API worker local.

Phiên dùng cookie ẩn danh, chưa có tài khoản hay cơ chế đăng nhập production. Mất cookie hoặc đổi `127.0.0.1` sang `localhost` sẽ mở thư viện phiên khác. Chưa có PDF/OCR, tìm đối tượng trong ảnh, nhận diện danh tính, RAG sinh câu trả lời hoặc đánh giá trên dữ liệu nghiệp vụ lớn. Các điểm đó là phạm vi mở rộng, không phải tính năng đã kiểm.
