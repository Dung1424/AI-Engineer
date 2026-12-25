# Bài 07.04 — Bất thường: khác biệt theo model, chưa chắc là lỗi

## 1. Trực giác về Isolation Forest: điểm dị biệt rất dễ bị "cô lập"

Trong nhiều hệ thống thực tế (log server, giao dịch thanh toán, cảm biến nhà máy), **bạn hầu như không có đủ nhãn lỗi để train phân loại có giám sát**, vì sự cố mới có thể chưa từng xảy ra bao giờ.

**Isolation Forest** phát hiện bất thường bằng một trực giác cực thông minh:

- Hãy dựng nhiều cây cắt ngẫu nhiên (chọn ngẫu nhiên 1 cột rồi chọn ngẫu nhiên 1 ngưỡng cắt).
- Một điểm **bình thường** nằm sâu trong đám đông → cần **nhiều nhát cắt** mới tách riêng được nó ra một lá.
- Một điểm **bất thường** nằm tách biệt ngoài rìa → chỉ cần **1–2 nhát cắt ngẫu nhiên** là đã bị cô lập hoàn toàn!

> **Kéo thử trực tiếp ở Phòng thí nghiệm ML bên trên:** mở tab **K-Means & Bất thường**, chuyển sang chế độ phát hiện bất thường và điều chỉnh ngưỡng để quan sát những điểm đứng rìa bị đánh dấu đỏ.

## 2. Hiểu đúng hai khái niệm hay bị đánh đồng nhất

### a) Nhãn `-1` của `IsolationForest` ≠ nhãn nghiệp vụ của bài toán supervised

Trong scikit-learn, `IsolationForest.predict()` chỉ trả về hai giá trị quy ước:

- `+1` = **inlier** (điểm phù hợp với phân bố thường gặp của mô hình),
- `-1` = **outlier / anomaly** (điểm khác biệt lớn so với số đông).

Nó **không hề biết gì về cột nhãn `needs_follow_up` (`0` hay `1`) của project ticket!** Một ticket bị gắn `-1` chỉ có nghĩa là tổ hợp đặc trưng của nó hiếm gặp (ví dụ: thời gian phản hồi cực dài hoặc độ dài tin nhắn bất thường), **không phải** là nhãn `needs_follow_up = 0` hay `1`.

### b) Tham số `contamination = 0.05` là giả định cắt ngưỡng, không phải sự thật

Khi bạn truyền `IsolationForest(contamination=0.05)`, mô hình sẽ sắp xếp mọi điểm theo điểm bất thường (`decision_function`) rồi **cắt đúng 5% điểm thấp nhất trên tập fit để gắn nhãn `-1`**.

Do đó `contamination = 0.05` **không hề chứng minh dữ liệu thật có đúng 5% là lỗi!** Nó chỉ là tỷ lệ cảnh báo kỳ vọng (ngân sách cảnh báo) mà bạn đặt ra để đội trực ca đủ sức kiểm tra.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây tạo 200 điểm traffic bình thường + 6 điểm đột biến, chạy `IsolationForest` và in ra cả nhãn (`+1/-1`) lẫn điểm liên tục (`decision_function`):

```python
import numpy as np
from sklearn.ensemble import IsolationForest

rng = np.random.default_rng(42)
normal = rng.normal(loc=[120, 0.01], scale=[15, 0.004], size=(200, 2))
spikes = np.array([
    [380, 0.14],
    [410, 0.19],
    [290, 0.09],
    [35, 0.001],   # traffic tụt bất thường (cũng có thể là sự cố!)
    [450, 0.22],
    [260, 0.002],  # latency cao nhưng error thấp (có thể chỉ là giờ cao điểm)
])
X = np.vstack([normal, spikes])

iso = IsolationForest(contamination=0.04, random_state=42)
preds = iso.fit_predict(X)
scores = iso.decision_function(X)

print(f"Tổng số điểm bị gắn cờ -1: {(preds == -1).sum()} / {len(X)}")
print("\nKiểm tra 6 điểm đột biến cuối cùng:")
for idx, (pt, pred, sc) in enumerate(zip(spikes, preds[-6:], scores[-6:]), start=1):
    tag = "BẤT THƯỜNG (-1)" if pred == -1 else "bình thường (+1)"
    print(f"  Điểm #{idx}: latency={pt[0]:5.1f}ms, err={pt[1]:.3f} -> score={sc:+.4f} | {tag}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 08 (`projects/08-aiops-log-anomaly`):** Đây chính là bài toán lõi của Repo 08 — chấm điểm bất thường trên chuỗi log dịch vụ. Hệ thống trả về **anomaly score + lý do/evidence** để kỹ sư xác nhận sự cố chứ không tự động khởi động lại server một cách mù quáng.
- **Repo 09 (`projects/09-ml-drift-monitor`):** Khi phân phối đầu vào bắt đầu xuất hiện nhiều điểm bị chấm bất thường hơn ngưỡng nền, đó là tín hiệu sớm cho thấy dữ liệu thực tế đã trôi (data drift).

## 5. Lỗi hay gặp ngoài thực tế

- **Bật cảnh báo tự động theo `-1` mà không xem `decision_function`:** Luôn xếp hạng cảnh báo theo điểm số liên tục (`score_samples` / `decision_function`) để xử lý ca nghiêm trọng nhất trước, tránh bão cảnh báo (alert fatigue).
- **Quên loại trừ chu kỳ bình thường (cuối tuần, giờ flash sale):** Nếu không thêm feature khung giờ/ngày trong tuần, mọi đợt khuyến mãi hợp lệ đều bị mô hình báo động đỏ là bất thường.

## 6. Tự kiểm tra

**07.04A.** Một điểm bị gắn −1 bởi IsolationForest có phải nhãn needs_follow_up=0 của project không?

**07.04B.** contamination=0.05 có chứng minh chính xác 5% dữ liệu thật là lỗi không?

---

**Đáp án ngắn:**

- **07.04A:** **Không.** Nhãn `-1` của `IsolationForest` chỉ là quy ước nghĩa là *outlier / khác biệt theo phân bố đặc trưng*, hoàn toàn tách biệt với nhãn nghiệp vụ `needs_follow_up` (`0` hoặc `1`) của bài toán có giám sát.
- **07.04B:** **Không.** `contamination = 0.05` chỉ là giả định đầu vào do kỹ sư đặt để xác định ngưỡng cắt ~5% điểm khác biệt nhất khi fit, không phải phép đo chứng minh đúng 5% dữ liệu thật là lỗi.

[Mục lục phần](../README.md) · [Bài trước](../../07-unsupervised-learning/lessons/03-pca.md) · [Bài tiếp](../../08-project-and-api/lessons/01-project-architecture.md)
