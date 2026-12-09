# Cài đặt và quản lý model

Repo dùng model cổ điển chạy CPU. Không cần Ollama, tài khoản cloud, key hoặc tải trọng số. Bấm train sẽ fit model từ CSV trong worker; lần suy luận sau tải model đã lưu trong SQLite, không fit lại.

## Môi trường đã khóa

Python 3.9–3.12; scikit-learn **1.6.1**, NumPy **2.0.2**, joblib **1.5.3**. [requirements-lock.txt](../backend/requirements-lock.txt) khóa các package backend, gồm công cụ kiểm thử. Frontend cài bằng `npm ci` theo package-lock. Có thể dùng Python 3.11 cho môi trường mới; không tự nâng sklearn rồi kỳ vọng đọc lại artifact cũ.

Thực hiện lệnh cài và chạy trong [README](../README.md). Venv nằm riêng tại `backend/.venv`, không dùng chung môi trường các repo khác. Nếu pip cũ không cài editable được, nâng pip/setuptools/wheel theo lệnh README trước.

## Cấu hình tùy chọn

Sao chép `backend/.env.example` thành `backend/.env` khi cần đổi. Mặc định đã chạy được:

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `SIGNAL_DATABASE_PATH` | `runtime/signals.sqlite3`, tương đối backend | SQLite gồm cả model artifact |
| `SIGNAL_TRAINING_TIMEOUT_SECONDS` | 120 | Giới hạn thời gian một worker, từ 10–300 giây |
| `SIGNAL_ALLOWED_ORIGINS` | loopback 8018/5183 | JSON array origin được chấp nhận |

Script dev đặt origins theo cổng đã chọn và đặt `SIGNAL_API_URL` cho Vite proxy. Không cần đổi URL trong mã frontend. Khởi động API thủ công tại backend:

```bash
.venv/bin/signal-lab init-db
.venv/bin/python -m uvicorn signal_lab.main:app --host 127.0.0.1 --port 8018 --no-access-log
```

Sau đó tại frontend chạy `npm run dev -- --port 5183`. Mặc định proxy tới 8018. Chạy một API process; không thêm `--workers`.

## Artifact có những gì?

Bundle chứa model dự đoán được chọn, baseline, Isolation Forest, feature order, threshold, thống kê train, engine, source hash và phiên bản sklearn. DB lưu byte bundle và SHA-256. Backend kiểm hash trước deserialize và yêu cầu đúng sklearn version; không có API nhận file joblib từ người dùng.

Không chỉnh DB/model bằng tay để vượt kiểm tra phiên bản. Khi thay engine hoặc thư viện, thiết kế migration/model compatibility rõ ràng và train lại từ nguồn. Hash artifact có thể thay đổi sau mỗi lần serialize; các dự đoán phải tham chiếu hash của đúng lần chạy, không dựa vào việc hai lần train có cùng hash artifact.

Xem chi tiết ranh giới tin cậy của joblib trong [kiến trúc](ARCHITECTURE.md). Dữ liệu runtime không được commit. Nếu cần sao lưu, dừng ứng dụng trước khi sao lưu SQLite và giữ cả thông tin phiên cần truy cập; repo chưa có giao diện backup/restore hoặc khôi phục quyền truy cập khi mất cookie.

## Nguồn chính thức để học thêm

- [RandomForestRegressor 1.6](https://scikit-learn.org/1.6/modules/generated/sklearn.ensemble.RandomForestRegressor.html)
- [IsolationForest 1.6](https://scikit-learn.org/1.6/modules/generated/sklearn.ensemble.IsolationForest.html)
- [Đánh giá model](https://scikit-learn.org/1.6/modules/model_evaluation.html)
- [Lưu model và rủi ro deserialize](https://scikit-learn.org/1.6/model_persistence.html)
