# Bài 04.01 — Logistic regression: từ điểm số tới lớp

> **Thử kéo thanh trượt `Threshold` ở khung Mô phỏng phía trên** để thấy rõ sự tách biệt giữa **điểm xác suất mô hình trả về** (`0.00 → 1.00`) với **quyết định gán nhãn cuối cùng** (`0` hay `1`)!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Dù tên gọi có chữ "Regression", **Logistic Regression** là thuật toán **Phân loại** chuẩn mực nhất trong ngành AI. Cách hoạt động chỉ gồm đúng 2 bước cực gọn:

```mermaid
flowchart LR
    X["Đặc trưng X"] -->|"1. Điểm thô z = X·w + b (-∞ .. +∞)"| Z["Logit z"]
    Z -->|"2. Ép qua hàm Sigmoid σ(z) = 1 / (1 + e⁻ᶻ)"| P["Điểm p ∈ (0, 1)"]
    P -->|"3. So ngưỡng (ví dụ p ≥ 0.5)"| Y["Nhãn quyết định 0 hoặc 1"]
```

$$
p = \sigma(z) = \frac{1}{1 + e^{-z}}
$$

- Khi $z = 0$: $\sigma(0) = \frac{1}{1 + 1} = \mathbf{0.5}$.
- Khi $z$ rất dương (`+5`): $p \approx 0.993$ (nghiêng mạnh về lớp `1`).
- Khi $z$ rất âm (`-5`): $p \approx 0.007$ (nghiêng mạnh về lớp `0`).

## 2. Chạy thử ngay bằng Python

```python
import math
import numpy as np
from sklearn.linear_model import LogisticRegression

sigmoid = lambda z: 1.0 / (1.0 + math.exp(-z))
for z in [-3.0, 0.0, 2.0]:
    print(f"z = {z:4.1f} -> sigmoid(z) = {sigmoid(z):.4f}")

X = np.array([[1.0], [2.0], [3.0], [7.0], [8.0], [9.0]])
y = np.array(["normal", "normal", "normal", "urgent", "urgent", "urgent"])
clf = LogisticRegression().fit(X, y)

# LUÔN kiểm tra clf.classes_ trước khi lấy cột xác suất!
print("Thứ tự cột classes_:", clf.classes_.tolist())
probs = clf.predict_proba([[5.5]])[0]
for label, p in zip(clf.classes_, probs):
    print(f"  P({label}) = {p:.3f}")
```

## 3. Cạm bẫy hay gặp ngoài thực tế

- **Mặc định cột `[:, 1]` luôn là lớp bạn muốn mà không đọc `model.classes_`:** `scikit-learn` sắp xếp `classes_` theo thứ tự chữ cái/số tăng dần — nếu nhãn là chuỗi `"normal"` / `"urgent"` hoặc `["yes", "no"]`, đoán bừa chỉ số cột có thể làm đảo ngược 100% dự đoán!
- **Tối ưu bằng Cross-Entropy (Log-Loss), không dùng MSE:** Logistic Regression tối ưu hàm phạt $-\ln(p)$ bạn đã học ở Chặng 2 để phạt mạnh khi đoán sai tự tin.

## Tự làm

**04.01A.** Tính `sigmoid` khi `z=0`. Nếu ngưỡng repo dùng `p ≥ 0.5`, nhãn là gì?

**04.01B.** Vì sao nên đọc `classes_` trước khi lấy một cột `predict_proba`?

> **Mẹo kiểm nhanh:** Câu A: $e^0 = 1 \Rightarrow 1/(1+1) = 0.5$, với điều kiện `p >= 0.5` nhãn là `1`; câu B đối chiếu cạm bẫy ở Mục 3.

[Lời giải: tìm mã 04.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải thích gọn quy trình `z = X·w + b → Sigmoid → p → Ngưỡng`, biết luôn kiểm tra `classes_` khi đọc `predict_proba`.

[Mục lục phần](../README.md) · [Bài trước](../../03-regression/lessons/05-regression-metrics.md) · [Bài tiếp](../../04-classification/lessons/02-confusion-matrix.md)
