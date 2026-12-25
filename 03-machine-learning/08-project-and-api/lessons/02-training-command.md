# Bài 08.02 — Chạy train và hiểu chính xác tập nào được dùng

## 1. Một lệnh `ticket-ml-train` thực ra đang làm những gì bên dưới?

Đừng bao giờ coi lệnh huấn luyện là một chiếc hộp đen chỉ chờ dòng chữ `Done`. Là kỹ sư ML, bạn phải đọc được **chính xác tập dữ liệu nào được dùng ở từng bước**, để chắc chắn không có một giọt thông tin nào từ `Test` rò rỉ ngược vào quá trình chọn mô hình hay chọn ngưỡng.

```mermaid
flowchart TD
    ALL["tickets.csv (960 dòng)"] -->|"Stratified split cố định seed"| SPL["Chia 3 tập tách biệt"]
    SPL --> TR["Train"]
    SPL --> VA["Validation"]
    SPL --> TE["Test (khóa kín)"]
    TR --> CV["4-fold Stratified CV<br/>trên 7 cấu hình ứng viên<br/>(7 × 4 = 28 lượt fit fold)"]
    CV --> BEST["Chọn cấu hình tốt nhất<br/>+ refit trên Train"]
    BEST --> TH["Chấm trên Validation<br/>→ Chọn threshold tối ưu"]
    TH --> REFIT["(Tùy chọn chính sách) Refit hoặc giữ model"]
    REFIT --> EVAL["Mở Test ĐÚNG 1 LẦN<br/>→ Ghi report & model card"]
    TE --> EVAL
```

## 2. Đếm số lượt fit và hiểu sự đánh đổi khi refit trên `Train + Validation`

1. **Số lượt fit trong vòng CV:** Với **7 cấu hình ứng viên** và **4 fold**, số lượt fit fold trước các lần refit là:
   $$7 \times 4 = 28 \text{ luot fit fold}$$
   Sau đó mới chạy refit cấu hình thắng cuộc trên toàn bộ tập `Train` (để tìm ngưỡng trên `Validation`).
2. **Câu hỏi cực tinh tế về `refit` trên `Train + Validation`:**
   - Sau khi bạn đã dùng mô hình fit trên `Train` để tìm ra ngưỡng `threshold = 0.38` trên tập `Validation`, nhiều người có thói quen refit lại mô hình trên `Train + Validation` để tận dụng thêm dữ liệu trước khi đóng gói.
   - **Cẩn thận:** Khi thêm dữ liệu mới và fit lại trọng số, **phân phối điểm xác suất đầu ra (`predict_proba`) có thể dịch nhẹ!** Do đó ngưỡng `0.38` chọn trước đó **KHÔNG chắc chắn giữ nguyên hoàn toàn** tính chất (Precision/Recall) sau khi refit.
   - Khi quyết định refit trên `Train + Validation`, bạn phải ghi rõ điều này trong tài liệu huấn luyện và kiểm chứng lại phân phối điểm trên tập `Test` (hoặc dùng out-of-fold probabilities để ước lượng ngưỡng).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng lại đúng luồng 3 tập (`Train / Val / Test`), đếm chính xác số lượt fit fold, chọn ngưỡng trên `Val`, rồi kiểm chứng sự thay đổi nhỏ của phân phối xác suất nếu refit trên `Train + Val`:

```python
import numpy as np
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

X, y = make_classification(
    n_samples=600, n_features=10, n_informative=5, weights=[0.75, 0.25], random_state=42
)
X_dev, X_test, y_dev, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
X_train, X_val, y_train, y_val = train_test_split(X_dev, y_dev, test_size=0.25, stratify=y_dev, random_state=42)

candidates = [0.05, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0]  # 7 cấu hình
cv = StratifiedKFold(n_splits=4, shuffle=True, random_state=42)
fit_count = 0
best_c, best_cv = None, -1.0

for c in candidates:
    pipe = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(C=c, max_iter=1000))])
    scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="average_precision")
    fit_count += len(scores)
    if scores.mean() > best_cv:
        best_cv, best_c = scores.mean(), c

print(f"Tổng số lượt fit fold (7 cấu hình x 4 fold): {fit_count}")
print(f"C tốt nhất theo CV trên Train: C={best_c} (CV AP={best_cv:.4f})")

# Refit trên Train -> tìm threshold trên Validation
model_tr = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(C=best_c, max_iter=1000))])
model_tr.fit(X_train, y_train)
val_probs = model_tr.predict_proba(X_val)[:, 1]
best_th = max(np.linspace(0.2, 0.8, 25), key=lambda t: f1_score(y_val, (val_probs >= t).astype(int)))

# So sánh xác suất trung bình trên Test: giữ model_tr vs refit trên Train+Val
model_dev = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(C=best_c, max_iter=1000))])
model_dev.fit(X_dev, y_dev)
p_tr = model_tr.predict_proba(X_test)[:, 1]
p_dev = model_dev.predict_proba(X_test)[:, 1]

print(f"Threshold chọn trên Val: {best_th:.3f}")
print(f"Test mean prob (Train only): {p_tr.mean():.4f} | AP={average_precision_score(y_test, p_tr):.4f}")
print(f"Test mean prob (Train+Val):  {p_dev.mean():.4f} | AP={average_precision_score(y_test, p_dev):.4f}")
```

## 4. Lệnh chạy thực tế trong project Chặng 3

Từ thư mục `03-machine-learning/`:

```bash
ticket-ml-train
```

Sau khi chạy xong, kiểm tra thư mục artifact đầu ra: bạn sẽ thấy đủ cả bundle mô hình, tệp cấu hình split (`split_manifest.json`), bảng metric và báo cáo lỗi.

## 5. Lỗi hay gặp ngoài thực tế

- **Quên khóa `random_state` khi chia tập:** Mỗi lần chạy lại `ticket-ml-train` ra một tập `Test` khác nhau, khiến bạn không thể so sánh công bằng phiên bản `v1` với `v2`.
- **Chọn mô hình trên `Test` rồi báo lại đúng con số đó:** Dù chỉ chọn giữa 7 cấu hình, nếu chọn trên `Test` thì điểm báo cáo đã bị thiên lệch lạc quan.

## 6. Tự kiểm tra

**08.02A.** Trong project, 7 cấu hình và 4 fold tạo bao nhiêu lượt fit fold, trước các lần refit?

**08.02B.** Sau khi chọn threshold bằng model train, refit model trên train+validation có giữ nguyên phân phối điểm chắc chắn không?

---

**Đáp án ngắn:**

- **08.02A:** $7 \times 4 = \mathbf{28}$ lượt fit fold (trước các lượt refit trên toàn bộ tập train hoặc train+validation).
- **08.02B:** **Không.** Khi refit trên thêm dữ liệu (`train + validation`), trọng số mô hình thay đổi nên phân phối xác suất đầu ra có thể dịch chuyển nhẹ; ngưỡng đã chọn trước đó không có gì đảm bảo giữ nguyên y hệt tỷ lệ Precision/Recall.

[Mục lục phần](../README.md) · [Bài trước](../../08-project-and-api/lessons/01-project-architecture.md) · [Bài tiếp](../../08-project-and-api/lessons/03-reports-and-model-card.md)
