# Kiến trúc repo 08

Backend là một ứng dụng Go chia package theo trách nhiệm, dùng `net/http`, `database/sql` và driver SQLite thuần Go. Vue gọi `/api` qua Vite proxy; không gọi model trực tiếp. Phân tích CSV nhỏ chạy đồng bộ; chọn fact cho nhận xét chạy nền.

## Các lớp và chiều phụ thuộc

| Package | Trách nhiệm |
| --- | --- |
| `cmd/server` | Ghép dependency, bind loopback, cấu hình HTTP, graceful shutdown |
| `internal/httpapi` | Route (`/api/datasets/{id}/ask`, `/api/datasets/{id}/enrich`, `/api/analyses/{id}/export?format=docx|markdown|csv|json`), `docx.go` xuất Word A4 chuẩn quản trị, `local-workspace`, kiểm Origin/Host và body limit |
| `internal/service` | Điều phối import nhiều file (`ImportFiles`), `AutoReport` (tự chạy tối đa 3 góc nhìn + tự viết Brief), Batch AI Enrichment (`EnrichColumn`), NL-to-Query (`Ask`) và worker nền |
| `internal/ingest` | Parse CSV (`csv.go`) & Excel `.xlsx` thuần Go (`xlsx.go`), `Combine` (tự Union gộp kỳ / Left Join ghép bảng), nhận diện cột ngày, dòng trùng lặp, ngoại lai IQR và cột văn bản tự do (`free_text`) |
| `internal/analytics` | Validate query, lọc số/ngày/chữ NFC, nhóm theo tháng tăng dần (`YYYY-MM`), tính chính xác bằng `big.Rat` và làm tròn tỷ trọng `100,0%` (`roundSharesTo100`) |
| `internal/domain` | Model dữ liệu, chuẩn hóa Unicode NFC (`nfc.go`), grammar số, parser ngày, kiểm chứng `ExecutiveBrief` & `fact_id` chống bịa |
| `internal/provider` | Adapter Cloudflare Workers AI (`ClassifyTexts`, `PlanQuery`, `WriteBrief`), retry JSON và đọc response an toàn |
| `internal/repository` | SQL, transaction, snapshot, job idempotency, review CAS và cache nhãn AI (`ai_text_cache`) |

Domain/analytics không đọc cookie, không ghi DB, không gọi model. Service nhận repository/provider qua dependency; worker chỉ biết interface `Selector`. HTTP không tự cộng các ô CSV. Hiện dùng `*repository.Store` cụ thể cho phần lưu, không dựng thêm nhiều interface chỉ để bọc lại từng hàm.

```mermaid
flowchart TD
    A["Vue"] --> B["HTTP API và phiên"]
    B --> C["Workspace Service"]
    C --> D["Ingest: parse và profile"]
    C --> E["Analytics: filter, nhóm, tính"]
    D --> F["Repository"]
    E --> F
    F --> G[("SQLite")]
    B --> H["Worker: chọn fact cho nhận xét"]
    H --> I{"Provider"}
    I --> J["Mẫu xác định"]
    I --> K["Cloudflare Workers AI (Llama 3.1)"]
    J --> L["Kiểm ExecutiveBrief & fact_id"]
    K --> L
    L --> F
```

## Luồng import và phân tích

**Import:** giới hạn body → parser UTF-8/delimiter/header/row shape → giữ cell và vị trí bản ghi → tính hồ sơ cột → hash byte upload + delimiter → transaction lưu dataset theo owner. Unique owner/hash trả bản cũ khi trùng. Không giữ raw upload riêng; cell là giá trị sau CSV parsing, header trim và newline theo parser.

**Phân tích:** đọc dataset trong phiên → chuẩn hóa query (filters nil thành mảng rỗng) → kiểm cột/phép tính/filter → lọc dòng → kiểm cột giá trị → dừng hoặc loại có ghi nhận → nhóm và tính → tạo facts → transaction lưu analysis. Query và dữ liệu không đổi trong lúc tính vì dataset bất biến. Phép tính không chạy trong transaction DB.

Một snapshot chứa query, dataset hash, engine `exact-rational-v1`, tổng, nhóm, các record ID được dùng/bị loại và facts. Key chống trùng gồm dataset ID, engine version và JSON query; đổi thứ tự filter có thể tạo snapshot riêng dù biểu thức AND tương đương. Không tuyên bố đã chuẩn hóa ngữ nghĩa mọi query.

Tổng và trung bình toàn bộ được tính từ các dòng được dùng, không cộng min/max nhóm hoặc lấy trung bình các trung bình nhóm. Nhóm có cùng giá trị sắp theo key để kết quả ổn định. Nếu vượt 50 nhóm, từ chối toàn bộ thay vì cắt mất nhóm.

## Database

Ba bảng nghiệp vụ, thêm một bảng phiên bản schema:

