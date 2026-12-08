# Project học ML — Dự báo ticket cần theo dõi

Tại thời điểm tạo ticket, dự đoán khả năng ticket sẽ cần theo dõi tiếp. Đầu vào gồm độ dài tin nhắn, số lần liên hệ trước đó, kênh và hạng khách. Nhãn `needs_follow_up` là kết quả chỉ biết sau đó, không đưa vào đặc trưng.

Toàn bộ CSV là **giả lập** để học quy trình. Project không đọc nội dung tin nhắn, không dùng database và không có giao diện web riêng; FastAPI cung cấp trang thử API tại `/docs`. Kiến trúc được tách theo trách nhiệm để bạn thấy đường đi của dữ liệu.

## Các lớp làm gì

| File trong `src/ticket_ml/` | Trách nhiệm | Không đặt vào đây |
| --- | --- | --- |
| `config.py` | Tên cột, seed, phiên bản và đường dẫn mặc định. | Mật khẩu hoặc bước fit. |
| `data.py` | Đọc/kiểm tra CSV, chia train/validation/test. | Chọn model theo test score. |
| `preprocessing.py` | Tạo imputer, scaler, one-hot và pipeline. | Fit trước khi chia hoặc ngoài CV fold. |
| `evaluation.py` | Lấy score lớp 1, tính metric, chọn threshold từ dữ liệu được truyền vào. | Tự lấy dữ liệu test để tối ưu. |
| `training.py` | Điều phối fit, CV/search, chọn threshold, chấm test và lưu kết quả. | Xử lý HTTP request. |
| `reporting.py` | Xuất JSON, bảng lỗi, model card và đồ thị. | Thay đổi tham số model. |
| `artifacts.py` | Lưu/nạp bundle và kiểm tra giao ước phiên bản. | Nhận model upload từ người dùng. |
| `schemas.py` | Kiểu và miền giá trị request/response. | Đọc CSV hoặc train. |
| `service.py` | Nạp bundle, lập DataFrame đúng cột, predict và áp threshold. | Tự học sau mỗi request. |
| `api.py` | Lifespan nạp service một lần; route và mã HTTP. | Công thức preprocessing riêng khác lúc train. |
| `learning.py` | Helper đọc/chia dữ liệu cho lab trong chặng. | Luồng phục vụ HTTP. |

`tests/` kiểm tra hành vi giữa các lớp. `pyproject.toml` khai báo package, thư viện và lệnh `ticket-ml-train`. Các file không phải lớp Python đều có thể là một module trách nhiệm riêng; không cần tạo class chỉ để có tên “layer”.

## Luồng huấn luyện và kiểm chứng

CSV đi qua kiểm tra hợp đồng dữ liệu rồi chia stratified 60/20/20 với seed 42: 576 train, 192 validation, 192 test. Dữ liệu này giả lập các ticket độc lập. Với nhiều ticket của cùng khách hoặc bài toán thời gian, phải đổi cách chia trước khi tin kết quả.

Trên **train**, GridSearchCV thử 3 cấu hình logistic regression và 4 cấu hình random forest, mỗi cấu hình 4 fold. Trong mỗi fold, cả imputer/scaler/encoder chỉ fit trên phần train của fold. Chọn họ model và cấu hình theo AP trung bình CV, rồi giữ bản refit trên toàn bộ 576 hàng train. Có 28 lần fit theo fold, cộng hai lần refit cấu hình tốt nhất của từng họ.

Trên **validation**, thử 13 threshold từ 0.2 tới 0.8. Chọn F1 cao nhất; hòa thì chọn precision cao hơn, rồi threshold lớn hơn. Đây là tiêu chí minh họa; sản phẩm thật có thể chọn recall tối thiểu hoặc chi phí lỗi. Baseline `DummyClassifier(strategy="prior")` cũng fit trên train và chọn threshold riêng trên validation.

Sau khi chốt model và threshold mới **chấm test**. Project không refit thêm trên train+validation, vì khi đó phân bố score có thể đổi và threshold cũ cần được xem xét lại. Lưu chính pipeline và threshold vừa đánh giá. Report còn có score train để soi overfit; score đó không dùng thay kết quả test.

## Cài và chạy train

