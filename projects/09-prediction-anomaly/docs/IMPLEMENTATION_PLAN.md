# Kế hoạch Mây Signals — Repo 09
Bản chỉnh sau review: 2
Trạng thái: **Bản Trạm Dự báo tải, Phát hiện bất thường & Giám sát Data Drift (chế độ workspace local mở thẳng không cần đăng nhập) đã triển khai M1–M5 và M7; M6 đánh giá độ ổn định trên dữ liệu vận hành thật nhiều tuần còn mở**

## 1. Đích đến của bản đầu tiên
Mây Signals là phòng thực hành **Dự báo chuỗi thời gian, Phát hiện bất thường kép & Giám sát trôi dữ liệu (AIOps Forecasting, Anomaly & Drift Workstation)** bằng **Python FastAPI + scikit-learn + SQLite + Vue 3** mở thẳng vào workspace local cố định (`local-workspace`), gồm **đua 4 ứng viên hồi quy** (`baseline_mean`, `SeasonalNaiveRegressor`, `RandomForestRegressor`, `HistGradientBoostingRegressor`), **khoảng tin cậy 90% Conformal Prediction (P10–P90)**, **phát hiện bất thường kép** (`IsolationForest` kết hợp `residual_zscore`, phân mức `normal`/`warning`/`critical` và Top tín hiệu lệch chuẩn), **bảng đánh đổi ngưỡng cảnh báo (`1%–15%`)**, **giám sát trôi dữ liệu bằng PSI (Population Stability Index)**, **chấm điểm lô CSV hàng loạt kèm PSI drift trực tiếp**, **khuyến nghị vận hành tùy chọn (Cloudflare Workers AI hoặc luật MLOps offline)** và **xuất báo cáo Markdown / CSV / JSON**.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Workspace local cố định `local-workspace`, nạp 3 bộ mẫu mô phỏng 720 giờ (`support-load`, `shifted-load`, `flash-sale-incidents`) hoặc upload CSV đúng schema 7 đặc trưng | Đăng nhập đa người dùng, phân quyền RBAC và đọc trực tiếp metric streaming từ Prometheus/Datadog |
| Chia thời gian 60/20/20 bỏ cách 2 ranh giới (purged), đua 4 ứng viên trên train, chọn theo Validation MAE, báo cáo Test độc lập kèm khoảng tin cậy P10–P90 | Dự báo đa bước (multi-step 24h) và backtest trượt nhiều cửa sổ (rolling cross-validation) |
| Phát hiện bất thường kép (`IsolationForest` + phần dư `residual_zscore`), giải thích Top đặc trưng lệch chuẩn, bảng đánh đổi ngưỡng `1%–15%` và đo PSI Data Drift trên 5 chỉ số vận hành | Tự động huấn luyện lại (auto-retrain) theo lịch cron và đẩy cảnh báo trực tiếp sang PagerDuty/Slack |
| Suy luận đơn lẻ có lưu lịch sử kèm SHA-256 fingerprint, chấm điểm hàng loạt lô CSV (1–500 giờ) có kiểm PSI trực tiếp và đối chiếu cảnh báo thủ công có CAS revision | Phục vụ model phân tán nhiều worker/replica hoặc kho model registry tập trung (MLflow) |
| Khuyến nghị vận hành `ready_to_deploy` / `tune_threshold` / `retrain_needed` bằng Cloudflare AI (tùy chọn) có fallback luật MLOps xác định 100% offline, xuất Markdown / CSV / JSON | Fine-tune LLM đọc log hệ thống hoặc tự sinh playbook sửa sự cố tự động |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Trạm MLOps dùng thật | Đua 4 ứng viên, khoảng P10–P90, bất thường kép + Top nguyên nhân, bảng đánh đổi ngưỡng `1%–15%`, giám sát PSI Data Drift, chấm điểm lô CSV + PSI live, Ops Brief (Cloudflare AI + offline), Topbar trạng thái Engine & AI và xuất báo cáo Markdown/CSV/JSON | Dự báo đa bước 24h, rolling backtest nhiều cửa sổ và đẩy cảnh báo thời gian thực ra Slack/PagerDuty |
| Kiểm chứng & bàn giao | Toàn bộ `21/21` pytest + `ruff check/format`, `12/12` Vitest + `vue-tsc && vite build`, chạy `scripts/evaluate.py` trên đủ 3 bộ mẫu (đạt đủ 3 mức PSI `stable`/`moderate`/`drift`) và smoke test live | Đánh giá độ trôi phân phối và hiệu chỉnh ngưỡng trên chuỗi metric vận hành thực tế nhiều tuần (M6) |

