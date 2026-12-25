# Bài 06.04 — Feature engineering và permutation importance

## 1. Vì sao Feature Engineering thường thắng việc đổi mô hình?

Trong bài toán dữ liệu bảng (tabular), nâng cấp thuật toán từ Logistic Regression sang Random Forest có thể chỉ tăng thêm 2–3%, nhưng tạo ra đúng 1–2 **đặc trưng mang đúng bản chất nghiệp vụ** (feature engineering) thường tạo bước nhảy 10–20%.

Ví dụ với bài toán hỗ trợ khách hàng (ticket follow-up):

- Cột thô `created_at` (chuỗi ngày giờ) gần như vô nghĩa với mô hình tuyến tính, nhưng trích ra `is_weekend`, `hours_since_last_reply`, `reply_ratio` lại mang tín hiệu cực mạnh.
- Cột thô `response_minutes` và `sla_minutes` đứng riêng có thể khó tách, nhưng tỷ lệ `sla_usage_ratio = response_minutes / sla_minutes` chỉ rõ ngay ticket sắp vi phạm cam kết hay chưa.

## 2. Permutation Importance: kiểm tra mô hình đang dựa vào cột nào

Làm sao biết một feature có thực sự đóng góp cho mô hình trên tập **validation** hay không?

Ý tưởng của **Permutation Importance** cực kỳ trực quan và dùng được cho **mọi họ mô hình**:

```mermaid
flowchart LR
    A["Chấm điểm gốc trên Val<br/>(score_base)"] --> B["Xáo trộn ngẫu nhiên<br/>chỉ riêng cột j"]
    B --> C["Chấm lại trên Val<br/>(score_shuffled)"]
    C --> D["Độ quan trọng cột j =<br/>score_base - score_shuffled"]
```

- Nếu xáo trộn cột $j$ mà điểm **tụt mạnh** → mô hình đang dựa rất nhiều vào cột $j$.
- Nếu xáo trộn cột $j$ mà điểm **gần như không đổi** → có hai khả năng:
  1. Cột $j$ thực sự không hữu ích, **HOẶC**
  2. **Có một cột khác gần trùng thông tin (collinearity / đa cộng tuyến)!** Khi xáo trộn cột A, mô hình vẫn đọc được tín hiệu tương tự từ cột B nên điểm giảm rất ít.

> **Lưu ý cực quan trọng:** Mọi quyết định thêm/bớt feature dựa trên permutation importance chỉ được làm trên **Validation (hoặc CV)** — tuyệt đối **không làm trên tập Test** rồi vẫn báo lại kết quả tập Test đó như một đánh giá độc lập!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây tạo 2 cột gần trùng nhau (`x0` và `x0_dup`), 1 cột độc lập quan trọng (`x1`), và 1 cột nhiễu (`noise`) để bạn tận mắt thấy hiện tượng cột trùng chia sẻ tầm quan trọng:

```python
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(42)
n = 600
x0 = rng.normal(size=n)
x0_dup = x0 + rng.normal(scale=0.05, size=n)  # gần trùng x0
x1 = rng.normal(size=n)
noise = rng.normal(size=n)

X = np.column_stack([x0, x0_dup, x1, noise])
y = ((x0 + 1.2 * x1 + rng.normal(scale=0.6, size=n)) > 0).astype(int)
feature_names = ["x0", "x0_dup", "x1", "noise"]

X_train, X_val, y_train, y_val = train_test_split(
    X, y, test_size=0.3, stratify=y, random_state=42
)

clf = RandomForestClassifier(n_estimators=120, max_depth=6, random_state=42)
clf.fit(X_train, y_train)

imp = permutation_importance(
    clf, X_val, y_val, n_repeats=10, scoring="f1", random_state=42
)
for name, mean, std in zip(
    feature_names, imp.importances_mean, imp.importances_std
):
    print(f"{name:8s} | drop_f1 = {mean:+.4f} ± {std:.4f}")
```

Hãy thử xóa `x0_dup` rồi chạy lại: bạn sẽ thấy `drop_f1` của `x0` tăng vọt ngay lập tức!

## 4. Liên hệ thực tế với các Repo AI

- **Repo 08 (`projects/08-aiops-log-anomaly`):** Các feature kỹ thuật như tỷ lệ lỗi 5xx theo cửa sổ trượt 5 phút (`error_rate_5m`) và độ lệch latency so với đường nền giúp phát hiện sự cố sớm hơn hẳn việc chỉ đưa từng dòng log rời rạc.
- **Repo 12 (`projects/12-video-analytics`):** Trong phát hiện ngã (`fall_safety`), chính các feature hình học tự thiết kế (tỷ lệ chiều cao/rộng bounding box, góc thân trên so với phương thẳng đứng, độ hạ tâm hông) quyết định độ chính xác chứ không chỉ tọa độ khớp thô.

## 5. Lỗi hay gặp ngoài thực tế

- **Vội vã xóa feature khi thấy `drop_f1` thấp:** Cần kiểm tra ma trận tương quan trước — nếu xóa cả hai cột gần trùng cùng lúc, chất lượng mô hình có thể sụp đổ.
- **Tạo feature bị rò rỉ tương lai (target leakage):** Ví dụ dùng `closed_reason` hay `total_agent_replies` (chỉ có sau khi ticket đã xử lý xong) để dự đoán ngay lúc ticket mới mở — điểm CV đẹp như mơ nhưng ra API thật trường đó luôn bằng `null`.

## 6. Tự kiểm tra

**06.04A.** Nếu hai cột gần trùng thông tin, trộn một cột cho score giảm ít có chứng minh cột đó không chứa tín hiệu không?

**06.04B.** Có nên chọn bỏ feature bằng permutation importance trên test rồi báo lại cùng test như chưa dùng tới không?

---

**Đáp án ngắn:**

- **06.04A:** **Không.** Khi hai cột mang thông tin gần trùng nhau (đa cộng tuyến), xáo trộn một cột chỉ làm điểm giảm nhẹ vì mô hình vẫn khai thác được tín hiệu từ cột còn lại.
- **06.04B:** **Không.** Dùng tập test để quyết định bỏ feature biến tập test thành tập validation ẩn, làm kết quả đánh giá trên cùng tập test đó bị lạc quan giả và không còn độc lập.

[Mục lục phần](../README.md) · [Bài trước](../../06-validation-and-tuning/lessons/03-hyperparameter-search.md) · [Bài tiếp](../../06-validation-and-tuning/lessons/05-error-analysis.md)
