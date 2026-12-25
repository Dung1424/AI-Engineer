# Bài 08.05 — API: từ JSON tới điểm số và nhãn

## 1. Đường đi trọn vẹn của một request `POST /predict`

Khi client gửi một bản ghi ticket dạng JSON tới dịch vụ FastAPI cục bộ (`ticket_ml.api:app`), dữ liệu đi qua đúng 5 trạm kiểm soát:

```mermaid
flowchart LR
    A["1. JSON Request<br/>(ví dụ chỉ có channel=email)"] --> B["2. Pydantic Schema<br/>(Validate kiểu & giá trị hợp lệ)"]
    B -->|"Sai giao ước"| E["422 Unprocessable Entity"]
    B -->|"Hợp lệ"| C["3. Chuyển thành 1-row DataFrame<br/>(Các trường thiếu thành NaN/None)"]
    C --> D["4. Pipeline đã nạp sẵn<br/>(Điền khuyết bằng thống kê TRAIN)"]
    D --> F["5. predict_proba + áp threshold<br/>→ HTTP 200 JSON"]
```

## 2. Hiểu đúng hai điều khi đọc response HTTP 200

### a) `HTTP 200` + `predicted_label = 1` là dự đoán xác suất, KHÔNG phải sự thật tuyệt đối

`HTTP 200` chỉ xác nhận **giao tiếp kỹ thuật thành công**: JSON hợp lệ, server không lỗi và mô hình đã tính xong điểm số. Ngay cả khi `predicted_label = 1`, đó vẫn chỉ là **ước lượng từ mô hình** (vẫn có xác suất báo nhầm — False Positive), **không đủ chứng minh** ticket thật chắc chắn cần follow-up. Vì vậy API luôn nên trả kèm:

- `probability` (điểm số liên tục, ví dụ `0.62` khác rất xa `0.97`),
- `threshold` đang áp dụng,
- `model_version` để truy vết khi có sự cố.

### b) Điều gì xảy ra khi request thiếu nhiều trường (ví dụ chỉ gửi `{"channel": "email"}`)?

Nếu schema cho phép các trường còn lại là tùy chọn (`None`), request vẫn được chấp nhận và chuyển thành một dòng dữ liệu có `NaN` ở các cột số/chuỗi bị thiếu. Khi đi qua `Pipeline`:

- Các cột số thiếu được `SimpleImputer` điền bằng **thống kê đã học và đóng băng từ tập Train** (ví dụ `median` của tập Train),
- Các cột chữ/danh mục thiếu được điền bằng giá trị mặc định/mã hóa đã học từ tập Train (và `handle_unknown="ignore"` với danh mục lạ).

Hoàn toàn **không** lấy thống kê từ các request khác và **không** tính lại median lúc đang phục vụ!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng chính xác bước nhận payload thiếu cột (`{"channel": "email"}`), đi qua `ColumnTransformer` đã fit trên tập Train và in ra kết quả dự đoán có thể kiểm chứng:

```python
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# 1. Tập Train mẫu
train_df = pd.DataFrame({
    "channel": ["email", "chat", "email", "phone", "chat", "email"],
    "response_minutes": [15.0, 95.0, 120.0, 10.0, 180.0, 20.0],
    "past_tickets": [1, 4, 5, 0, 6, 1],
})
y_train = [0, 1, 1, 0, 1, 0]

preprocess = ColumnTransformer([
    ("num", Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ]), ["response_minutes", "past_tickets"]),
    ("cat", Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("ohe", OneHotEncoder(handle_unknown="ignore")),
    ]), ["channel"]),
])

pipe = Pipeline([("prep", preprocess), ("clf", LogisticRegression())])
pipe.fit(train_df, y_train)

# 2. Request online chỉ gửi đúng channel="email", thiếu 2 cột số
request_payload = {"channel": "email", "response_minutes": None, "past_tickets": None}
req_df = pd.DataFrame([request_payload])

prob = float(pipe.predict_proba(req_df)[0, 1])
threshold = 0.50
print("Median tập Train được đóng băng:", pipe.named_steps["prep"].named_transformers_["num"].named_steps["imputer"].statistics_)
print("Response API mô phỏng:", {
    "status": 200,
    "probability": round(prob, 4),
    "predicted_label": int(prob >= threshold),
    "threshold": threshold,
})
```

## 4. Kiểm tra consistency (khớp offline – online)

Một bài test tự động bắt buộc phải có trong `project/tests/`:

1. Lấy một dòng từ `tickets.csv`, gọi `bundle.pipeline.predict_proba(...)` trực tiếp (offline).
2. Gửi đúng dòng đó dưới dạng JSON vào endpoint `POST /predict` qua `TestClient` (online).
3. Khẳng định `abs(online_prob - offline_prob) < 1e-9` và nhãn `predicted_label` trùng khớp hoàn toàn.

## 5. Lỗi hay gặp ngoài thực tế

- **Bỏ qua kiểm tra miền giá trị đầu vào:** Gửi `response_minutes = -50` vẫn ra `HTTP 200` vì Pydantic chỉ kiểm tra kiểu `float` mà quên ràng buộc `ge=0`.
- **Nạp lại file `joblib` trong mỗi request:** Đọc đĩa mỗi lần gọi `/predict` làm độ trễ tăng gấp chục lần; luôn nạp **một lần lúc khởi động** (lifespan / app state).

## 6. Tự kiểm tra

**08.05A.** HTTP 200 và predicted label=1 có đủ chứng minh ticket thật cần follow-up không?

**08.05B.** Một request chỉ có channel=email được chấp nhận trong project. Những trường thiếu lấy thống kê từ đâu?

---

**Đáp án ngắn:**

- **08.05A:** **Không.** `HTTP 200` chỉ xác nhận API xử lý kỹ thuật thành công, còn `predicted_label = 1` chỉ là dự đoán xác suất của mô hình (vẫn có thể là False Positive), không phải bằng chứng chắc chắn về sự thật nghiệp vụ.
- **08.05B:** Những trường bị thiếu lấy thống kê điền khuyết (như `median`, giá trị mặc định/mã hóa) **đã được học từ tập Train và lưu cố định trong pipeline của artifact bundle**.

[Mục lục phần](../README.md) · [Bài trước](../../08-project-and-api/lessons/04-artifacts-and-reproducibility.md) · [Bài tiếp](../../08-project-and-api/lessons/06-completion-and-next-steps.md)
