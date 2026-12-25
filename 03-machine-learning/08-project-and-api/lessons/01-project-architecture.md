# Bài 08.01 — Project tổng hợp: mỗi lớp chịu trách nhiệm gì

## 1. Từ notebook thí nghiệm sang kiến trúc hệ thống ML sạch

Một notebook chạy từ trên xuống dưới rất tiện để thử nghiệm, nhưng khi cần đóng gói thành dịch vụ dự đoán chạy lặp lại được, mọi thứ phải được tách rạch ròi theo **trách nhiệm của từng lớp (layer)**.

```mermaid
flowchart LR
    subgraph OFFLINE["Luồng Offline (Huấn luyện & Kiểm chứng)"]
        CSV["data/tickets.csv"] --> DATA["Lớp dữ liệu<br/>(Đọc & validate schema)"]
        DATA --> TRAIN["Lớp huấn luyện<br/>(Split, CV Pipeline, Threshold)"]
        TRAIN --> ART["Bundle + Reports<br/>(model.joblib, metrics, model_card)"]
    end
    subgraph ONLINE["Luồng Online (Phục vụ API)"]
        REQ["JSON Request"] --> API["Lớp API (FastAPI)<br/>(Validate input, gọi service)"]
        API --> SVC["Lớp Inference Service<br/>(Nạp bundle 1 lần, predict_proba, áp threshold)"]
        ART -.->|"Đọc lúc khởi động"| SVC
    end
```

## 2. Bảng phân vai từng lớp trong project `ticket_ml`

| Lớp (Layer) | Trách nhiệm duy nhất | Tuyệt đối KHÔNG làm gì? |
| --- | --- | --- |
| **Data / Validation** | Đọc CSV, kiểm tra cột bắt buộc, kiểu dữ liệu, chia tập `train / val / test` cố định | Không tính thống kê điền khuyết trên cả bộ rồi mới chia |
| **Training Pipeline** | Gói tiền xử lý + mô hình trong `Pipeline`, chạy CV, chọn ngưỡng trên `val`, đánh giá trên `test`, ghi report & bundle | Không khởi chạy HTTP server |
| **Artifact Bundle** | Lưu `pipeline` đã fit + `threshold` + `model_version` + metadata trong cùng một gói nhất quán | Không tách rời pipeline một nơi, threshold hardcode trong code API |
| **Inference Service** | Nạp bundle 1 lần, biến đổi payload thành DataFrame đúng cột, gọi `predict_proba` và so với `threshold` | **Không bao giờ** `fit()` lại hay tính lại median từ các request đang đến! |
| **API Route (`/predict`)** | Nhận JSON, kiểm tra giao ước đầu vào bằng Pydantic, trả kết quả + phiên bản model + HTTP status đúng | Không chứa logic ML hay công thức tiền xử lý tay |

### Vì sao project CSV này chưa có lớp Repository / Database vẫn hợp lý?

Ở giai đoạn học Chặng 3, dữ liệu là một tệp CSV tĩnh nhỏ (`960` dòng) phục vụ huấn luyện lặp lại cục bộ, và API chỉ làm nhiệm vụ suy luận không lưu trạng thái (stateless inference). Việc giữ nguyên lớp đọc tệp gọn nhẹ giúp tập trung hoàn toàn vào **tính đúng đắn của quy trình ML** (chống leakage, nhất quán offline–online, kiểm thử tự động) thay vì tạo ra các lớp trừu tượng Database thừa thãi (*over-engineering*). Khi chuyển sang hệ thống lớn cần lưu lịch sử dự đoán, người dùng hoặc audit log (như Repo 09–12), ta mới bổ sung lớp Repository + SQLite/Postgres.

## 3. Thực hành chạy thử bằng Python

Đoạn mã tối giản dưới đây minh họa ranh giới bất biến giữa **Offline Trainer** (được gọi `fit`) và **Online Predictor** (chỉ được gọi `predict_proba`):

```python
from dataclasses import dataclass
import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


@dataclass(frozen=True)
class ModelBundle:
    pipeline: Pipeline
    threshold: float
    version: str


def train_offline(X_train: np.ndarray, y_train: np.ndarray) -> ModelBundle:
    pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1000)),
    ])
    pipe.fit(X_train, y_train)
    return ModelBundle(pipeline=pipe, threshold=0.42, version="v1.0.0")


def predict_online(bundle: ModelBundle, payload_row: list[float | None]) -> dict:
    # Chỉ transform & predict_proba — TUYỆT ĐỐI không fit() ở đây!
    X_new = np.array([payload_row], dtype=float)
    prob = float(bundle.pipeline.predict_proba(X_new)[0, 1])
    return {
        "probability": round(prob, 4),
        "predicted_label": int(prob >= bundle.threshold),
        "threshold": bundle.threshold,
        "model_version": bundle.version,
    }


rng = np.random.default_rng(42)
X_tr = rng.normal(size=(120, 3))
y_tr = (X_tr[:, 0] + 0.8 * X_tr[:, 1] > 0.3).astype(int)

bundle = train_offline(X_tr, y_tr)
print("Dự đoán request đầy đủ:", predict_online(bundle, [1.2, 0.9, -0.4]))
print("Dự đoán request thiếu 1 cột:", predict_online(bundle, [1.2, np.nan, -0.4]))
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 09 (`projects/09-ml-drift-monitor`):** Tách rõ phần huấn luyện offline tạo reference profile với dịch vụ FastAPI nhận sự kiện live để đo độ trôi dữ liệu.
- **Repo 12 (`projects/12-video-analytics`):** Tách rõ lớp API (`api.py`), lớp quản lý pipeline suy luận (`service.py`), và từng engine thị giác độc lập (Traffic, Pose Fall Safety, Face Analytics) — nhờ vậy thêm chế độ Webcam trực tiếp không làm vỡ các chế độ phân tích video có sẵn.

## 5. Lỗi hay gặp ngoài thực tế

- **Training–Serving Skew (lệch giữa lúc train và lúc phục vụ):** Train dùng `StandardScaler` của scikit-learn, nhưng sang API lại viết tay công thức chia khác hoặc dùng giá trị mặc định `0` thay cho `median` lúc train — khiến kết quả online sai lệch âm thầm.
- **Tự cập nhật thống kê bằng request live:** Nếu `/predict` tự lấy median của 10 request gần nhất để điền khuyết, cùng một ticket gửi lúc sáng và lúc tối sẽ nhận hai điểm số hoàn toàn khác nhau và không thể tái lập lỗi.

## 6. Tự kiểm tra

**08.01A.** Route /predict có nên tự điền median bằng thống kê request và fit lại classifier không?

**08.01B.** Vì sao project CSV này chưa có repository/database vẫn hợp lý?

---

**Đáp án ngắn:**

- **08.01A:** **Không.** Route `/predict` chỉ được nạp pipeline đã huấn luyện sẵn và gọi suy luận (`transform` / `predict_proba`) bằng thống kê đã học từ tập train; tự tính median từ request hay `fit` lại trên đường phục vụ sẽ phá vỡ tính nhất quán, gây lệch phân phối và mất khả năng kiểm chứng.
- **08.01B:** Vì phạm vi project dùng dữ liệu CSV tĩnh nhỏ và API suy luận không trạng thái (stateless), giữ kiến trúc tối giản tránh thừa thãi (*over-engineering*) để tập trung đúng vào ranh giới sạch giữa train, artifact và serving.

[Mục lục phần](../README.md) · [Bài trước](../../07-unsupervised-learning/lessons/04-anomaly-detection.md) · [Bài tiếp](../../08-project-and-api/lessons/02-training-command.md)
