# Bài 02.04 — Chia train, validation, test và stratify

> **Thử kéo thanh chia tỉ lệ ở khung Mô phỏng “Split & Leakage” phía trên** để thấy rõ cách tách 60 / 20 / 20 và vai trò riêng biệt của từng tập!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Một sai lầm phổ biến nhất của người mới là chỉ chia `Train / Test` rồi thử 20 mô hình + 50 ngưỡng trên `Test` → lúc đó `Test` đã bị biến thành tập luyện đề, điểm báo cáo bị thổi phồng!

Quy chuẩn luôn tách **3 tập riêng biệt**:

| Tập dữ liệu | Tỉ lệ phổ biến (trên 1.000 mẫu) | Được phép làm gì? |
| --- | --- | --- |
| **Train (`60%`)** | `600` mẫu | `fit()` tiền xử lý, `fit()` trọng số model, chạy K-Fold CV |
| **Validation (`20%`)** | `200` mẫu | So sánh các model, chỉnh siêu tham số, **chọn ngưỡng threshold** |
| **Test (`20%`)** | `200` mẫu | **Khóa kín!** Chỉ chấm **1 lần cuối cùng** sau khi đã chốt mọi lựa chọn |

**Cách tách `60/20/20` bằng 2 bước `train_test_split`:**
1. Tách `20%` làm **Test** → còn lại `80%` (`800` mẫu).
2. Tách `25%` của phần `80%` còn lại làm **Validation** (`0.25 × 0.80 = 20%` tổng = `200` mẫu) → còn đúng `60%` (`600` mẫu) làm **Train**!

## 2. Tại sao cần `stratify=y` và `random_state`?

- **`stratify=y`:** Với bài toán phân loại có lớp hiếm (ví dụ chỉ `10%` ticket gấp), chia ngẫu nhiên thuần có thể vô tình đẩy hết lớp hiếm vào Train khiến Test gần như không có ca dương! `stratify=y` ép tỷ lệ lớp dương ở cả 3 tập đều ~`10%`.
- **`random_state=42`:** Cố định hạt giống ngẫu nhiên để lần chạy sau chia **y hệt tập cũ** — giúp so sánh công bằng khi đổi model (seed không làm model thông minh hơn!).

## 3. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(42)
X = rng.normal(size=(1000, 4))
y = (rng.random(1000) < 0.15).astype(int)  # 15% lớp dương

X_dev, X_test, y_dev, y_test = train_test_split(X, y, test_size=0.20, stratify=y, random_state=42)
X_train, X_val, y_train, y_val = train_test_split(X_dev, y_dev, test_size=0.25, stratify=y_dev, random_state=42)

for name, yt in [("Train", y_train), ("Val  ", y_val), ("Test ", y_test)]:
    print(f"{name}: {len(yt):>4} mẫu | tỷ lệ lớp 1 = {yt.mean():.1%}")
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Báo điểm trên chính Validation sau khi đã chọn ngưỡng trên Validation:** Điểm đó bị lạc quan vì bạn vừa "chọn cái cao nhất trên chính tập ấy" — đánh giá khách quan bắt buộc phải đo lại trên tập **Test giữ kín**.

## Tự làm

**02.04A.** Có `1,000` hàng, tách `20%` test rồi `25%` phần còn lại làm validation. Kích thước ba tập là bao nhiêu?

**02.04B.** Dùng validation để chọn threshold rồi báo score trên validation như một đánh giá độc lập cuối có đúng không?

> **Mẹo kiểm nhanh:** Câu A đối chiếu ngay output khối Python phía trên (`600 / 200 / 200`); câu B nhớ tập đã tham gia chọn cấu hình không còn độc lập.

[Lời giải: tìm mã 02.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự chia đúng `Train / Validation / Test` có `stratify=y`, kiểm tra không trùng ID giữa các tập và giữ tuyệt đối sạch tập Test.

[Mục lục phần](../README.md) · [Bài trước](../../02-data-and-splitting/lessons/03-missing-values-and-encoding.md) · [Bài tiếp](../../02-data-and-splitting/lessons/05-leakage-time-and-groups.md)
