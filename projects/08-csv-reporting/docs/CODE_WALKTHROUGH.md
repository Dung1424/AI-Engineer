# Đọc code repo 08 theo một yêu cầu

Đọc [nền tảng](LEARNING_GUIDE.md) trước. Mỗi vòng dưới đây có đầu vào, quy tắc và dữ liệu cuối cùng; không cần mở tất cả file cùng lúc.

## 1. Khởi động và ghép các lớp

`scripts/dev.py` kiểm cổng, nạp biến môi trường `backend/.env`, cấu hình cache Go trong runtime, build `cmd/server`, đợi health rồi mở Vite. `cmd/server/main.go` bind loopback, tạo Store, adapter Cloudflare Workers AI, Worker, Workspace và HTTP server. Tắt server sẽ đóng worker trước database theo thứ tự defer.

Mở [điểm khởi động](../backend/cmd/server/main.go) và [schema](../backend/internal/repository/schema.sql). `repository.Open()` bật foreign keys, một connection, transaction tạo schema v1. Khác Python, các package Go cùng module được compiler kiểm; `go.mod`/`go.sum` là dependency và checksum, không cần venv.

## 2. Upload CSV / Excel (.xlsx) và chuẩn hóa NFC

`UploadDialog.vue` chọn nhiều file `.xlsx`/`.csv`/`.tsv`, tiêu đề và dấu phân cách → `services/api.ts:upload()` gửi FormData → route `POST /api/datasets/upload` → `Workspace.ImportFiles()` → `ingest.Combine()` → `ingest.ParseFile()` (`csv.go` hoặc `xlsx.go`) → `Store.PutDataset()` → `Workspace.AutoReport()`.

Trong [parser CSV](../backend/internal/ingest/csv.go) và [parser Excel](../backend/internal/ingest/xlsx.go), toàn bộ header và giá trị ô được đi qua [chuẩn hóa Unicode NFC](../backend/internal/domain/nfc.go) để văn bản tiếng Việt từ macOS (NFD) và Windows (NFC) luôn khớp khi gom nhóm/ghép bảng. `ProfileRows()` tự lập hồ sơ cột số, ngày, ngoại lai IQR và cột văn bản tự do (`free_text`).

## 2b. AI phân loại cột văn bản tự do theo lô (Batch Enrichment)

Khi bảng có cột văn bản tự do (`free_text: true`), người dùng bấm **AI phân loại nhóm** → `POST /api/datasets/{id}/enrich` → `Workspace.EnrichColumn()`. Hệ thống lọc bỏ ô trống/ngắn (`isEnrichCandidate`), khử trùng lặp, tra cứu bảng SQLite `ai_text_cache` trước, rồi gửi các văn bản chưa có trong cache theo từng lô 25 mục lên `Cloudflare.ClassifyTexts()`. Nhãn trả về được ghi thành cột `<cột>_ai_group` và Go tự chạy ngay thống kê tỷ trọng tổng đúng `100,0%` (`roundSharesTo100`).

## 3. Chạy một query

`useReports.analyze()` chụp bản sao query, gửi POST analysis. Service đọc source owner-scoped, gọi [analytics](../backend/internal/analytics/analyze.go), rồi lưu snapshot. Domain không biết SQL hay HTTP.

Trong `Analyze()`, đọc theo thứ tự: kiểm query → kiểm cột lọc số → vòng row lọc → phân loại thiếu/sai → accumulator → sắp nhóm → format số → facts. Accumulator giữ sum/min/max/count và record IDs. `value('mean')` chia tổng chính xác cho số dòng, chưa làm tròn sớm.

Xem [domain](../backend/internal/domain/models.go): `Number()` có grammar giới hạn; `Format()` trả exact/display/rounded; `CheckSelection()` chỉ nhận fact IDs hợp lệ. Một `big.Rat` có thể thay đổi khi gọi Add/Quo, vì vậy dùng bản sao hoặc biến nhận riêng để tránh làm hỏng accumulator.

Snapshot cũ không sửa khi form đổi. `queryChanged` trong composable so cấu hình hiện nhập với `analysis.query`; component kết quả luôn lấy metric/group từ analysis. Đây là chỗ nên kiểm khi thấy nhãn và số không thuộc cùng một phép tính.

## 4. Mở dòng nguồn

Click group → `showEvidence('group', id)` → GET evidence. Handler tìm analysis thuộc owner, lấy các record của nhóm trong snapshot rồi đọc row từ source dataset. Bảng trả tối đa 50 dòng/trang, kèm hash và dòng vật lý. Phạm vi used/excluded/filtered cũng được suy từ snapshot, không chạy lại một query form đang sửa.

## 5. Tạo nhận xét

`createNote()` tạo request ID, POST provider (`cloudflare` hoặc `template`) → `Worker.Start()` kiểm replay/readiness → `ReserveNote()` lưu queued → worker claim. Cloudflare AI dùng [adapter](../backend/internal/provider/cloudflare.go) để dịch câu hỏi tiếng Việt (`PlanQuery`) và sinh Báo cáo điều hành gắn `fact_id` (`WriteBrief`).

Sau chọn, worker gọi validator rồi Finish. Bị lỗi thì note failed, không ghi lựa chọn và không sửa analysis. UI resolve IDs về facts của analysis để hiện câu. Không lấy một câu free-text từ model rồi coi đó là kết quả đã xác minh.

`pending` chỉ tồn tại trong bộ nhớ trang để retry khi chưa biết ACK. Sau ACK, lỗi GET chỉ cần đọc lại trạng thái. Refresh/đóng tab làm mất pending key; DB vẫn giữ note nhưng không có hàng đợi client bền. Xem lịch sử note trước khi chủ động tạo lần mới.

## 6. Review và export

Chọn nhận xét ready → note ID/revision được giữ trong `reviewBase` → PUT review → transaction so revision và tăng khi lưu. Lỗi 409 giữ ghi chú trên UI. Khi có note mới từ poll, bản nháp vẫn thuộc ID đang sửa.

Export JSON chứa snapshot và notes. Export CSV chỉ chứa nhóm, metric, exact/display và số dòng; nhãn được `SafeCell()` bảo vệ formula, không sửa dataset gốc. Một file báo cáo có số đúng chưa xác nhận query đúng nghiệp vụ; review là bước con người ghi nhận phạm vi đã kiểm.

## 7. Đọc kiểm thử

| Vị trí | Điều kiện được kiểm |
| --- | --- |
| `internal/ingest/csv_test.go` | BOM, delimiter, quoted newline, dòng nguồn, CSV sai và giới hạn |
| `internal/analytics/analyze_test.go` | Thập phân, trung bình có trọng số, loại dòng, số âm, filter và quá 50 nhóm |
| `internal/service/worker_test.go` | Nhiều request cùng key, active guard, replay khi model mất, output sai và startup interrupted |
| `internal/httpapi/server_test.go` | SQLite/HTTP thật: upload, snapshot, evidence, owner scope, review CAS, export và cascade |
| `internal/provider/cloudflare_test.go` | HTTP giả: NL-to-Query, Executive Brief lọc bỏ fact ID bịa, đọc response dạng object |
| `frontend/src/composables/useReports.test.ts` | Form độc lập snapshot, retry/poll, giữ bản nháp và chọn note cũ |

Bài tự làm: chạy filter completed, mở nhóm Sách, chỉ ra những record đóng góp và tìm đúng hàm định dạng exact. Sau đó giải thích vì sao thay Ollama bằng provider khác không được làm đổi số liệu đã tính.
