# Bài 05.01 — Cây quyết định: chia dữ liệu bằng những câu hỏi

> **Kéo thanh trượt `max_depth` ở khung Mô phỏng “Underfit / Overfit” phía trên** từ `1` lên `10` để nhìn trực tiếp cây quá nông thì học chưa tới, còn cây quá sâu thì thuộc lòng nhiễu của Train!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

**Cây quyết định (Decision Tree)** là mô hình dễ giải thích nhất: nó tự động tìm chuỗi **câu hỏi Có/Không** chia dữ liệu thành các nhóm càng ngày càng "thuần" (chỉ chứa 1 nhãn).

- **Thước đo độ lẫn lộn — Gini Impurity:**

$$
\text{Gini} = 1 - \sum_k p_k^2
$$

| Nút dữ liệu | Tỷ lệ dương / âm | Tính Gini | Ý nghĩa |
| --- | --- | ---: | --- |
| 4 dương, 0 âm | `1.0` / `0.0` | `1 - (1² + 0²) = 0.000` | **Thuần 100%** (tốt nhất, dừng chia) |
| 3 dương, 1 âm | `0.75` / `0.25` | `1 - (0.75² + 0.25²) = 0.375` | Khá thuần |
| 2 dương, 2 âm | `0.50` / `0.50` | `1 - (0.5² + 0.5²) = 0.500` | Lẫn lộn tối đa |

## 2. Ưu điểm & Nhược điểm chí mạng của 1 cây đơn lẻ

- **Ưu điểm:** Không cần chuẩn hóa `StandardScaler`, tự bắt được quan hệ phi tuyến (`if chờ > 30p and kênh == phone`), dễ vẽ cây giải thích cho sếp.
- **Nhược điểm:** Rất dễ **Overfit** nếu thả tự do (`max_depth=None`) — chỉ cần đổi vài mẫu Train là cả cấu trúc cây đổi khác hoàn toàn! Vì vậy thực tế thường khống chế `max_depth`, `min_samples_leaf`, hoặc gom nhiều cây thành **Random Forest** (bài 05.02) và **Boosting** (bài 05.03).

## 3. Chạy thử ngay bằng Python

```python
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

# 1. Tính Gini cho nút có 3 dương, 1 âm
p_pos, p_neg = 3 / 4, 1 / 4
print("Gini(3 dương, 1 âm) =", round(1 - (p_pos**2 + p_neg**2), 4))

# 2. Thử độ sâu max_depth từ 1 đến 12
X, y = make_classification(n_samples=300, n_features=6, random_state=42)
X_tr, X_va, y_tr, y_va = train_test_split(X, y, test_size=0.3, random_state=42)
for depth in [1, 3, 5, 12]:
    tree = DecisionTreeClassifier(max_depth=depth, random_state=42).fit(X_tr, y_tr)
    print(f"depth={depth:>2} -> Train Acc={tree.score(X_tr, y_tr):.3f} | Val Acc={tree.score(X_va, y_va):.3f}")
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Chọn cây sâu nhất vì Train Accuracy đạt 100%:** Cây sâu tới từng lá chỉ chứa 1 mẫu sẽ đạt 100% trên Train nhưng Validation tụt mạnh — luôn chọn `max_depth` bằng Validation/CV.

## Tự làm

**05.01A.** Tính Gini của nút có `3` dương, `1` âm.

**05.01B.** Vì sao tăng `max_depth` làm train score tốt hơn chưa đủ để chọn cây sâu nhất?

> **Mẹo kiểm nhanh:** Câu A nhìn ngay bảng Mục 1 (`0.375`); câu B giải thích hiện tượng **Overfitting** khi cây nhớ vẹt nhiễu Train.

[Lời giải: tìm mã 05.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được Gini Impurity, đọc được luật phân nhánh của cây quyết định và biết kiểm soát `max_depth` / `min_samples_leaf`.

[Mục lục phần](../README.md) · [Bài trước](../../04-classification/lessons/05-probability-and-calibration.md) · [Bài tiếp](../../05-model-families/lessons/02-random-forests.md)