Thực hiện [00-setup](../00-setup/README.md) trước. Tất cả lệnh sau chạy từ thư mục **03-machine-learning**, không phải thư mục project:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/03-machine-learning
source .venv/bin/activate
ticket-ml-train
```

Cùng lệnh qua module:

```bash
python -m ticket_ml.training
```

Muốn chỉ định nơi đọc/lưu:

```bash
ticket-ml-train --data data/tickets.csv --output outputs/my-run
```

Chạy lại ghi đè vào thư mục output đã chọn; dùng thư mục mới nếu muốn giữ nhiều lần thử. Lệnh train không tạo lại CSV. `build_datasets.py` dùng seed để tái tạo dữ liệu khi cần, còn [data dictionary](../data/README.md) mô tả các cột và giới hạn. Tham số mặc định dựa vào vị trí checkout editable; khi đóng gói triển khai hãy truyền đường dẫn dữ liệu và artifact rõ ràng.

## Các file kết quả

Mặc định nằm trong `03-machine-learning/outputs/ticket-capstone/`:

| File | Mở để biết gì |
| --- | --- |
| `report.json` | Cấu hình đã chọn, toàn bộ CV candidates, threshold, metric, kích thước tập, phiên bản, SHA-256 CSV. |
| `errors.csv` | Các mẫu test sai, score và nhãn dự đoán; bắt đầu phân tích từ vài hàng cụ thể. |
| `slice_metrics.csv` | Kết quả theo kênh, kèm số lượng; nhóm nhỏ không cho kết luận chắc chỉ nhờ một tỷ lệ. |
| `split_manifest.csv` | Ticket nào thuộc tập nào để kiểm chứng phép chia. |
| `model_card.md` | Mục đích, dữ liệu, giới hạn và cách lựa chọn. |
| `model.joblib` | Bundle gồm pipeline, threshold, tên cột và phiên bản. |
| `validation_thresholds.png` | Precision/recall/F1 trên validation khi đổi threshold. |
| `test_confusion_matrix.png` | Số mẫu đúng/sai trên test của phương án đã chốt. |

Trong lần kiểm chứng được ghi ở [ENVIRONMENT.md](../ENVIRONMENT.md), model chọn là logistic regression, threshold 0.40 và có 40 lỗi test. Các số này minh họa cách đọc báo cáo trên CSV giả lập; chúng không đại diện khả năng xử lý ticket khách hàng thật.

Nếu dùng test errors để nảy ý sửa feature/model, coi đó là một vòng phát triển mới. Không tiếp tục thử trên cùng test rồi báo nó như đánh giá độc lập chưa từng xem.

## Luồng dự đoán qua API

```mermaid
sequenceDiagram
    participant U as Người gọi
    participant A as API và schema
    participant S as PredictionService
    participant P as Pipeline đã fit
    Note over A,S: Khởi động: nạp bundle một lần
    U->>A: POST /predict và JSON
    alt Sai kiểu hoặc miền giá trị
        A-->>U: 422
    else Chưa có model
        A-->>U: 503
    else Hợp lệ và sẵn sàng
        A->>S: PredictionRequest
        S->>P: DataFrame đúng cột
        P-->>S: Score lớp 1
        S->>S: So score với threshold
        S-->>A: Response kèm phiên bản
        A-->>U: 200 và JSON
    end
```

Pipeline chỉ **transform rồi predict**, giữ thống kê đã học lúc train. Giá trị thiếu được điền bằng thống kê train đã lưu. Gửi thêm request không thay đổi file model hoặc trọng số.

## Chạy API và thử request

Train xong, chạy:

```bash
python -m uvicorn ticket_ml.api:app --host 127.0.0.1 --port 8001
```

Mở http://127.0.0.1:8001/docs để thử trực tiếp. Hoặc từ Terminal thứ hai:

```bash
curl http://127.0.0.1:8001/health
curl -X POST http://127.0.0.1:8001/predict \
  -H 'Content-Type: application/json' \
  -d '{"message_length":280,"previous_contacts":2,"channel":"email","customer_tier":"standard"}'
```

Response có `needs_follow_up` (0/1), `predicted_probability` (score ước lượng lớp 1), `threshold` và `model_version`. Nhãn bằng 1 khi score **lớn hơn hoặc bằng** threshold. Score chưa qua kiểm chứng calibration; không diễn giải một score 0.8 thành bảo đảm “80% chính xác”.

Request nhận số nguyên đúng kiểu; chuỗi `"280"` và boolean cho cột số bị từ chối. Trường có thể bỏ qua hoặc `null`, nhưng cần ít nhất một đặc trưng có giá trị. Cột lạ, category ngoài giao ước, số âm hoặc quá miền nhận 422. `message_length` nhận 1–10000, `previous_contacts` nhận 0–20; đây là miền hợp đồng API rộng hơn miền train. Giá trị hợp lệ nhưng xa miền train vẫn có thể cho dự đoán kém.

Encoder có `handle_unknown="ignore"` ở mức pipeline để không vỡ với dữ liệu lạ trong thí nghiệm. API vẫn giới hạn category theo hợp đồng công khai; không âm thầm chấp nhận mọi chuỗi. Xem [schemas.py](src/ticket_ml/schemas.py).

`GET /health` trả 200 khi đã có service; trả 503 nếu thiếu file model lúc khởi động. Tạo file model sau đó cần khởi động lại API. Bundle sai phiên bản/giao ước hoặc hỏng làm khởi động thất bại để người vận hành sửa trước khi phục vụ. Dừng server bằng **Ctrl+C**.

Muốn nạp artifact khác, đặt đường dẫn trước khi khởi động:

```bash
export TICKET_ML_ARTIFACT="$PWD/outputs/my-run/model.joblib"
python -m uvicorn ticket_ml.api:app --host 127.0.0.1 --port 8001
```

Chỉ nạp joblib do bạn hoặc nguồn tin cậy tạo: cơ chế pickle có thể thực thi mã khi load. Metadata được kiểm tra **sau** khi load, không biến file lạ thành an toàn. Giữ cùng môi trường và phiên bản scikit-learn khi nạp; không có route upload model.

## Kiểm tra project

Từ thư mục chặng:

```bash
python -m pytest project/tests -q
```

Test kiểm tra dữ liệu sai, tập chia không trùng, thống kê preprocessing chỉ từ train, ngưỡng không đổi khi chỉ sửa nhãn test, báo cáo truy vết được, artifact khớp giao ước, dự đoán API bằng offline, đầu vào sai và model thiếu. Tests dùng client trong tiến trình, không cần mở cổng mạng.

Đây là project học có luồng đầy đủ từ CSV tới API cục bộ. Khi triển khai thật còn cần quyền truy cập, kiểm soát tài nguyên, logging/monitoring, đánh giá trên dữ liệu thật, rollback và quy trình cập nhật model; chặng triển khai sẽ đi các phần đó. Không cần tạo database/repository layer khi project chưa có nghiệp vụ lưu bản ghi vào database.

[Học các bài dẫn giải project](../08-project-and-api/README.md) · [Mục lục chặng](../README.md)
