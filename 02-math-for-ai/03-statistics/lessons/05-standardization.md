# Bài 03.05 — Chuẩn hóa: fit trên train, áp dụng lại lúc dự đoán

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

**Chuẩn hóa Z-score** đổi mọi cột đặc trưng về cùng một thước đo chung — cho biết **một giá trị đang cao hơn hay thấp hơn trung bình bao nhiêu lần độ lệch chuẩn ($\sigma$)**:

$$
z = \frac{x - \mu_{\text{train}}}{\sigma_{\text{train}}}
$$

- `z = 0`: đúng ngay mức trung bình.
- `z = +2.5`: cao hơn trung bình `2.5` lần độ lệch chuẩn.
- **Dùng trực tiếp ở Repo 09 (AIOps Anomaly Detection):** Các thẻ nguyên nhân **`error_rate +4.2σ`**, **`latency_ms +3.1σ`** chính là **Z-score** đo độ bất thường so với tập `train` bình thường!
- **Trong Deep Learning:** Chuẩn hóa đầu vào (và `BatchNorm` / `LayerNorm` trong Transformer) giúp Gradient Descent hội tụ nhanh gấp nhiều lần.

## 2. Nguyên tắc sống còn chống rò rỉ dữ liệu (`Data Leakage`)

```mermaid
flowchart LR
    RAW["Dữ liệu gốc"] --> SPLIT["1. Chia Train / Validation / Test TRƯỚC"]
    SPLIT --> FIT["2. CHỈ tính mean & std trên Train (fit)"]
    FIT --> TR_T["3. Transform Train"]
    FIT --> VAL_T["4. Dùng LẠI mean/std của Train để transform Val, Test & Request mới"]
```

- **TUYỆT ĐỐI KHÔNG** tính `mean/std` trên toàn bộ bảng trước khi chia tập — làm vậy sẽ làm thông tin tương lai (Test) lọt vào bước huấn luyện (*Data Leakage*) khiến điểm đánh giá đẹp giả tạo!
- **TUYỆT ĐỐI KHÔNG** tính lại `mean/std` riêng cho 1 request dự đoán mới (`n = 1` → `std = 0`!).

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

X_train = np.array([[1.0, 0.0], [2.0, 0.0], [3.0, 1.0]])  # 3 ngày train
mean_tr = X_train.mean(axis=0)
std_tr = X_train.std(axis=0, ddof=0)

X_train_z = (X_train - mean_tr) / std_tr
new_day = np.array([4.0, 1.0])
new_day_z = (new_day - mean_tr) / std_tr  # dùng LẠI mean_tr, std_tr!

print("mean_train =", np.round(mean_tr, 3), "| std_train =", np.round(std_tr, 3))
print("Ngày mới [4, 1] sau chuẩn hóa Z-score:", np.round(new_day_z, 3))
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Nghĩ Z-score luôn nằm trong `[-1, 1]`:** Sai! Ngày mới `[4, 1]` cho `z = +2.45`, hoàn toàn bình thường (Z-score chỉ đưa trung bình về `0` và `std` về `1`, không ép cứng biên).
- **Quên lưu bộ scaler đi kèm model:** Khi lưu model (như artifact `.joblib` ở Repo 09), phải đóng gói **cả `mean_train`, `std_train` lẫn thứ tự cột** để lúc suy luận áp đúng y hệt lúc train.

## Tự làm

**03.05A.** Train có `mean=10`, `std=2`. Biến đổi giá trị mới `14` và giải thích kết quả.

**03.05B.** Vì sao không được tính `mean` trên cả train và test trước khi đánh giá?

> **Mẹo kiểm nhanh:** Câu A thay vào `(14 - 10) / 2 = +2.0` (nghĩa là cao hơn trung bình train đúng `2` lần độ lệch chuẩn).

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt rạch ròi `fit` (chỉ trên train) với `transform` (áp lại cho val/test/production) và đọc hiểu ý nghĩa con số `+2σ`, `+4σ`.

[Mục lục phần](../README.md) · [Bài trước](../../03-statistics/lessons/04-correlation.md) · [Bài tiếp](../../04-probability/lessons/01-events-and-counting.md)
