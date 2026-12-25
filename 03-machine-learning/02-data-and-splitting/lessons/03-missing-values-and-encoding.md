# Bài 02.03 — Điền thiếu, mã hóa nhóm và chuẩn hóa trong pipeline

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Thuật toán ML chỉ hiểu **con số sạch không có `NaN`**, trong khi dữ liệu ngoài đời luôn lẫn cả **cột số bị thiếu** lẫn **cột chữ (nhóm)** như `channel = "email" | "chat" | "phone"`.

Giải pháp chuẩn công nghiệp của `scikit-learn` là gói tất cả vào **`ColumnTransformer` + `Pipeline`**:

```mermaid
flowchart LR
    RAW["Bảng dữ liệu thô X"] --> NUM["Cột số: SimpleImputer(median) → StandardScaler"]
    RAW --> CAT["Cột chữ: SimpleImputer(most_frequent) → OneHotEncoder(handle_unknown='ignore')"]
    NUM --> MERGE["Gộp thành ma trận số sạch"]
    CAT --> MERGE
    MERGE --> EST["Model (LogisticRegression / Ridge / Forest)"]
```

## 2. Vì sao KHÔNG mã hóa `email=0, chat=1, phone=2` cho KNN / Linear?

Nếu gán số `email=0, chat=1, phone=2`, mô hình tuyến tính hoặc KNN sẽ hiểu nhầm rằng:
- `phone (2)` **"lớn gấp đôi"** `chat (1)`!
- Khoảng cách từ `email (0)` đến `phone (2)` **xa gấp đôi** đến `chat (1)` — hoàn toàn vô lý!

**Cách đúng là One-Hot Encoding:** tách thành 3 cột nhị phân `[is_email, is_chat, is_phone]`:
- `email` → `[1, 0, 0]`, `chat` → `[0, 1, 0]`, `phone` → `[0, 0, 1]` (mọi cặp đều cách đều nhau!).
- Luôn bật **`handle_unknown="ignore"`** để khi production xuất hiện kênh mới `"zalo"` chưa từng có lúc train, API vẫn chạy mượt không bị crash!

## 3. Chạy thử ngay bằng Python

```python
import pandas as pd
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

X_train = pd.DataFrame({
    "wait_min": [1.0, 3.0, np.nan, 9.0],
    "channel": ["email", "chat", "phone", "chat"],
})
X_new = pd.DataFrame({
    "wait_min": [np.nan],
    "channel": ["zalo"],  # Kênh mới tinh chưa có trong train!
})

prep = ColumnTransformer([
    ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), ["wait_min"]),
    ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore"))]), ["channel"]),
])

X_tr_out = prep.fit_transform(X_train)
X_new_out = prep.transform(X_new)  # CHỈ transform, dùng lại median=3.0 từ train!
print("Median đã học từ train:", prep.named_transformers_["num"].named_steps["imp"].statistics_)
print("X_new sau transform (không crash dù gặp 'zalo'):", np.round(X_new_out, 3))
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Điền thiếu bên ngoài Pipeline trước khi chia CV:** Làm rò rỉ median/mean từ tập Validation sang Train.
- **Quên `handle_unknown="ignore"`:** Chạy đẹp lúc test nhưng vừa lên production gặp 1 thành phố hay kênh mới là API văng lỗi `500`!

## Tự làm

**02.03A.** Train `[1, 3, thiếu, 9]` có median nào để điền? Vì sao không tính lại median từ một request mới?

**02.03B.** Vì sao mã nhóm `[0, 1, 2]` có thể không phù hợp KNN cho `email/chat/phone`?

> **Mẹo kiểm nhanh:** Câu A lấy trung vị của 3 số đã biết `[1, 3, 9]`; câu B giải thích lỗi mô hình tự tưởng có thứ tự lớn/nhỏ giữa `email`, `chat`, `phone`.

[Lời giải: tìm mã 02.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự dựng được `ColumnTransformer + Pipeline` xử lý cả cột số thiếu lẫn cột chữ mới lạ mà không bị rò rỉ dữ liệu.

[Mục lục phần](../README.md) · [Bài trước](../../02-data-and-splitting/lessons/02-exploring-and-validating.md) · [Bài tiếp](../../02-data-and-splitting/lessons/04-train-validation-test.md)