### Một hành trình để nghiệm thu
1. Mở thẳng **http://127.0.0.1:5183/** vào không gian làm việc `local-workspace` và bấm thanh **ML cục bộ · Cloudflare AI** ở góc trên để xem đúng 4 ứng viên ML, bộ phát hiện PSI và trạng thái AI.
2. Chọn mẫu **Tải hỗ trợ · 720 giờ mô phỏng**, bấm **Huấn luyện model** để xem `HistGradientBoosting` thắng cuộc (MAE test `~4,74`), khoảng bao phủ P10–P90 (`±9,0`), PSI ổn định (`0,10 < 0,10`) và bảng đánh đổi ngưỡng `1%–15%`.
3. Bấm **AI phân tích (Cloudflare)** hoặc **Chạy offline xác định** để đọc khuyến nghị vận hành dựa trên đúng MAE, TP/FP/FN và PSI, sau đó bấm **Báo cáo (.md)** để tải biên bản đánh giá.
4. Chuyển tab **Điểm cần kiểm tra** xem nhãn mức độ (`Cảnh báo` / `Nghiêm trọng`), các chip nguyên nhân lệch chuẩn (`+σ`) và mở **Đối chiếu** ghi nhận review có kiểm soát revision.
5. Chuyển tab **Dự đoán & Quét lô**, tải file `test-data/batch-incident-drift-24h.csv` để xem hệ thống chấm hàng loạt 24 giờ, lọc giờ cảnh báo và bật cảnh báo đỏ PSI Data Drift ngay lập tức.
6. Nạp thêm mẫu **Tải thay đổi ở giai đoạn sau** (PSI `7,67` → `retrain_needed`) và **Cao điểm Flash Sale kèm sự cố kép** (`RandomForest` thắng cuộc, PSI nhẹ `0,12`) để so sánh trực quan 3 tình huống thực chiến.

## 2. Kiến trúc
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

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | Quản lý 4 tab gọn (Tổng quan, Cảnh báo cần xem, Dự đoán & Quét lô, Dữ liệu & Lịch sử), khung Kết luận nhanh, 4 thẻ chỉ số tiếng Việt, ngăn kéo chi tiết kỹ thuật và quét lô CSV | Không tự huấn luyện model hay tính lại metrics ở trình duyệt |
| API & Middleware | Khai báo REST (`/api/workspace`, `/datasets/*`, `/runs/*`, `/batch-predict`, `/brief`, `/export`), gắn `local-workspace`, kiểm Origin/Host, giới hạn body và xuất Markdown/CSV/JSON | Không gọi SQL trực tiếp và không chứa thuật toán ML |
| Service & Jobs | Điều phối nạp CSV, đặt lịch huấn luyện bất đồng bộ, quản lý `JobManager` một luồng có dừng an toàn, tải artifact kiểm SHA-256 trước khi suy luận đơn lẻ/lô và gọi Ops Brief | Không giữ transaction DB trong lúc train subprocess hoặc gọi Cloudflare AI |
| Domain & Evaluation | Định nghĩa whitelist 7 đặc trưng (`FEATURES`), 4 đặc trưng bất thường (`ANOMALY_FEATURES`), chia thời gian purged (`chronological_split`), MAE/RMSE/R², TP/FP/FN/F1 và tính PSI Data Drift (`compute_drift_report`) | Thuần Python/NumPy xác định, không phụ thuộc HTTP, DB hay AI ngoài |
| ML & Dataset Provider | Đọc/kiểm định CSV huấn luyện và CSV quét lô (`parse_dataset`, `parse_batch_csv`), chạy đua 4 ứng viên (`SeasonalNaiveRegressor`, `RandomForest`, `HistGradientBoosting`), Conformal P10–P90, bất thường kép, serialize bundle `joblib` và chạy subprocess worker | Chạy 100% cục bộ CPU, không đọc dữ liệu tương lai và không đưa `incident` vào tập fit |
| Cloudflare Ops Advisor | Tóm tắt chẩn đoán vận hành (`ready_to_deploy` / `tune_threshold` / `retrain_needed`) bằng Cloudflare Workers AI khi có cấu hình và luôn có luật MLOps xác định offline | Chỉ đọc JSON báo cáo đã tính, tuyệt đối không tự sửa số liệu hay fit model |
| SQLite Store | Lưu 4 bảng (`datasets`, `runs`, `predictions`, `reviews`) với transaction `BEGIN IMMEDIATE`, chống trùng hash, idempotency theo `request_id` và CAS `revision` cho review | Không chạy model ML hoặc gọi HTTP ngoài trong transaction |

