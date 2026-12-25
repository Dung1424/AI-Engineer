# Bài 05.02 — Random Forest: nhiều cây và giảm phụ thuộc một lần học

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một cây quyết định đơn lẻ giống 1 chuyên gia dễ cực đoan. **Random Forest** áp dụng trí tuệ đám đông (**Bagging**): trồng **nhiều cây độc lập song song** rồi lấy **trung bình xác suất / dự đoán**!

```mermaid
flowchart TD
    D["Tập Train gốc"] --> B1["Lấy mẫu có hoàn lại #1 + chọn ngẫu nhiên tập cột"]
    D --> B2["Lấy mẫu có hoàn lại #2 + chọn ngẫu nhiên tập cột"]
    D --> B3["Lấy mẫu có hoàn lại #K + chọn ngẫu nhiên tập cột"]
    B1 --> T1["Cây 1: p = 0.1"]
    B2 --> T2["Cây 2: p = 0.4"]
    B3 --> T3["Cây 3: p = 0.7"]
    T1 --> AVG["Trung bình = (0.1+0.4+0.7)/3 = 0.40 → Nhãn 0 (với ngưỡng 0.5)"]
    T2 --> AVG
    T3 --> AVG
```

- **Dùng trực tiếp ở Repo 09 (`Mây Signals`):** `RandomForestRegressor` là 1 trong 4 ứng viên đua trực tiếp trên chuỗi tải hệ thống và thắng đẹp trên bộ `flash-sale-incidents`!
- **Tại sao mạnh?** Giảm mạnh **phương sai (Variance / Overfit)** so với 1 cây đơn mà hầu như không cần tinh chỉnh cầu kỳ hay chuẩn hóa thang đo.

## 2. Chạy thử ngay bằng Python

```python
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier

X, y = make_classification(n_samples=400, n_features=8, flip_y=0.1, random_state=42)
X_tr, X_va, y_tr, y_va = train_test_split(X, y, test_size=0.3, random_state=42)

single = DecisionTreeClassifier(random_state=42).fit(X_tr, y_tr)
forest = RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42).fit(X_tr, y_tr)

print(f"1 Cây đơn     -> Train={single.score(X_tr, y_tr):.3f} | Val={single.score(X_va, y_va):.3f}")
print(f"Random Forest -> Train={forest.score(X_tr, y_tr):.3f} | Val={forest.score(X_va, y_va):.3f}")
```

## 3. Cạm bẫy hay gặp ngoài thực tế

- **Tưởng trồng 100 cây là tự tạo thêm 100 lần dữ liệu độc lập:** Sai! Cả 100 cây đều rút lại (*bootstrap*) từ **đúng 1 tập Train ban đầu** — nếu tập Train gốc thiếu thông tin hoặc lệch mẫu, tăng `n_estimators` lên 1.000 cũng không tạo thêm dữ liệu mới!
- **Quên rằng Random Forest tốn RAM và dung lượng file `.joblib` hơn Linear/Logistic** khi trồng quá nhiều cây sâu.

## Tự làm

**05.02A.** Ba cây cho xác suất `0.1, 0.4, 0.7`. Điểm trung bình và nhãn theo ngưỡng repo `0.5` là gì?

**05.02B.** Có `100` cây thì dữ liệu train có tự tăng thành `100` lần số quan sát độc lập không?

> **Mẹo kiểm nhanh:** Câu A nhìn ngay nút cuối trong sơ đồ Mermaid ở Mục 1 (`0.40 < 0.5 → nhãn 0`); câu B đối chiếu Cạm bẫy 1.

[Lời giải: tìm mã 05.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Hiểu cơ chế Bootstrap + chọn cột ngẫu nhiên của Random Forest và lý do nó ổn định hơn 1 cây đơn lẻ.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/01-decision-trees.md) · [Bài tiếp](../../05-model-families/lessons/03-gradient-boosting.md)
