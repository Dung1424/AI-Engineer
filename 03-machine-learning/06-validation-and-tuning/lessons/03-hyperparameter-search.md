# Bài 06.03 — Grid search, metric lựa chọn và đọc kết quả

## 1. Tham số học được vs Siêu tham số (Hyperparameter)

Để không nhầm lẫn khi tối ưu mô hình, hãy phân biệt rõ hai nhóm:

- **Tham số mô hình (Parameters):** máy tự tìm trong lúc `fit()` — ví dụ trọng số $w, b$ của Logistic Regression hay ngưỡng tách của từng nút cây.
- **Siêu tham số (Hyperparameters):** kỹ sư phải chọn **trước** khi `fit()` — ví dụ cường độ phạt `C`, `class_weight`, `max_depth`, `n_estimators`.

**Grid Search (`GridSearchCV`)** thử có hệ thống mọi tổ hợp siêu tham số trong một lưới định sẵn, chấm điểm từng tổ hợp bằng K-Fold CV, rồi chọn tổ hợp thắng cuộc theo đúng **metric nghiệp vụ**.

## 2. Đếm số lượt fit và hiểu quy ước "càng lớn càng tốt" của scikit-learn

Nếu lưới có $A$ giá trị cho siêu tham số 1, $B$ giá trị cho siêu tham số 2 và dùng $K$-fold CV:

$$\text{So luot fit fold} = A \times B \times K$$

Sau khi tìm được tổ hợp tốt nhất, nếu `refit=True` (mặc định), scikit-learn sẽ chạy thêm **1 lượt fit cuối** trên toàn bộ `train pool` với cấu hình tốt nhất đó (`best_estimator_`).

**Một điểm rất hay khiến người mới bối rối:** mọi bộ tìm kiếm trong scikit-learn (`GridSearchCV`, `RandomizedSearchCV`) đều quy ước **điểm số lớn hơn là tốt hơn** (*higher is better*). Vì sai số như `MAE` hay `RMSE` càng nhỏ càng tốt, scikit-learn gắn thêm dấu trừ phía trước:

| Metric gốc | Tên `scoring` trong scikit-learn | Ví dụ so sánh | Kết luận chọn |
| --- | --- | --- | --- |
| MAE = 3 vs MAE = 8 | `neg_mean_absolute_error` | `-3` vs `-8` | Chọn `-3` (vì `-3 > -8`, tức MAE = 3 nhỏ hơn) |
| RMSE = 5 vs RMSE = 12 | `neg_root_mean_squared_error` | `-5` vs `-12` | Chọn `-5` (RMSE = 5 nhỏ hơn) |
| PR-AUC (lệch lớp) | `average_precision` | `0.81` vs `0.74` | Chọn `0.81` |
| F1 | `f1` | `0.76` vs `0.70` | Chọn `0.76` |

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây chạy `GridSearchCV` trên `Pipeline`, thử 3 giá trị `C` × 2 lựa chọn `class_weight` × 4 fold = 24 lượt fit fold (+1 lượt refit):

```python
import numpy as np
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

X, y = make_classification(
    n_samples=320,
    n_features=10,
    n_informative=4,
    weights=[0.8, 0.2],
    random_state=42,
)

pipe = Pipeline([
    ("scaler", StandardScaler()),
    ("clf", LogisticRegression(max_iter=1000)),
])

param_grid = {
    "clf__C": [0.1, 1.0, 10.0],
    "clf__class_weight": [None, "balanced"],
}

cv = StratifiedKFold(n_splits=4, shuffle=True, random_state=42)
search = GridSearchCV(
    estimator=pipe,
    param_grid=param_grid,
    scoring="average_precision",
    cv=cv,
    return_train_score=True,
)
search.fit(X, y)

print("Cấu hình tốt nhất:", search.best_params_)
print(f"Best CV AP: {search.best_score_:.4f}")
print("\nBảng top 3 cấu hình:")
order = np.argsort(search.cv_results_["rank_test_score"])
for idx in order[:3]:
    params = search.cv_results_["params"][idx]
    val_m = search.cv_results_["mean_test_score"][idx]
    val_s = search.cv_results_["std_test_score"][idx]
    trn_m = search.cv_results_["mean_train_score"][idx]
    print(f"  {params} -> val={val_m:.4f} ± {val_s:.4f} (train={trn_m:.4f})")
```

## 4. Khi nào nên dùng `RandomizedSearchCV` thay cho `GridSearchCV`?

- **Grid Search:** phù hợp khi số tổ hợp nhỏ (dưới ~30–50 cấu hình) và bạn muốn so sánh sạch từng cặp giá trị.
- **Randomized Search:** khi có 5–8 siêu tham số (như Gradient Boosting / LightGBM / XGBoost), lưới tổ hợp bùng nổ lên hàng nghìn phép thử. Lấy mẫu ngẫu nhiên 40–60 cấu hình trong khoảng hợp lý thường tìm được điểm rất gần tối ưu với chi phí bằng một phần nhỏ.

## 5. Lỗi hay gặp ngoài thực tế

- **Quên tiền tố tên bước trong `param_grid`:** Trong `Pipeline([("clf", LogisticRegression())])`, phải viết `"clf__C"` (hai dấu gạch dưới), không phải `"C"`.
- **Dùng `accuracy` làm `scoring` cho bài toán lệch lớp:** Grid search sẽ chọn mô hình đoán toàn lớp `0` vì accuracy nhìn cao nhất, dù thực tế bỏ sót 100% ca cần xử lý.
- **Chỉ nhìn `best_score_` mà không xem bảng `cv_results_`:** Nếu cấu hình xếp thứ 2 chỉ kém `0.002` nhưng đơn giản hơn nhiều và có khoảng cách `train - val` nhỏ hơn rõ rệt, nhiều kỹ sư sẽ ưu tiên cấu hình thứ 2.

## 6. Tự kiểm tra

**06.03A.** Một grid có 3 giá trị C, 2 lựa chọn class_weight và 4 fold. Có bao nhiêu fit fold trước refit?

**06.03B.** Hai score neg_MAE là −3 và −8, chọn số nào khi muốn MAE thấp hơn?

---

**Đáp án ngắn:**

- **06.03A:** $3 \times 2 \times 4 = \mathbf{24}$ lượt fit fold (trước lượt refit cuối cùng trên toàn bộ train pool).
- **06.03B:** Chọn **−3**, vì trong quy ước `neg_MAE`, −3 ứng với $\text{MAE} = 3$, nhỏ hơn $\text{MAE} = 8$ (ứng với −8), và $-3 > -8$.

[Mục lục phần](../README.md) · [Bài trước](../../06-validation-and-tuning/lessons/02-cross-validation.md) · [Bài tiếp](../../06-validation-and-tuning/lessons/04-feature-inspection.md)
