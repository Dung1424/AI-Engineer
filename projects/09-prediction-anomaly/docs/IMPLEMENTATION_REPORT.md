# Báo cáo triển khai — Mây Signals (Repo 09)

Tài liệu ghi nhận kết quả nâng cấp thực tế của Repo 09 (**Mây Signals — Dự báo tải, Phát hiện bất thường kép & Giám sát Data Drift**) từ bản học tập cơ bản lên trạm làm việc AIOps / MLOps hoàn chỉnh.

## 1. Các hạng mục đã hoàn thiện (M1–M5, M7)

- **Đua 4 ứng viên ML & Khoảng tin cậy 90% (`aiops-multi-v2`):** Bổ sung `SeasonalNaiveRegressor` (mốc giờ liền trước) và `HistGradientBoostingRegressor` cạnh tranh trực tiếp với `RandomForestRegressor` và `baseline_mean`; chọn model thắng cuộc bằng Validation MAE và gắn khoảng tin cậy P10–P90 bằng phân vị 90% phần dư validation (Conformal Prediction).
- **Phát hiện bất thường kép & Giải thích nguyên nhân:** Kết hợp `IsolationForest` (ngưỡng đuôi train `1%–15%`) với phát hiện phần dư bất thường (`residual_zscore >= 3,0`), phân mức `normal` / `warning` / `critical`, tự động gắn Top 2 đặc trưng lệch chuẩn (`+σ`) và xuất bảng đánh đổi ngưỡng `Precision / Recall / F1 / FP / FN`.
- **Giám sát trôi dữ liệu (PSI Data Drift):** Tính Population Stability Index trên 5 đặc trưng vận hành liên tục (`active_users`, `requests_per_minute`, `error_rate`, `latency_ms`, `previous_tickets` — loại trừ cột lịch `hour`, `day_of_week` để tránh báo giả) với 3 ngưỡng chuẩn MLOps (`< 0,10` ổn định, `0,10–0,25` nhẹ, `>= 0,25` trôi mạnh).
- **Chấm điểm lô CSV (Batch Scoring) + Kiểm PSI trực tiếp:** Endpoint `POST /api/runs/{id}/batch-predict` chấm hàng loạt 1–500 giờ từ file CSV mới, xuất khoảng P10–P90, mức cảnh báo, nguyên nhân lệch chuẩn và báo động PSI ngay cho lô dữ liệu mới.
- **Khuyến nghị vận hành (Ops Brief) tùy chọn & Xuất Markdown:** Endpoint `POST /api/runs/{id}/brief` tích hợp Cloudflare Workers AI (tùy chọn) và luật MLOps xác định 100% offline (`ready_to_deploy`, `tune_threshold`, `retrain_needed`), cùng `GET /api/runs/{id}/export?format=markdown`.
- **Chế độ `local-workspace` & Giao diện Vue 3 tối giản dễ hiểu:** Gỡ cookie phiên ẩn danh để mở thẳng đồng bộ với Repo 02–08; thiết kế lại gọn thành 4 tab (Tổng quan, Cảnh báo cần xem, Dự đoán & Quét lô, Dữ liệu & Lịch sử) với Khung Kết luận nhanh, 4 thẻ chỉ số tiếng Việt đời thường, ngăn kéo **Xem chi tiết kỹ thuật** cho kỹ sư ML và Popover trạng thái Engine/AI trên Topbar.
- **Bộ dữ liệu thực chiến mới:** Thêm mẫu thứ 3 `flash-sale-incidents.csv` (720 giờ cao điểm kèm sự cố kép) cùng 7 tệp CSV trong `test-data/` (`train-01-ecommerce-240h.csv`, `train-02-marketing-spike-drift-240h.csv`, `train-03-weekend-outages-240h.csv`, `batch-normal-24h.csv`, `batch-mixed-48h.csv`, `batch-latency-degradation-24h.csv`, `batch-incident-drift-24h.csv`).

## 2. Kết quả kiểm thử & đánh giá tự động

| Bộ kiểm thử | Lệnh chạy | Kết quả |
| --- | --- | --- |
| Lint & Format Python | `ruff check backend scripts` & `ruff format --check` | Xanh 100% (34 file sạch) |
| Backend Unit & API | `pytest backend/tests -q` | **21 / 21 passed** |
| Frontend Unit | `npm --prefix frontend test` | **12 / 12 passed** |
| Frontend Typecheck & Build | `npm --prefix frontend run build` | `vue-tsc` + `vite build` xanh |
| End-to-End Evaluation | `python scripts/evaluate.py` | Chạy đủ 3 mẫu thật qua subprocess |

### Bảng số liệu thực tế từ `scripts/evaluate.py` (đuôi cảnh báo `5%`, `seed = 42`)

| Tập mẫu (720 giờ) | Model thắng Validation | MAE Test (Model / Naive / Mean) | P10–P90 (Bao phủ Test) | PSI tối đa (Trạng thái) | Cảnh báo Test (TP/FP/FN, F1) | Khuyến nghị MLOps |
| --- | --- | --- | --- | --- | --- | --- |
| `support-load` | `hist_gradient_boosting` | **4,74** / 8,18 / 13,37 | ±8,98 (86,6%) | **0,0987** (Ổn định) | 7 / 0 / 4 (F1 77,8%) | `tune_threshold` |
| `shifted-load` | `hist_gradient_boosting` | **112,60** / 8,91 / 118,67 | ±8,98 (0,0%) | **7,6678** (Trôi mạnh) | 7 / 0 / 4 (F1 77,8%) | `retrain_needed` |
| `flash-sale-incidents` | `random_forest` | **6,64** / 9,20 / 18,13 | ±10,36 (88,0%) | **0,1206** (Dịch chuyển nhẹ) | 11 / 2 / 2 (F1 84,6%) | `ready_to_deploy` |

Điểm đáng chú ý: trên tập `shifted-load`, chỉ số **PSI = 7,67** ở cột `previous_tickets` kết hợp độ bao phủ P10–P90 tụt về `0%` giúp hệ thống tự động cảnh báo `retrain_needed` ngay cả khi tập validation trước đó rất đẹp.

## 3. Hạng mục mở (M6)

- **M6 (Đánh giá trên chuỗi vận hành thật nhiều tuần):** Chờ tập số liệu thực tế từ hệ thống sản phẩm để đo rolling backtest nhiều cửa sổ và tinh chỉnh chu kỳ retrain thực tế.
