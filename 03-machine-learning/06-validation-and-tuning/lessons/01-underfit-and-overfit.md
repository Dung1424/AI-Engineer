# Bài 06.01 — Underfit, overfit và khoảng cách train/validation

## 1. Trực giác trước khi vào chi tiết

Hãy tưởng tượng hai cách ôn thi:

- **Underfit (học vẹt quá sơ sài):** chỉ nhớ đúng 1 quy tắc "hễ thấy ticket có chữ lỗi là ưu tiên cao". Cả đề ôn (train) lẫn đề thi thử (validation) đều đạt điểm thấp.
- **Overfit (học thuộc lòng đề cũ):** ghi nhớ từng dấu phẩy của 500 ticket cũ. Đề ôn đạt 100 điểm, nhưng gặp ticket mới viết khác một chút thì tụt điểm thê thảm.

> **Kéo thử trực tiếp ở Phòng thí nghiệm ML bên trên:** mở tab **Underfit / Overfit**, tăng dần độ phức tạp mô hình để thấy đường cong ôm sát điểm nhiễu và khoảng cách `Train vs Validation` giãn rộng ngay trước mắt.

```mermaid
flowchart LR
    A["Độ phức tạp thấp<br/>(depth=1)"] -->|"Train yếu & Val yếu"| B["Underfit<br/>(High Bias)"]
    C["Độ phức tạp vừa<br/>(depth=4)"] -->|"Train tốt & Val tốt nhất"| D["Vùng cân bằng<br/>(Good Fit)"]
    E["Độ phức tạp quá cao<br/>(depth không giới hạn)"] -->|"Train 1.00 & Val tụt"| F["Overfit<br/>(High Variance)"]
```

## 2. Đọc bảng so sánh Train vs Validation

Giả sử bạn thử ba cấu hình cây quyết định (`DecisionTreeClassifier`) trên cùng bộ phân loại ticket:

| Cấu hình mô hình | Train F1 | Validation F1 | Khoảng cách (Gap) | Chẩn đoán nhanh |
| --- | ---: | ---: | ---: | --- |
| `max_depth = 1` | 0.55 | 0.53 | 0.02 | **Underfit**: mô hình quá đơn giản để bắt quy luật |
| `max_depth = 4` | 0.78 | 0.72 | 0.06 | **Cân bằng tốt nhất** trong 3 phương án |
| `max_depth = None` (không giới hạn) | 1.00 | 0.60 | 0.40 | **Overfit nặng**: thuộc lòng nhiễu tập train |

Ba nguyên tắc khi nhìn bảng:

1. **Không bao giờ chọn mô hình chỉ vì Train cao.** Một cây không giới hạn độ sâu hầu như luôn đạt Train F1 gần `1.00`, nhưng vô dụng trên dữ liệu mới.
2. **Khoảng cách lớn (`Train - Val = 0.40`) báo hiệu High Variance.** Cách sửa thường là siết regularization (`max_depth`, `min_samples_leaf`, tăng `C` ngược lại thành nhỏ hơn với Logistic/SVM), giảm feature nhiễu hoặc thu thêm dữ liệu.
3. **Train và Val cùng yếu (`0.55` vs `0.53`) báo hiệu High Bias — nhưng CHƯA đủ để kết luận thiếu dữ liệu.** Có thể bạn đang thiếu feature quan trọng, chọn họ mô hình quá yếu (tuyến tính cho bài toán phi tuyến), regularization quá gắt, hoặc nhãn bị nhiễu.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây quét `max_depth` từ `1` đến `12` trên dữ liệu giả lập có nhiễu và in ra khoảng cách `train_f1 - val_f1`:

```python
import numpy as np
from sklearn.datasets import make_classification
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = make_classification(
    n_samples=600,
    n_features=12,
    n_informative=5,
    n_redundant=3,
    flip_y=0.12,
    random_state=42,
)
X_train, X_val, y_train, y_val = train_test_split(
    X, y, test_size=0.3, stratify=y, random_state=42
)

print(f"{'depth':>6} | {'train_f1':>8} | {'val_f1':>8} | {'gap':>6}")
print("-" * 38)
for depth in [1, 2, 4, 6, 10, None]:
    clf = DecisionTreeClassifier(max_depth=depth, random_state=42)
    clf.fit(X_train, y_train)
    train_f1 = f1_score(y_train, clf.predict(X_train))
    val_f1 = f1_score(y_val, clf.predict(X_val))
    label = str(depth) if depth is not None else "None"
    print(f"{label:>6} | {train_f1:8.3f} | {val_f1:8.3f} | {train_f1 - val_f1:6.3f}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 08 (`projects/08-aiops-log-anomaly`) & Repo 09 (`projects/09-ml-drift-monitor`):** Khi model overfit theo khung giờ hoặc một nhóm server cũ, chỉ số trên tập huấn luyện rất đẹp nhưng ra thực tế sẽ báo giả liên tục khi traffic đổi nhịp.
- **Repo 12 (`projects/12-video-analytics`):** Nếu tinh chỉnh ngưỡng vận tốc hay góc ngã khớp đúng 100% với 1 clip mẫu (overfit theo 1 góc camera), sang camera góc rộng khác hệ thống sẽ bỏ sót ngay.

## 5. Lỗi hay gặp ngoài thực tế

- **Cắm đầu đi thu thêm dữ liệu khi đang Underfit:** Nếu mô hình chỉ là cây `depth=1`, có tăng gấp 10 lần số dòng thì đường biên vẫn chỉ cắt đúng 1 nhát — kết quả gần như đứng yên.
- **Nhầm lẫn "nhìn Validation nhiều lần" là an toàn:** Nếu bạn thử 200 cấu hình trên cùng một tập Validation nhỏ, chính bạn đã làm mô hình *overfit vào Validation*. Đó là lý do bài tiếp theo ta cần **Cross-Validation**.

## 6. Tự kiểm tra

**06.01A.** Trong bảng trên, cây nào được chọn nếu chỉ tối đa validation F1 trong ba phương án?

**06.01B.** Train và validation cùng yếu có đủ để kết luận chắc chắn thiếu dữ liệu không?

---

**Đáp án ngắn:**

- **06.01A:** Chọn cây `max_depth = 4` vì đạt Validation F1 cao nhất (`0.72` so với `0.53` và `0.60`), đồng thời khoảng cách train–val nhỏ (`0.06`).
- **06.01B:** **Không.** Cả hai cùng yếu mới cho thấy hiện tượng underfit / thiếu tín hiệu học được; nguyên nhân có thể là mô hình quá đơn giản, thiếu feature hữu ích, regularization quá mạnh, hoặc nhãn bị nhiễu — thu thêm dữ liệu chưa chắc giải quyết được.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/06-naive-bayes.md) · [Bài tiếp](../../06-validation-and-tuning/lessons/02-cross-validation.md)
