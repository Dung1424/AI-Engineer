# Cài đặt và quản lý model

Động cơ ML lõi của Repo 09 chạy **100% cục bộ bằng CPU (`scikit-learn`)**: đua 4 ứng viên hồi quy, tính khoảng tin cậy P10–P90, phát hiện bất thường kép và đo trôi phân phối PSI mà không cần Ollama, tài khoản cloud hay tải trọng số ngoài. Bấm train sẽ fit model trực tiếp từ CSV trong subprocess worker và lưu artifact vào SQLite; các lần suy luận đơn lẻ hoặc quét lô CSV đều nạp lại artifact đã kiểm SHA-256.

Tùy chọn **Cloudflare Workers AI** chỉ dùng cho tính năng viết tóm tắt khuyến nghị vận hành (`POST /api/runs/{id}/brief`); nếu không cấu hình, hệ thống tự chạy chế độ luật MLOps xác định 100% offline.

## Môi trường đã khóa

Python 3.9–3.12; `scikit-learn` **1.6.1**, `NumPy` **2.0.2**, `joblib` **1.5.3**. [requirements-lock.txt](../backend/requirements-lock.txt) khóa toàn bộ package backend. Frontend cài bằng `npm ci` theo `package-lock.json`. Không tự nâng phiên bản `scikit-learn` rồi kỳ vọng đọc lại artifact cũ.

## Cấu hình tùy chọn (`backend/.env`)

Sao chép `backend/.env.example` thành `backend/.env` khi cần tùy chỉnh:

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `SIGNAL_DATABASE_PATH` | `runtime/signals.sqlite3` | Đường dẫn SQLite lưu dataset, run, artifact, dự đoán và review |
| `SIGNAL_TRAINING_TIMEOUT_SECONDS` | `120` | Giới hạn thời gian một subprocess huấn luyện (10–300 giây) |
| `SIGNAL_ALLOWED_ORIGINS` | loopback `8018/5183` | Danh sách Origin được phép gọi API |
| `SIGNAL_CLOUDFLARE_ACCOUNT_ID` | *(trống)* | Tùy chọn: Account ID để bật Cloudflare Workers AI Ops Brief |
| `SIGNAL_CLOUDFLARE_API_TOKEN` | *(trống)* | Tùy chọn: API Token Cloudflare Workers AI |
| `SIGNAL_CLOUDFLARE_MODEL` | `@cf/meta/llama-3.1-8b-instruct-fast` | Tùy chọn: Model tóm tắt khuyến nghị vận hành |

Khởi động thủ công từng lớp (thay vì `python3 scripts/dev.py`):

```bash
cd backend
.venv/bin/signal-lab init-db
.venv/bin/python -m uvicorn signal_lab.main:app --host 127.0.0.1 --port 8018 --no-access-log
```

Sau đó tại `frontend/` chạy `npm run dev -- --port 5183`. Chạy đúng một API process (không thêm `--workers`).

## Artifact lưu những gì?

Bundle (`engine = "aiops-multi-v2"`) chứa model thắng Validation (`model`), `baseline`, `naive`, `IsolationForest` (`anomaly`), `threshold`, `high_threshold`, `interval_half_width` (Conformal 90%), `feature_stats`, phân vị `psi_bins` (dùng cho PSI Drift trực tiếp khi quét lô CSV), `feature_order`, `dataset_hash` và `sklearn_version`. Backend luôn kiểm khớp SHA-256 byte artifact và đúng phiên bản `scikit-learn` trước khi `joblib.load`.

## Nguồn chính thức để học thêm

- [HistGradientBoostingRegressor 1.6](https://scikit-learn.org/1.6/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html)
- [RandomForestRegressor 1.6](https://scikit-learn.org/1.6/modules/generated/sklearn.ensemble.RandomForestRegressor.html)
- [IsolationForest 1.6](https://scikit-learn.org/1.6/modules/generated/sklearn.ensemble.IsolationForest.html)
- [Đánh giá model & Lưu trữ an toàn](https://scikit-learn.org/1.6/model_persistence.html)
