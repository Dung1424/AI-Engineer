# Repo 09 — Dự báo tải, Phát hiện bất thường & Giám sát Drift

**Mây Signals** là phòng thực hành Machine Learning & AIOps hoàn chỉnh: dự báo lượng yêu cầu hỗ trợ của giờ kế tiếp kèm khoảng tin cậy 90% (P10–P90), phát hiện bất thường kép có giải thích nguyên nhân lệch chuẩn, giám sát trôi phân phối dữ liệu bằng chỉ số **PSI (Population Stability Index)** và chấm điểm hàng loạt lô CSV vận hành mới.

Toàn bộ động cơ ML lõi chạy **100% cục bộ bằng CPU (`scikit-learn`)** không cần API key hay tải trọng số ngoài. Tùy chọn **Cloudflare Workers AI** chỉ dùng để tóm tắt khuyến nghị vận hành nhanh (và luôn có chế độ luật MLOps xác định chạy offline). Toàn bộ dữ liệu mẫu đều là mô phỏng 720 giờ.

## Bắt đầu từ đâu?

| Thứ tự | Tài liệu | Sau khi đọc, bạn làm được gì? |
| --- | --- | --- |
| 1 | [Hướng dẫn học](docs/LEARNING_GUIDE.md) | Phân biệt feature, target, train/test, lỗi dự đoán, bất thường và PSI Drift |
| 2 | [Dữ liệu và schema](docs/DATA_SOURCES.md) | Hiểu từng cột, thời điểm biết dữ liệu và điều kiện nhập CSV |
| 3 | [Kiến trúc](docs/ARCHITECTURE.md) | Theo dõi luồng đua 4 model, subprocess worker, batch CSV, PSI và lưu trữ |
| 4 | [Đọc code](docs/CODE_WALKTHROUGH.md) | Đi từ giao diện Vue 3 xuống FastAPI, service, provider ML và SQLite |
| 5 | [Kế hoạch & Báo cáo](docs/IMPLEMENTATION_PLAN.md) · [Báo cáo triển khai](docs/IMPLEMENTATION_REPORT.md) | Xem lộ trình M0–M7 và số liệu đánh giá thật trên cả 3 tập mẫu |
| Tra cứu | [Cài đặt model](docs/MODEL_SETUP.md) · [API](docs/API.md) | Cấu hình biến môi trường, chạy riêng từng lớp và gọi API |

## Chạy local

Dùng Python 3.9–3.12 và Node.js >=22.12. Mở Terminal tại repo này:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/09-prediction-anomaly
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip setuptools wheel
backend/.venv/bin/python -m pip install -r backend/requirements-lock.txt
backend/.venv/bin/python -m pip install --no-deps -e backend
npm --prefix frontend ci
python3 scripts/dev.py
```

Mở thẳng [giao diện](http://127.0.0.1:5183/) (không cần đăng nhập, chạy trực tiếp trong `local-workspace`) hoặc [Swagger API](http://127.0.0.1:8018/api/docs). Script tự chạy migration, đợi API sẵn sàng rồi mở frontend. Ctrl+C dừng các process của script. Nếu cổng bận, dùng `python3 scripts/dev.py --api-port 8028 --web-port 5193`.

## Thử lần đầu trong 15 phút

1. Bấm **Tải hỗ trợ · 720 giờ mô phỏng**. Đọc 7 đặc trưng đầu vào, cột mục tiêu `next_hour_tickets` và nhãn đối chiếu `incident` trong tab **Dữ liệu**.
2. Chuyển **Huấn luyện & đánh giá**, giữ đuôi 5%, bấm **Huấn luyện model**.
3. Xem kết quả **Đua 4 ứng viên** (`HistGradientBoosting` vs `RandomForest` vs `Seasonal Naive` vs `Mean`), khoảng tin cậy **P10–P90**, chỉ số **PSI Data Drift** (`0,10` — ổn định) và **bảng đánh đổi ngưỡng `1%–15%`**.
4. Bấm **AI phân tích (Cloudflare)** hoặc **Chạy offline xác định** để đọc khuyến nghị vận hành, sau đó bấm **Báo cáo (.md)** để tải biên bản Markdown.
5. Mở tab **Điểm cần kiểm tra**, lọc tập Test theo **Bỏ sót theo nhãn** hoặc **Có cảnh báo**, xem chip nguyên nhân lệch chuẩn (`+σ`) và ghi nhận đối chiếu thủ công có kiểm soát revision.
6. Mở tab **Dự đoán & Quét lô**, tải thử `test-data/batch-normal-24h.csv` và `test-data/batch-incident-drift-24h.csv` để xem chấm điểm 24 giờ hàng loạt và cảnh báo PSI Drift trực tiếp.
7. Nạp tiếp 2 mẫu **Tải thay đổi ở giai đoạn sau** (PSI `7,67` → `retrain_needed`) và **Cao điểm Flash Sale kèm sự cố kép** (`RandomForest` thắng cuộc, PSI nhẹ `0,12`).

## Có gì trong bản này?

- **Đua 4 ứng viên hồi quy & Khoảng P10–P90:** `baseline_mean`, `SeasonalNaiveRegressor`, `RandomForestRegressor` và `HistGradientBoostingRegressor`; chọn bằng Validation MAE và gắn khoảng tin cậy 90% Conformal Prediction.
- **Phát hiện bất thường kép & Giải thích nguyên nhân:** `IsolationForest` theo ngưỡng đuôi train (`1%–15%`) kết hợp lệch phần dư `residual_zscore >= 3,0`, phân mức `normal`/`warning`/`critical` và liệt kê Top 2 đặc trưng lệch chuẩn.
- **Giám sát Data Drift (PSI):** Tính Population Stability Index trên 5 đặc trưng vận hành cho cả tập test và các lô CSV quét mới.
- **Chấm điểm lô CSV & Suy luận đơn lẻ:** Hỗ trợ cả thử 1 giờ lẻ (lưu lịch sử + SHA-256 fingerprint) lẫn quét lô 1–500 giờ từ CSV kèm lọc giờ cảnh báo.
- **Ops Brief tùy chọn & Xuất báo cáo đa định dạng:** Tóm tắt khuyến nghị triển khai bằng Cloudflare Workers AI (tùy chọn) hoặc luật MLOps offline; xuất báo cáo **Markdown (`.md`)**, **CSV** và **JSON**.
- **Chế độ `local-workspace` sạch:** Mở thẳng không cần cookie/đăng nhập, lưu toàn bộ trong SQLite + Alembic; worker huấn luyện chạy subprocess riêng có timeout.

## Kiểm tra

Chạy tại thư mục repo:

```bash
backend/.venv/bin/ruff check backend scripts
backend/.venv/bin/ruff format --check backend scripts
backend/.venv/bin/python -m pytest backend/tests -q
npm --prefix frontend test
npm --prefix frontend run build
backend/.venv/bin/python scripts/evaluate.py
```

Script `scripts/evaluate.py` dùng database tạm, thực sự chạy worker và `scikit-learn` trên cả 3 tập mẫu và lưu báo cáo chi tiết tại `backend/runtime/evaluation-report.json`.

## Phạm vi

Chạy một API process trên máy cá nhân với `local-workspace`, không đóng gói Docker hay hạ tầng phân tán. Chưa có multi-step forecasting 24h, rolling backtest nhiều cửa sổ, tự động retrain hay đẩy cảnh báo thời gian thực ra Slack/PagerDuty.

`backend/runtime`, môi trường ảo, `.env`, `node_modules` và `dist` được bỏ qua bởi Git. Model không được commit lên repo.
