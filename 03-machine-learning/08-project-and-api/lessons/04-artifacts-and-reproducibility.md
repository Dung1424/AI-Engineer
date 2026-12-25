# Bài 08.04 — Lưu pipeline, ngưỡng và phiên bản cùng nhau

## 1. Vì sao không bao giờ chỉ lưu mỗi bộ trọng số `clf`?

Một mô hình ML đưa vào sử dụng không chỉ là cái `LogisticRegression` hay `RandomForest`. Để kết quả dự đoán trên API **khớp từng chữ số thập phân** với báo cáo đánh giá offline, bạn phải đóng gói thành một **Artifact Bundle thống nhất**:

```mermaid
flowchart LR
    B["Artifact Bundle<br/>(v1.0.0)"] --> P["1. Pipeline đầy đủ<br/>(Imputer + Scaler + OneHot + TF-IDF + Classifier)"]
    B --> T["2. Threshold đã chốt<br/>(ví dụ: 0.37)"]
    B --> M["3. Metadata phiên bản<br/>(model_version, feature_names, sklearn_version, trained_at)"]
```

Điều gì xảy ra nếu bạn giữ nguyên `pipeline` đã lưu, nhưng trong code API lại quên nạp `threshold` từ bundle và để mặc định `0.5`?

- Dù `predict_proba` giống nhau 100%, **quyết định nhị phân (`0` hay `1`) đổi hàng loạt** cho mọi ticket có xác suất nằm giữa `0.37` và `0.50`!
- Kết quả: Precision, Recall và F1 thực tế của API **khác hoàn toàn** với bảng report đã nghiệm thu, khiến đội vận hành mất niềm tin vào hệ thống.

## 2. Bảo mật cực kỳ quan trọng với tệp `joblib` / `pickle`

Trong Python, `joblib.load()` bên dưới dùng cơ chế giải tuần tự hóa (`pickle`) có khả năng **thực thi mã Python tùy ý ngay trong lúc mở tệp!**

> **Quy tắc bảo mật tuyệt đối:** **KHÔNG BAO GIỜ** mở endpoint cho phép người dùng hoặc client tải lên một tệp `.joblib` / `.pkl` bất kỳ rồi server gọi `joblib.load()` trực tiếp! Đó là lỗ hổng thực thi mã từ xa (**Remote Code Execution — RCE**) mức nghiêm trọng nhất.

Cách làm an toàn ngoài production:

- Tệp `joblib` chỉ được sinh ra bởi pipeline CI/CD tin cậy, lưu trong kho artifact nội bộ (có kiểm tra checksum `SHA-256` và quyền đọc-ghi chặt chẽ).
- Khi cần trao đổi mô hình đa nền tảng an toàn hơn, cân nhắc xuất sang định dạng trọng số thuần túy như **ONNX** (như YuNet/HSEmotion trong Repo 12) hoặc **safetensors** (cho Deep Learning).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cách lưu bundle kèm `threshold`, `version`, và tự động kiểm tra tính toàn vẹn bằng mã băm `SHA-256` trước khi nạp:

```python
import hashlib
import io
import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(42)
X = rng.normal(size=(100, 3))
y = (X[:, 0] + 0.5 * X[:, 1] > 0.2).astype(int)

pipe = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression())]).fit(X, y)
bundle = {
    "pipeline": pipe,
    "threshold": 0.37,
    "model_version": "ticket-ml-2026.01",
    "feature_order": ["f1", "f2", "f3"],
}

# Ghi vào bộ nhớ đệm (tương tự lưu ra ổ đĩa) và tạo checksum SHA-256
buffer = io.BytesIO()
joblib.dump(bundle, buffer)
raw_bytes = buffer.getvalue()
digest = hashlib.sha256(raw_bytes).hexdigest()

# Khi nạp lại: xác minh checksum rồi kiểm tra khớp offline vs online
assert hashlib.sha256(raw_bytes).hexdigest() == digest, "Artifact bị thay đổi!"
loaded = joblib.load(io.BytesIO(raw_bytes))

sample = np.array([[0.35, 0.1, -0.2]])
prob = float(loaded["pipeline"].predict_proba(sample)[0, 1])
label_bundle = int(prob >= loaded["threshold"])
label_default = int(prob >= 0.50)

print(f"SHA-256 hợp lệ: {digest[:16]}... | version={loaded['model_version']}")
print(f"Xác suất={prob:.4f} -> theo bundle (th={loaded['threshold']}): {label_bundle} | nếu nhầm th=0.50: {label_default}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** Các mô hình nhận diện khuôn mặt và cảm xúc đều dùng định dạng **ONNX** cục bộ tải từ nguồn xác định trước và lưu cấu hình ngưỡng cắt (`pad_ratio`, `conf_threshold`) tập trung trong code quản lý phiên bản, không bao giờ nhận tệp `pickle` từ trình duyệt người dùng.

## 5. Lỗi hay gặp ngoài thực tế

- **Nâng cấp `scikit-learn` giữa máy train và server phục vụ:** Train bằng `scikit-learn 1.5` rồi nạp `joblib` trên server cài `1.3` có thể báo lỗi hoặc âm thầm sai kết quả. Luôn lưu `sklearn_version` trong metadata và khóa phiên bản thư viện trong `pyproject.toml` / `requirements.txt`.
- **Quên thứ tự cột đầu vào:** Khi phục vụ bằng mảng NumPy thay vì DataFrame có tên cột, chỉ cần đảo vị trí 2 cột là toàn bộ dự đoán biến thành rác.

## 6. Tự kiểm tra

**08.04A.** Vì sao giữ nguyên pipeline nhưng đổi threshold từ bundle thành 0.5 vẫn có thể làm metric API khác report?

**08.04B.** Có nên cung cấp endpoint cho client gửi một file joblib bất kỳ rồi server load trực tiếp không?

---

**Đáp án ngắn:**

- **08.04A:** Vì dù xác suất đầu ra giữ nguyên, việc đổi ngưỡng từ giá trị tối ưu trong bundle sang `0.5` làm thay đổi quyết định nhãn `0/1` cho mọi mẫu nằm giữa hai ngưỡng, kéo theo Precision, Recall và F1 của API lệch khỏi báo cáo đã đánh giá.
- **08.04B:** **Tuyệt đối không.** `joblib.load()` dựa trên `pickle`, có thể thực thi mã độc tùy ý (RCE) khi giải tuần tự hóa một tệp không tin cậy do client gửi lên.

[Mục lục phần](../README.md) · [Bài trước](../../08-project-and-api/lessons/03-reports-and-model-card.md) · [Bài tiếp](../../08-project-and-api/lessons/05-api-request-flow.md)