## 3. Các mốc
### M0 — Nền tảng Chia thời gian Purged, Baseline và SQLite Artifact
**Trạng thái:** completed — Dựng nền tảng kiểm định CSV nghiêm ngặt, chia chuỗi thời gian 60/20/20 bỏ cách 2 ranh giới, worker huấn luyện chạy subprocess riêng và lưu artifact kèm SHA-256 trong SQLite.

- Đảm bảo không rò rỉ dữ liệu tương lai và không đưa cột `incident` vào quá trình fit model.

**Qua mốc:** `test_time_split_gap_and_feature_whitelist` và `test_incident_labels_never_change_fit_and_future_data_never_change_selection` xanh. Commit dự kiến: `feat(prediction-anomaly): complete m0`.

### M1 — Đua 4 ứng viên ML & Khoảng tin cậy 90% Conformal Prediction (P10–P90)
**Trạng thái:** completed — Nâng cấp động cơ hồi quy lên `aiops-multi-v2` với 4 ứng viên (`baseline_mean`, `SeasonalNaiveRegressor`, `RandomForestRegressor`, `HistGradientBoostingRegressor`), chọn model thắng cuộc bằng Validation MAE và tính khoảng dự báo tin cậy 90% (P10–P90) từ phân vị 90% phần dư validation.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- So sánh công bằng với cả Baseline trung bình và Baseline giờ liền trước (Naive) — đặc biệt quan trọng cho chuỗi thời gian.

**Qua mốc:** Trên `support-load`, `HistGradientBoosting` đạt MAE test `4,74` (vượt cả Naive `8,18` và Mean `13,37`) với độ bao phủ P10–P90 `86,6%`. Commit dự kiến: `feat(prediction-anomaly): complete m1`.

### M2 — Phát hiện bất thường kép, Giải thích nguyên nhân (+σ) & Giám sát PSI Data Drift
**Trạng thái:** completed — Kết hợp `IsolationForest` với phát hiện lệch dự báo phần dư (`residual_zscore >= 3,0`), phân mức `normal`/`warning`/`critical`, tính Top 2 đặc trưng lệch chuẩn cho từng dòng, sinh bảng đánh đổi ngưỡng `1%–15%` và tính PSI Data Drift trên 5 đặc trưng vận hành (loại trừ cột lịch để tránh báo giả).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Ngưỡng PSI chuẩn MLOps (`< 0,10` ổn định, `0,10–0,25` dịch chuyển nhẹ, `>= 0,25` trôi mạnh) phân biệt rõ ràng cả 3 tập mẫu.

**Qua mốc:** `support-load` đạt PSI `0,0987` (ổn định), `flash-sale-incidents` đạt `0,1206` (nhẹ), `shifted-load` đạt `7,6678` (trôi mạnh). Commit dự kiến: `feat(prediction-anomaly): complete m2`.

### M3 — Chấm điểm lô CSV (Batch Scoring), Ops Brief tùy chọn & Chế độ `local-workspace`
**Trạng thái:** completed — Bỏ cookie phiên ẩn danh để dùng `local-workspace` thống nhất với Repo 02–08; bổ sung `POST /api/runs/{id}/batch-predict` (1–500 giờ + live PSI), `POST /api/runs/{id}/brief` (Cloudflare Workers AI tùy chọn + luật xác định offline) và xuất báo cáo Markdown `GET /api/runs/{id}/export?format=markdown`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- ML lõi vẫn hoạt động 100% offline không cần API key; AI chỉ đóng vai trò trợ lý đọc nhanh báo cáo.

