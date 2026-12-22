# Kiến trúc repo 09

Repo tách rõ HTTP, điều phối nghiệp vụ, động cơ ML cổ điển, trợ lý Ops Brief tùy chọn và lưu trữ SQLite. Giao diện Vue 3 không tự huấn luyện hay tính lại metrics. SQLite là nguồn trạng thái duy nhất của mỗi lần chạy; artifact `joblib`, SHA-256 hash và báo cáo đánh giá được ghi nguyên tử khi worker hoàn tất hợp lệ.

```mermaid
flowchart TD
  UI["Vue 3 AIOps Workstation (App + Evaluation + Scores + Batch)"] --> API["FastAPI REST API & local-workspace"]
  API --> WS["WorkspaceService (Import / Train / Predict / Batch / Brief)"]
  WS --> Jobs["JobManager (In-process Queue & Subprocess Guard)"]
  Jobs --> Pipe["TrainingPipeline (Timeout Subprocess Worker)"]
  Pipe --> Model["ML Engine (4-Model Race + P10-P90 + IsoForest + PSI Drift)"]
  WS --> Model
  WS --> CF["CloudflareOpsAdvisor (Optional LLM + Deterministic Fallback)"]
  WS --> Store["SQLite Store (datasets / runs / predictions / reviews)"]
  Jobs --> Store
  API --> Export["Report Exporter (Markdown / CSV / JSON)"]
```

## Các lớp và trách nhiệm

| Lớp | Vị trí | Chịu trách nhiệm |
| --- | --- | --- |
| Vue/composables | `frontend/src/App.vue`, `composables/useLab.ts`, `components/*` | 5 tab làm việc, Topbar trạng thái Engine & AI, bảng đua 4 model, PSI Drift, Ops Brief và quét lô CSV |
| API & Middleware | `api/routes.py`, `api/middleware.py` | Endpoint REST, DTO, giới hạn body, gắn `local-workspace`, kiểm Origin/Host và xuất Markdown/CSV/JSON |
| Service & Jobs | `services/workspace.py`, `services/jobs.py` | Nạp CSV, đặt lịch train bất đồng bộ, hàng đợi 1 luồng, kiểm hash artifact trước suy luận đơn lẻ/lô và gọi Ops Brief |
| Domain & Evaluation | `domain/schemas.py`, `domain/evaluation.py` | Whitelist 7 đặc trưng, 4 đặc trưng bất thường, chia thời gian purged, MAE/RMSE/R², TP/FP/FN/F1 và PSI Data Drift |
| ML & Dataset Provider | `providers/dataset.py`, `model.py`, `pipeline.py`, `worker.py` | Đọc CSV train & CSV quét lô, đua 4 ứng viên, Conformal P10–P90, bất thường kép, serialize bundle và subprocess worker |
| Cloudflare Ops Advisor | `providers/cloudflare.py` | Gọi Cloudflare Workers AI (tùy chọn) tóm tắt khuyến nghị vận hành và fallback luật MLOps xác định offline |
| SQLite Store | `repositories/store.py`, `models.py` | Truy vấn, transaction `BEGIN IMMEDIATE`, quota, idempotency theo `request_id` và CAS `revision` |

## Luồng nhập và huấn luyện

1. Trình duyệt gửi CSV hoặc chọn 1 trong 3 bộ mẫu (`support-load`, `shifted-load`, `flash-sale-incidents`). API gắn `local-workspace`; `dataset.py` kiểm toàn bộ schema 7 đặc trưng, thứ tự thời gian và quan hệ lag trước khi lưu bất biến theo SHA-256.
2. Nút train gửi `request_id` và `tail_percent` (`1, 2, 3, 5, 8, 10, 15`). Store đặt run `queued` trong transaction ngắn, kiểm quota và chặn một dataset có hai run đang chạy. Cùng key/cùng payload trả lại run; cùng key/khác payload trả 409.
3. `JobManager` chạy tuần tự trong process; `TrainingPipeline` đẩy dữ liệu sang Python subprocess riêng có giới hạn timeout (mặc định 120 giây) và khóa BLAS/OpenMP về 1 luồng.
4. Worker chia chuỗi thời gian 60/20/20 bỏ cách 2 bản ghi ranh giới (`#433`, `#578`), đua 4 ứng viên (`baseline_mean`, `baseline_naive`, `random_forest`, `hist_gradient_boosting`) trên train, chọn model thắng bằng Validation MAE, tính khoảng tin cậy 90% Conformal Prediction (`interval_half_width`), fit `IsolationForest` + ngưỡng trên train, tính bảng đánh đổi ngưỡng `1%–15%` và đo **PSI Data Drift** trên 5 đặc trưng vận hành.
5. Pipeline kiểm kích thước và tính hợp lệ JSON, trả report + artifact. Store ghi artifact/hash/report trong một transaction khi run còn `running`.

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> running: Worker nhận việc
  running --> ready: Lưu kết quả hợp lệ
  running --> failed: Lỗi hoặc quá thời gian
  queued --> interrupted: API khởi động lại
  running --> interrupted: API khởi động lại
```

## Luồng suy luận đơn lẻ, quét lô CSV và Ops Brief

- **Suy luận đơn lẻ (`POST /runs/{id}/predictions`):** Nhận đúng 7 đặc trưng (từ chối `actual` hoặc `incident`), kiểm SHA-256 byte artifact và đúng phiên bản `scikit-learn` **trước khi** `joblib.load`, trả về số dự báo kèm khoảng `[lower_bound, upper_bound]`, mức độ `normal`/`warning`/`critical`, Top nguyên nhân lệch chuẩn (`+σ`) và bảng so với min/max train. Lưu lịch sử có idempotency theo `request_id`.
- **Quét lô CSV (`POST /runs/{id}/batch-predict`):** Đọc file CSV mới (1–500 dòng, chỉ yêu cầu 7 cột đặc trưng), chấm hàng loạt ngoài transaction DB và tính **PSI Data Drift trực tiếp** so với phân vị tập train đã lưu trong artifact.
- **Ops Brief (`POST /runs/{id}/brief`):** Đọc báo cáo đã tính của run để đưa ra phán quyết `ready_to_deploy`, `tune_threshold` hoặc `retrain_needed`. Khi cấu hình Cloudflare AI sẽ gọi LLM tóm tắt có kiểm soát JSON; khi không có mạng/key hoặc chọn `deterministic` sẽ trả kết quả từ luật MLOps xác định 100% offline.

## Database

| Bảng | Vai trò | Quan hệ và bất biến |
| --- | --- | --- |
| `datasets` | Nguồn parsed bất biến và owner (`local-workspace`)/hash | Unique owner + hash |
| `runs` | Job, cấu hình, báo cáo, artifact BLOB và SHA-256 hash | FK dataset; unique request key trong dataset; tối đa một queued/running mỗi dataset |
| `predictions` | Input và kết quả của từng lần suy luận đơn lẻ | FK run; unique request key trong run |
| `reviews` | Đánh giá hiện tại của một dòng cảnh báo | PK run + record, `revision` tăng theo CAS khi cập nhật |

Alembic quản lý schema qua migration cố định. Transaction ghi mở bằng `BEGIN IMMEDIATE` và giữ ngắn; tuyệt đối không chạy ML hoặc gọi HTTP ngoài trong lúc giữ khóa ghi SQLite.
