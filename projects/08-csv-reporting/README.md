# Repo 08 — Mây Reports: Phân tích CSV và báo cáo có nguồn

Bạn tải CSV, kiểm chất lượng cột, chọn bộ lọc/phép tính rồi mở từng dòng tạo nên kết quả. Backend **Go**, SQLite và giao diện Vue 3/TypeScript; chạy local, chưa cần Docker hoặc hạ tầng.

**Thứ tự học:** [Nền tảng và bài thực hành](docs/LEARNING_GUIDE.md) → [Kiến trúc](docs/ARCHITECTURE.md) → [Đọc code](docs/CODE_WALKTHROUGH.md) → [Đánh giá](docs/EVALUATION.md).

## Vai trò của Go và AI

**Go chịu trách nhiệm toàn bộ việc đọc, kiểm tra, lọc, nhóm và tính số.** Phép tính dùng `math/big.Rat`: `0.1 + 0.2` được lưu chính xác thành `3/10`; số hiển thị có tối đa 6 chữ số thập phân. Không chuyển ô sai số thành 0.

Go dựng các câu kết quả có mã `fact_id`, gắn snapshot và dòng nguồn. Mẫu xác định chọn tối đa 4 fact đầu. Adapter **Ollama tùy chọn chỉ chọn 1–4 fact ID đã có** để làm nổi bật; backend kiểm ID tồn tại/không trùng rồi dùng câu do Go dựng. Model không nhận toàn bộ CSV, không sinh SQL/code, không tự tính số hoặc viết kết luận mới.

Đây là bài thực hành về AI có phạm vi rõ và kết quả kiểm được. Chưa có agent tự phân tích câu hỏi tự do, chưa dùng Eino; có thể bổ sung khi cần điều phối nhiều tool. Model chỉ chọn fact cũng có thể bỏ sót điều quan trọng, nên người dùng vẫn cần kiểm phạm vi, dữ liệu và ý nghĩa số.

**Đã chạy thật:** Go, SQLite, phân tích số, nhận xét mẫu, export và Vue. **Ollama:** service/model chưa sẵn sàng trong lần kiểm; adapter đã kiểm bằng HTTP giả lập, chưa inference LLM thật. Xem [thiết lập model](docs/MODEL_SETUP.md).

## Chạy trên máy

