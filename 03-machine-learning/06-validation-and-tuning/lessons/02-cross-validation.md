# Bài 06.02 — Cross-validation và pipeline trong từng fold

## 1. Vì sao một lần chia Train/Val chưa đủ tin cậy?

Khi bộ dữ liệu chỉ có vài trăm hoặc vài nghìn mẫu, kết quả trên **một** tập validation duy nhất phụ thuộc khá mạnh vào may rủi: lỡ vài ca khó rơi hết vào tập validation thì điểm tụt; rơi vào train thì điểm đẹp bất thường.

**K-Fold Cross-Validation (CV)** giải quyết bằng cách chia `train pool` thành $K$ phần (fold) xấp xỉ nhau, rồi xoay vòng $K$ lần:

- Mỗi lượt dùng $K - 1$ fold để `fit` và **1 fold còn lại** để chấm điểm.
- Cuối cùng tổng hợp **trung bình ± độ lệch chuẩn** trên cả $K$ lượt, giúp thấy cả **mức điểm** lẫn **độ ổn định**.

> **Xem trực tiếp ở Phòng thí nghiệm ML bên trên:** mở tab **K-Fold CV**, đổi số fold ($K$) để thấy cách từng fold xoay vòng làm tập chấm điểm mà không chạm vào tập `Test` khóa kín.

```mermaid
flowchart TD
    P["Train Pool (ví dụ 20 mẫu, 5-fold)"] --> F1["Lượt 1: Fit 16 mẫu | Chấm Fold 1 (4 mẫu)"]
    P --> F2["Lượt 2: Fit 16 mẫu | Chấm Fold 2 (4 mẫu)"]
    P --> F3["Lượt 3: Fit 16 mẫu | Chấm Fold 3 (4 mẫu)"]
    P --> F4["Lượt 4: Fit 16 mẫu | Chấm Fold 4 (4 mẫu)"]
    P --> F5["Lượt 5: Fit 16 mẫu | Chấm Fold 5 (4 mẫu)"]
    F1 & F2 & F3 & F4 & F5 --> AGG["Báo cáo Mean ± Std trên 5 lượt"]
```

## 2. Luật sống còn: Pipeline phải nằm TRONG từng fold

Sai lầm phổ biến nhất của người mới là:

1. `scaler.fit_transform(X_train_pool)` trước (hoặc `SimpleImputer.fit_transform`, `TfidfVectorizer.fit_transform`).
2. Rồi mới gọi `cross_val_score(clf, X_scaled, y)`.

Cách này **làm rò rỉ dữ liệu (data leakage)** vào ngay fold chấm điểm! Vì `mean` và `std` (hoặc từ điển TF-IDF, median điền khuyết) đã nhìn trước dữ liệu của fold chấm điểm.

**Cách đúng duy nhất:** bọc toàn bộ tiền xử lý + mô hình vào `sklearn.pipeline.Pipeline`, rồi truyền `Pipeline` đó vào `cross_val_score` hoặc `GridSearchCV`. Khi ấy ở mỗi lượt fold, scikit-learn tự động:

- `fit_transform` chỉ trên $K - 1$ fold huấn luyện,
- chỉ gọi `transform` (không fit lại!) trên fold chấm điểm.

| Loại bài toán | Bộ chia CV nên dùng | Lý do |
| --- | --- | --- |
| Phân loại lệch lớp | `StratifiedKFold` | Giữ nguyên tỷ lệ lớp `1/0` ở mọi fold |
| Hồi quy thông thường | `KFold(shuffle=True)` | Phân phối mẫu đều giữa các fold |
| Nhiều dòng thuộc cùng 1 khách hàng / 1 phiên | `GroupKFold` | Không để cùng 1 khách hàng vừa ở train vừa ở val |
| Chuỗi thời gian (log, doanh thu) | `TimeSeriesSplit` | Chỉ train quá khứ để chấm tương lai |

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để so sánh điểm CV khi gói `Pipeline` đúng chuẩn (không rò rỉ):

```python
import numpy as np
from sklearn.datasets import make_classification
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

X, y = make_classification(
    n_samples=300,
    n_features=10,
    n_informative=4,
    weights=[0.75, 0.25],
    random_state=42,
)
# Giả lập 10% ô bị thiếu dữ liệu
rng = np.random.default_rng(42)
missing_mask = rng.random(X.shape) < 0.10
X[missing_mask] = np.nan

pipe = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler()),
    ("clf", LogisticRegression(max_iter=1000)),
])

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scores = cross_val_score(pipe, X, y, cv=cv, scoring="average_precision")

print("Điểm Average Precision từng fold:", np.round(scores, 4))
print(f"Trung bình: {scores.mean():.4f} ± {scores.std():.4f}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Project cuối Chặng 3 (`ticket-ml-train`):** Toàn bộ `ColumnTransformer` (median imputer + OneHot + TF-IDF) được đặt bên trong `Pipeline` trước khi chạy 4-fold `StratifiedKFold`, đảm bảo bộ từ vựng TF-IDF ở mỗi fold không bao giờ "nhìn trộm" văn bản của fold chấm.
- **Repo 08 (`projects/08-aiops-log-anomaly`) & Repo 09 (`projects/09-ml-drift-monitor`):** Dữ liệu log đi theo trục thời gian, nên luôn dùng chia theo thời gian thay vì trộn ngẫu nhiên `KFold` — nếu trộn ngẫu nhiên, mô hình sẽ "biết trước tương lai" từ log cách đó vài giây.

## 5. Lỗi hay gặp ngoài thực tế

- **Chọn feature trước rồi mới chạy CV:** Nếu bạn dùng toàn bộ dữ liệu để chọn top 10 feature tương quan nhất với $y$ rồi mới chạy 5-fold CV, điểm CV sẽ cao giả tạo (có thể ảo lên 0.85 ngay cả trên nhiễu ngẫu nhiên!).
- **Chỉ nhìn Mean, bỏ qua Std:** Mô hình A đạt `0.78 ± 0.01`, mô hình B đạt `0.79 ± 0.09`. Ngoài production, mô hình A thường đáng tin hơn nhiều.

## 6. Tự kiểm tra

**06.02A.** Có 20 mẫu và 5-fold cơ bản. Mỗi lượt fit/chấm bao nhiêu mẫu?

**06.02B.** Fit StandardScaler trên toàn bộ train pool rồi CV classifier có giữ hoàn toàn fold chấm riêng không?

---

**Đáp án ngắn:**

- **06.02A:** Mỗi fold có $20 / 5 = 4$ mẫu. Do đó mỗi lượt dùng **16 mẫu để fit** và **4 mẫu để chấm điểm** (lặp lại 5 lượt).
- **06.02B:** **Không.** Khi `StandardScaler` đã `fit` trên toàn bộ train pool, giá trị trung bình và độ lệch chuẩn của fold chấm điểm đã bị trộn vào bước chuẩn hóa, gây rò rỉ thông tin (leakage). Cần đưa `StandardScaler` vào bên trong `Pipeline` để fit riêng trong từng fold.

[Mục lục phần](../README.md) · [Bài trước](../../06-validation-and-tuning/lessons/01-underfit-and-overfit.md) · [Bài tiếp](../../06-validation-and-tuning/lessons/03-hyperparameter-search.md)