```mermaid
erDiagram
    datasets ||--o{ analyses : snapshots
    analyses ||--o{ notes : selections
```

| Bảng | Dữ liệu và ràng buộc |
| --- | --- |
| `datasets` | Owner hash, raw-content/delimiter hash, title, row_count, JSON cột/row/profile; unique owner/hash |
| `analyses` | FK dataset, query_hash, snapshot JSON, created_at; unique dataset/query_hash |
| `notes` | FK analysis, request_id, provider, status, JSON báo cáo điều hành & review CAS; partial unique một active/phân tích |
| `ai_text_cache` | Cache nhãn phân loại văn bản tự do theo `(model, column, hints, text)` để chạy lại không tốn token AI |
| `schema_versions` | Schema version 1, kiểm khi mở DB |

Foreign keys và busy timeout bật trên một connection; `SetMaxOpenConns(1)` tuần tự hóa transaction ở bản local. Các kiểm tra tồn tại/quota/dedup rồi insert nằm cùng transaction. Xóa dataset cascade analyses/notes, nhưng từ chối nếu có note active. JSON payload giữ snapshot có cấu trúc, không phải mô hình truy vấn phân tích lớn bằng SQL.

`schema.sql` được embed và áp dụng trong transaction; startup từ chối version chưa hỗ trợ. Hiện mới có schema khởi đầu v1, chưa có chuỗi migration nâng cấp/downgrade. Khi đổi schema thật cần thêm migration tuần tự, không chỉ sửa CREATE TABLE rồi coi DB cũ đã cập nhật.

## Nhận xét nền, retry và shutdown

POST note kiểm `request_id`/provider, owner và replay trước readiness. Cùng key/provider trả cùng note, kể cả model sau đó unavailable. Cùng key khác provider trả 409. Transaction reserve note queued, kiểm quota và một active/phân tích; worker goroutine claim running rồi xử lý ngoài transaction.

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running: worker claim
    running --> ready: chọn và kiểm fact thành công
    running --> failed: timeout hoặc output sai
    queued --> interrupted: server dừng hoặc restart
    running --> interrupted: server dừng hoặc restart
```

Một worker, channel tối đa 8; DB giới hạn 8 queued/running toàn app. Trạng thái lưu bền nhưng channel **không phải durable queue**. Startup đánh dấu tác vụ dở là interrupted, không tự resume. Deadline job 90 giây, HTTP Ollama 75 giây; dừng server cancel context, đợi worker và đánh dấu phần còn dở. Không chạy nhiều API process trên cùng DB.

Model chỉ trả ID của fact thuộc snapshot. Backend kiểm số lượng 1–4, không trùng, không ID lạ; Ollama kiểm thêm JSON hoàn chỉnh, không trường dư và digest model trước/sau. Không chấp nhận nội dung narrative do model viết. Nhận xét lưu engine/fingerprint, selected IDs và review riêng, không thay số liệu analysis.

Review cần revision của đúng note; cập nhật tăng revision, bản cũ trả 409. Có thể mở/review một note ready lịch sử vì nó vẫn gắn source snapshot bất biến. Chưa lưu audit mọi lần sửa review. Frontend giữ note đang sửa nếu poll có note mới, tránh hiện nội dung mới nhưng lưu vào ID cũ.

## Trình duyệt và provenance

Form query là bản sao, không sửa trực tiếp snapshot. Khi đổi form, UI báo kết quả bên dưới vẫn thuộc cấu hình cũ và khóa tạo nhận xét từ form chưa chạy. Bảng nguồn phân trang 50 dòng; evidence lấy record IDs từ snapshot rồi mở row của dataset gốc trong cùng phiên.

Notes được poll mỗi giây chỉ khi queued/running. Sequence token bỏ response cũ khi đổi analysis; poll lỗi không tự kết luận job thất bại. Mất ACK giữ request ID để retry, còn ACK đã nhận mà GET lỗi thì không gửi lại POST. Bản nháp review được giữ khi CAS lỗi.

Cookie ngẫu nhiên HttpOnly/SameSite Strict, hash owner lưu DB; đọc/ghi/evidence/export đều kiểm owner. Host/origin giới hạn local, body có trần, no-store, nosniff; log metadata không ghi CSV/cookie. Export CSV thêm nháy đơn vào nhãn có dấu hiệu formula; JSON giữ nhãn gốc. Đây là giảm nguy cơ mở CSV trong bảng tính, không phải đảm bảo an toàn mọi client hoặc thực thi formula.

Giới hạn bản học local: dùng cố định `local-workspace` (chưa có tài khoản/RBAC), DB SQLite 1 connection/worker tối đa 5.000 dòng/bảng, và chưa nạp mẫu Word doanh nghiệp cố định theo từng đơn vị. Các phần đó cần tách riêng khi triển khai production quy mô lớn.