Cần **Go >=1.26**, Node >=22.12, npm và Python 3 để dùng script điều phối. Python chỉ chạy script, không làm backend phân tích. Môi trường đã kiểm: macOS Apple Silicon, Go 1.27.2, Node 26.0.0.

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/08-csv-reporting
go version
node --version
npm --prefix frontend ci
python3 scripts/dev.py
```

Lần đầu Go cần mạng để tải dependency theo `go.mod`/`go.sum`; giữ kiểm checksum module. Script đặt GOPATH/GOCACHE/GOMODCACHE trong `backend/runtime`, build binary rồi chạy API **8017**, Vue **5182**. Schema version 1 được khởi tạo trong transaction khi mở DB. Không cần activate venv Python.

Mở **http://127.0.0.1:5182/**. Danh sách API: **http://127.0.0.1:8017/api**. Nhấn Ctrl+C để dừng hai server. Script không tự tắt process chiếm cổng. Có thể đổi cổng:

```bash
python3 scripts/dev.py --api-port 8027 --web-port 5192
```

## Dùng thử theo một vòng rõ ràng

1. Chọn **Doanh số 24 đơn hư cấu**, đọc hồ sơ cột. Ngày/mã đơn vẫn là văn bản; “khác dạng số” không có nghĩa cột văn bản bị lỗi.
2. Mở **Phân tích & báo cáo**: tính tổng `amount`, nhóm `category`, không lọc. Tổng là **3.730.000**.
3. Bấm nhóm **Khóa học**: có 6 dòng, tổng **2.390.000**. Đối chiếu bảng nguồn.
4. Thêm điều kiện `status` bằng `completed`, chạy lại. Đây là phạm vi khác, tạo snapshot riêng; không gọi tổng toàn bảng là doanh thu đã hoàn tất.
5. Tạo nhận xét bằng mẫu xác định; xem câu và dòng nguồn, ghi chú đối chiếu, xuất CSV/JSON.
6. Thử **CSV có ô thiếu và sai số**: mặc định dừng với 1 ô thiếu/2 ô sai số ở `amount`. Chọn loại dòng có ghi nhận rồi chạy lại: dùng 5/8 dòng, tổng **150,15**.
7. Lọc mẫu lỗi theo `channel=Website` AND `category=Sách`: hai dòng `0.1`, `0.2`, tổng **0,3**. Mở snapshot trước để thấy nó vẫn giữ tổng 150,15 và cấu hình riêng.

## Chức năng và giới hạn

| Phần | Hành vi hiện tại |
| --- | --- |
| CSV | UTF-8, có header; dấu phẩy/chấm phẩy/tab chọn rõ; BOM và ô có ngoặc kép/xuống dòng được parser xử lý |
| Dung lượng | Tối đa 2 MiB, 5.000 dòng dữ liệu, 2–30 cột, 2.000 ký tự/ô; vượt thì từ chối, không cắt ngầm |
| Số | Dấu chấm thập phân; tối đa 16 chữ số phần nguyên, 6 phần lẻ; không dấu hàng nghìn, số mũ, NaN/Infinity hoặc ký hiệu đơn vị |
| Tổng hợp | Đếm dòng, tổng, trung bình, min, max; một cột giá trị, một cột nhóm hoặc toàn bộ |
| Bộ lọc | Tối đa 3 điều kiện AND; bằng văn bản, chứa không phân biệt hoa, số ≥/≤ |
| Lọc số | Yêu cầu toàn cột lọc có số hợp lệ, không ô trống; không để thứ tự filter che ô lỗi |
| Ô giá trị sai | Dừng, hoặc loại dòng có ghi nhận; chỉ xét các dòng khớp lọc |
| Nhóm | Tối đa 50, sắp giảm dần theo kết quả; không âm thầm lấy top 50 |
| Lưu trữ | 20 CSV/phiên, 30 cấu hình/CSV, 20 lần nhận xét/phân tích; dữ liệu trong SQLite |
| Nhận xét nền | Một worker, tối đa 8 queued/running toàn ứng dụng, một active/phân tích |

Đếm dòng bao gồm ô trống; không đồng nghĩa đếm giá trị khác rỗng. Cột nhóm trống thành nhóm riêng. Bằng văn bản có phân biệt hoa; cả hai phía được trim khoảng trắng. Không tự tính `amount × quantity`, join nhiều file, quy đổi tiền, phân tích ngày, kiểm trùng đơn hoặc dự đoán nguyên nhân.

CSV nguồn được parse thành snapshot bất biến gồm cột/cell và vị trí dòng. Header được trim, parser chuẩn hóa newline theo `encoding/csv`; file byte gốc không lưu riêng. Hash tính từ byte upload và dấu phân cách. Cùng byte/delimiter trong một phiên trả bộ dữ liệu đã có, không đổi tên hoặc reset lịch sử.

JSON xuất giữ số chính xác, query, hash, dòng đóng góp và lịch sử nhận xét. CSV xuất là bảng tổng hợp, không phải file gốc: nhãn có nguy cơ thành công thức được thêm dấu nháy đơn. Không chạy công thức Excel trong app.

## Kiểm tra lại

```bash
python3 scripts/check.py
npm --prefix frontend test
npm --prefix frontend run build
python3 scripts/evaluate.py
```

`check.py` chạy Go test với race detector, `go vet`, `go mod verify`; test dùng SQLite thật, provider HTTP giả có kiểm lỗi. `evaluate.py` cần server đang chạy; mở phiên kiểm riêng, đối chiếu API Go/SQLite với Python Decimal rồi lưu `backend/runtime/evaluation-report.json`. Không dùng kết quả giả lập để khẳng định model đã chạy thật.

## Tài liệu

| File | Nội dung |
| --- | --- |
| [LEARNING_GUIDE](docs/LEARNING_GUIDE.md) | CSV, schema, lọc/nhóm, số thập phân, nguồn và bài tập |
| [ARCHITECTURE](docs/ARCHITECTURE.md) | Các lớp Go, DB, worker, snapshot, retry và giới hạn local |
| [CODE_WALKTHROUGH](docs/CODE_WALKTHROUGH.md) | Lần theo từng thao tác tới hàm xử lý |
| [API](docs/API.md) | Endpoint, payload, trạng thái và lỗi |
| [MODEL_SETUP](docs/MODEL_SETUP.md) | Cấu hình Ollama, phạm vi kiểm và cách chạy riêng |
| [EVALUATION](docs/EVALUATION.md) | Kết quả đối chiếu thật và những gì chưa đo |
| [DATA_SOURCES](docs/DATA_SOURCES.md) | Nguồn dữ liệu, parser, quyền riêng tư |

Kiến trúc chia trách nhiệm và có transaction/idempotency/CAS; bản local chưa phải dịch vụ public: cookie ẩn danh, DB chưa mã hóa, chưa có tài khoản, quyền nhóm hoặc lịch xóa tự động. Không chạy nhiều API process trên cùng DB. Không đưa runtime, binary, database hay node_modules lên Git.