**Qua mốc:** Batch CSV `batch-incident-drift-24h.csv` phát hiện đủ giờ sự cố và bật cảnh báo PSI Drift; Ops Brief chạy tốt ở cả hai chế độ Cloudflare AI và offline. Commit dự kiến: `feat(prediction-anomaly): complete m3`.

### M4 — Giao diện AIOps Workstation Vue 3 tối giản & Topbar Trạng thái Engine/AI
**Trạng thái:** completed — Thiết kế lại toàn bộ giao diện theo hướng tối giản, dễ hiểu cho người dùng thường: 4 tab gọn (Tổng quan, Cảnh báo cần xem, Dự đoán & Quét lô, Dữ liệu & Lịch sử), Khung Kết luận nhanh đầu trang, 4 thẻ chỉ số tiếng Việt đời thường, ngăn kéo **Xem chi tiết kỹ thuật** cho kỹ sư ML, Topbar Popover trạng thái Engine/AI và chuyển nhanh Quét lô CSV / Thử 1 thời điểm.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Giữ tách biệt rành mạch giữa kết quả dự báo, tín hiệu bất thường và ghi chú đối chiếu thủ công.

**Qua mốc:** `12/12` Vitest và `vue-tsc --noEmit && vite build` vượt qua hoàn toàn không lỗi. Commit dự kiến: `feat(prediction-anomaly): complete m4`.

### M5 — Kiểm thử tự động toàn luồng, 3 bộ mẫu thực chiến & Bộ 7 tệp CSV trong `test-data/`
**Trạng thái:** completed — Bổ sung bộ mẫu thứ 3 `flash-sale-incidents.csv` (720 giờ cao điểm kèm sự cố kép) cùng 7 tệp CSV kiểm thử trong `test-data/` (3 tệp huấn luyện `train-01..03` và 4 tệp quét lô `batch-normal`, `batch-mixed-48h`, `batch-latency-degradation-24h`, `batch-incident-drift-24h`), nâng cấp toàn bộ `21/21` pytest và `scripts/evaluate.py` kiểm chứng cả 3 kịch bản.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Mọi luồng (4 model, P10–P90, PSI Drift, Batch CSV, Ops Brief, Markdown/CSV/JSON export, review CAS) đều được kiểm tự động.

**Qua mốc:** `ruff check/format`, `21/21` pytest, `12/12` Vitest, `vite build` và `scripts/evaluate.py` đều xanh 100%. Commit dự kiến: `feat(prediction-anomaly): complete m5`.

### M6 — Đánh giá hiệu năng & Hiệu chuẩn ngưỡng trên chuỗi vận hành thật nhiều tuần
**Trạng thái:** in_progress — Chờ tập metric vận hành thực tế (tối thiểu 4–8 tuần liên tục có nhật ký sự cố thật) để đánh giá chiến lược rolling backtest, độ bao phủ thực tế của khoảng P10–P90 và chu kỳ retrain tối ưu khi PSI vượt ngưỡng.

- Xây dựng quy trình so sánh tỷ lệ cảnh báo nhầm (FP) và bỏ sót sự cố (FN) theo từng khung giờ hành chính và ngoài giờ.

**Qua mốc:** Giảm tối thiểu 25% MAE so với `SeasonalNaiveRegressor` và giữ Recall sự cố >= 80% với tỷ lệ cảnh báo nhầm kiểm soát được trên dữ liệu thật. Commit dự kiến: `feat(prediction-anomaly): complete m6`.

### M7 — Đồng bộ tài liệu, sơ đồ kiến trúc và bản đồ code lên App học
**Trạng thái:** completed — Cập nhật đầy đủ README, kiến trúc, hợp đồng API, cài đặt model, kế hoạch triển khai, báo cáo triển khai, sơ đồ Mermaid và bản đồ code (`project-code-map.json`) của Repo 09 lên ứng dụng học tập.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Đảm bảo trang học Repo 09 có đủ 5 tab tương tác (Mục đích, Luồng hoạt động, Kiến trúc & code, Kế hoạch triển khai, Chạy dự án) đồng bộ hoàn toàn với Repo 01–08.

**Qua mốc:** Toàn bộ test và build của `learning-app` xanh 100%. Commit dự kiến: `feat(prediction-anomaly): complete m7`.
