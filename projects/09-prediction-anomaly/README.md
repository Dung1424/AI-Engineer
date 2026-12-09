# Repo 09 — Dự đoán và phát hiện bất thường

**Mây Signals** là phòng thực hành Machine Learning: dự đoán lượng yêu cầu hỗ trợ của giờ kế tiếp, đồng thời tìm những giờ có chỉ số vận hành khác thường. Bạn tự nhập CSV, huấn luyện model trên máy, so kết quả với baseline, kiểm cả cảnh báo nhầm lẫn sự cố bị bỏ sót, rồi dùng model đã lưu để dự đoán mới.

Đây là hai bài toán riêng: dự đoán dùng Random Forest hoặc baseline trung bình; phát hiện bất thường dùng Isolation Forest. Không cần LLM, API key hoặc tải trọng số. Dữ liệu mẫu là mô phỏng, không chứng minh chất lượng trên hệ thống thật.

## Bắt đầu từ đâu?

| Thứ tự | Tài liệu | Sau khi đọc, bạn làm được gì? |
| --- | --- | --- |
| 1 | [Hướng dẫn học](docs/LEARNING_GUIDE.md) | Phân biệt feature, target, train/test, lỗi dự đoán và bất thường |
| 2 | [Dữ liệu và schema](docs/DATA_SOURCES.md) | Hiểu từng cột, thời điểm biết dữ liệu và điều kiện nhập CSV |
| 3 | [Kiến trúc](docs/ARCHITECTURE.md) | Theo dõi luồng huấn luyện, suy luận, lưu trữ và xử lý lỗi |
| 4 | [Đọc code](docs/CODE_WALKTHROUGH.md) | Đi từ giao diện xuống API, service, provider và repository |
| 5 | [Kết quả đánh giá](docs/EVALUATION.md) | Đọc kết quả chạy thật và hiểu vì sao model có thể thất bại |
| Tra cứu | [Cài đặt model](docs/MODEL_SETUP.md) · [API](docs/API.md) | Cấu hình, chạy riêng từng lớp và gọi API |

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

Mở [giao diện](http://127.0.0.1:5183/) hoặc [Swagger API](http://127.0.0.1:8018/api/docs). Script chạy migration, đợi API sẵn sàng rồi mở frontend. Ctrl+C dừng các process của script. Nếu cổng bận, dùng `python3 scripts/dev.py --api-port 8028 --web-port 5193`; script không tự tắt ứng dụng khác.

Không bắt buộc activate môi trường khi gọi thẳng `backend/.venv/bin/python`. Muốn activate: `source backend/.venv/bin/activate`; thoát bằng `deactivate`.

## Thử lần đầu trong 15 phút

1. Bấm **Tải hỗ trợ · 720 giờ mô phỏng**. Đọc các cột và target trong tab Dữ liệu.
2. Chuyển **Huấn luyện & đánh giá**, giữ đuôi 5%, bấm **Huấn luyện model**.
3. Đọc MAE test của model và baseline. Xem bốn ô TP/FP/FN/TN; precision cao vẫn có thể bỏ sót sự cố.
4. Mở **Điểm cần kiểm tra**, chọn test và bộ lọc bỏ sót. Xem dữ liệu nguồn trước khi kết luận. Chỉ các dòng có cảnh báo mới có quy trình ghi nhận đánh giá thủ công.
5. Chọn một dòng làm đầu vào hoặc mở **Dự đoán mới**, nhập bảy đặc trưng. Kết quả lưu kèm đầu vào và fingerprint của model.
6. Tải mẫu **Tải thay đổi**, huấn luyện với cùng cấu hình và so kết quả. Validation vẫn tốt nhưng MAE test tăng mạnh.

## Có gì trong bản này?

- CSV theo giờ được kiểm schema, miền giá trị, thứ tự thời gian và quan hệ lag; không tự điền hoặc bỏ dòng lỗi.
- Chia theo thời gian, bỏ cách một dòng tại mỗi ranh giới; fit train, chọn bằng validation, báo cáo test riêng.
- Hai ứng viên hồi quy, model phát hiện bất thường, ngưỡng theo điểm train và số liệu đối chiếu nhãn.
- Biểu đồ, phân trang, lọc cảnh báo nhầm/bỏ sót, đánh giá thủ công có revision, lịch sử phiên bản và dự đoán.
- SQLite + Alembic; model artifact, hash dữ liệu, metrics và cấu hình gắn cùng một lần chạy; xuất JSON/CSV.
- Backend FastAPI tách lớp; worker huấn luyện chạy subprocess có timeout; Vue 3 + TypeScript.

## Kiểm tra

Chạy tại thư mục repo:

```bash
backend/.venv/bin/ruff check backend scripts
backend/.venv/bin/ruff format --check backend scripts
backend/.venv/bin/python -m pytest backend/tests -q
backend/.venv/bin/python -m pip check
npm --prefix frontend test
npm --prefix frontend run build
backend/.venv/bin/python scripts/evaluate.py
```

Script đánh giá dùng database tạm, thực sự chạy worker và scikit-learn trên hai mẫu; không sửa dữ liệu phiên trình duyệt. Kết quả mới ở `backend/runtime/evaluation-report.json`; bản đã kiểm trong [evaluation-snapshot.json](docs/evaluation-snapshot.json).

## Phạm vi

Chạy một API process trên máy cá nhân, không Docker hoặc hạ tầng. Cookie phiên ẩn danh không thay thế tài khoản và phân quyền triển khai thật. Chưa có multi-step forecasting, backtest nhiều cửa sổ, tự retrain, cảnh báo thời gian thực hoặc drift detector chuyên dụng. Đây là kiến trúc có phân lớp và các cơ chế kiểm soát cụ thể để học, chưa phải chứng nhận sẵn sàng vận hành production.

`backend/runtime`, môi trường ảo, `.env`, `node_modules` và `dist` được bỏ qua bởi Git. Model không được commit lên repo.
