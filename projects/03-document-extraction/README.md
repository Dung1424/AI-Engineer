# Repo 03 · Mây Documents — Đọc hóa đơn và hợp đồng

Một tài liệu thường đi qua ba việc khác nhau: **đọc được chữ**, **tìm các trường cần lấy**, rồi **kiểm chứng dữ liệu trước khi sử dụng**. Repo này tách ba việc đó thành các lớp riêng và cho bạn quan sát qua giao diện.

**Mở ứng dụng:** [Giao diện local](http://127.0.0.1:5177/) · [API và schema](http://127.0.0.1:8012/api/docs). Chỉ hoạt động khi server đang chạy.

## Bạn sẽ làm được gì?

Tải TXT/MD hoặc PDF có chữ, chọn loại hóa đơn/hợp đồng, xem văn bản nguồn cạnh các trường đã trích, bấm nguồn để tô sáng, sửa giá trị và đánh dấu từng trường đã đối chiếu. App kiểm định dạng ngày/tiền, trường bắt buộc, tổng tiền hóa đơn và thứ tự thời hạn hợp đồng. Sau khi lưu và xác nhận, bạn xuất bản JSON có giá trị gợi ý ban đầu, giá trị đã duyệt và nguồn.

Ảnh PNG/JPEG và trang PDF không trích được chữ đi qua adapter **PaddleOCR 3.x** khi được cài, chuẩn bị model và bật bằng cấu hình. Trạng thái kiểm chứng thực tế nằm ở [ENVIRONMENT.md](docs/ENVIRONMENT.md), cách bật ở [OCR_SETUP.md](docs/OCR_SETUP.md). App không giả vờ đọc được ảnh khi OCR chưa sẵn sàng.

## Cài một lần

Backend dùng Python 3.9–3.13; frontend cần Node từ 22.12. Mỗi repo có môi trường riêng.

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/03-document-extraction/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools
python -m pip install -e '.[dev]'
cp -n .env.example .env
document-intake init-db
```

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/03-document-extraction/frontend
npm ci
```

Giữ `ocr_enabled=false` để học phần đọc PDF/văn bản trước. Chưa cần model hoặc API key để dùng ba tài liệu mẫu.

## Chạy mỗi buổi học

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/03-document-extraction
python3 scripts/dev.py
```

Script áp dụng migration, mở API **8012** và Vue **5177**. **Ctrl+C** dừng các process do phiên này tạo. Cổng đang bận thì báo lỗi; script không tắt ứng dụng khác. Repo 01, repo 02 và trang học vẫn dùng các cổng riêng.

## Thử luồng đầu tiên trong 5 phút

1. Chọn **Một hóa đơn rõ ràng**. Có 9 trường, chưa trường nào tự đánh dấu đã duyệt.
2. Bấm **Trang 1** ở trường Số hóa đơn. Đoạn `MAY-2026-003` được tô sáng trong nguồn.
3. Đọc lại và đánh dấu **Đã đối chiếu** cho từng trường. Trường tùy chọn không có dữ liệu vẫn cần được xác nhận là để trống.
4. Chọn **Lưu đối chiếu**. Server tính lại kiểm tra; nếu không còn lỗi và tất cả trường đã được rà soát, chọn **Xác nhận**.
5. Chọn **Xuất JSON**, tải lại trang và mở **Lịch sử** để thấy các lần lưu trong SQLite.

Chọn **Hóa đơn sai lệch** để thấy `1.000.000 + 100.000` không bằng `1.200.000`. App chặn xác nhận cho đến khi bạn đối chiếu và sửa dữ liệu. Khi sửa tổng thành `1.100.000`, nguồn gốc vẫn giữ `1.200.000` và lịch sử ghi nhận thay đổi; app không sửa nguồn để làm nó khớp kết quả.

## Đây là loại hệ thống AI nào?

Đây là **document processing / information extraction**, khác repo 02 RAG. RAG trả lời một câu hỏi bằng nguồn liên quan; repo này chuyển tài liệu thành bộ trường có schema và quy trình duyệt.

| Công đoạn | Triển khai hiện tại | Điều cần phân biệt |
| --- | --- | --- |
| Đọc chữ có sẵn | pypdf cho PDF, UTF-8 cho TXT/MD | Không phải OCR |
| Đọc chữ trong ảnh | Adapter PaddleOCR CPU, tùy chọn | Model nhận dạng chữ, không tự hiểu ý nghĩa các trường |
| Trích trường | Baseline theo nhãn `Bên bán: ...`, `Ngày ký: ...` | Quy tắc xác định, không phải LLM hoặc model tự học |
| Chuẩn hóa và kiểm tra | Python, Decimal, ngày tháng, quy tắc chéo | Không dùng AI để cộng tiền |
| Xác nhận | Người dùng đối chiếu từng trường | Không phải chứng nhận thật giả hay tính pháp lý |

Baseline hỗ trợ các nhãn trong [templates.py](backend/src/document_intake/domain/templates.py). File có bố cục/nhãn khác có thể đọc được chữ nhưng thiếu trường; app để trống để bạn sửa. Chưa nhận dạng bảng hàng hóa, chữ viết tay, chữ ký, con dấu hoặc trích điều khoản tự do bằng LLM. Tài liệu nhiều cột có thể bị sai thứ tự đọc. Một dòng OCR tách nhãn và giá trị thành nhiều dòng cũng có thể cần nhập lại bằng tay.

## Các lớp và thứ tự đọc

| Phần | Trách nhiệm |
| --- | --- |
| `backend/src/document_intake/api` | HTTP, schema, giới hạn request và phiên |
| `backend/src/document_intake/services` | Điều phối upload, trích trường, lưu đối chiếu, xác nhận và xuất |
| `backend/src/document_intake/providers` | Process đọc PDF/ảnh và adapter PaddleOCR |
| `backend/src/document_intake/domain` | Schema, template, chuẩn hóa và quy tắc kiểm tra độc lập DB |
| `backend/src/document_intake/repositories` | SQLAlchemy, owner scope, transaction, revision và lịch sử |
| `backend/migrations` | Alembic schema version |
| `frontend/src/services` | HTTP client và xử lý offset nguồn Unicode |
| `frontend/src/composables` | Trạng thái tài liệu, bản nháp, lưu, xử lý lỗi/xung đột |
| `frontend/src/components` | Kho tài liệu, nguồn, trường, kiểm tra, lịch sử và upload |

Bắt đầu từ [READING_GUIDE.md](docs/READING_GUIDE.md), rồi đọc [ARCHITECTURE.md](docs/ARCHITECTURE.md) và [API.md](docs/API.md). Bài tập tự sửa nằm trong hướng dẫn đọc code.

## Kiểm tra khi sửa

Trong `backend`, kích hoạt `.venv` rồi chạy:

```bash
python -m pytest -q
python -m ruff check src tests migrations
python -m ruff format --check src tests migrations
python -m pip check
```

Trong `frontend`:

```bash
npm test
npm run build
```

Đánh giá các tình huống trích trường độc lập giao diện:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/03-document-extraction
backend/.venv/bin/python scripts/evaluate.py
```

Xem cách diễn giải kết quả ở [EVALUATION.md](docs/EVALUATION.md). Bộ test có parser PDF thật, upload qua API, bằng chứng, giao dịch đồng thời và UI. Kiểm thử adapter bằng dữ liệu đầu ra giả lập không thay thế đánh giá model OCR thật.

## Dữ liệu được lưu ở đâu?

`backend/runtime/intake.sqlite3` lưu file gốc, trang văn bản, các trường, revision và lịch sử. Upload cùng bytes và cùng loại tài liệu trong một phiên trả bản đã có, kể cả khi đã được sửa/duyệt; không làm mất bản đối chiếu.

Cookie HttpOnly xác định một kho ẩn danh, không phải tài khoản. Giữ cùng hostname khi dùng. Xóa cookie/đổi origin có thể mở kho khác; chưa có màn hình khôi phục phiên đã mất cookie. Dùng chức năng xóa trong app sẽ xóa tài liệu, file gốc và lịch sử liên quan, không có thùng rác. Các bản JSON đã tải về không bị xóa theo.

Giới hạn local: **4 MiB/file, 10 trang/PDF, 150.000 ký tự/tài liệu, 50.000 ký tự/trang, 12 triệu điểm ảnh/ảnh, 40 tài liệu/phiên và 100 revision/tài liệu**. Parser tối đa 2 tác vụ đồng thời trong một process API, timeout mặc định 90 giây. Process riêng và giới hạn parser chưa phải sandbox có trần RAM cứng.

Repo sử dụng nguyên tắc chia lớp, migration, kiểm schema, giao dịch ngắn, chống upload trùng và optimistic concurrency. Để phục vụ người dùng thực cần bổ sung xác thực/quyền, lưu trữ và thời hạn dữ liệu, worker queue, giới hạn tài nguyên và đánh giá tài liệu đại diện. Chưa thêm Docker hoặc hạ tầng theo phạm vi đã chốt.
