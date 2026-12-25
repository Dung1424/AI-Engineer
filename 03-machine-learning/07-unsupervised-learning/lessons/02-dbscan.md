# Bài 07.02 — DBSCAN: nhóm theo mật độ và điểm nhiễu

## 1. Khi cụm không tròn và bạn không biết trước số cụm $k$

KMeans buộc mọi điểm phải thuộc vào một trong $k$ cụm — kể cả một điểm nằm lạc lõng rất xa cũng bị kéo vào cụm gần nhất và làm méo tâm cụm.

**DBSCAN** (*Density-Based Spatial Clustering of Applications with Noise*) đổi hoàn toàn cách nghĩ: **cụm là vùng đông đúc các điểm đứng sát nhau; vùng thưa thớt chính là ranh giới hoặc nhiễu (`label = -1`).**

Hai siêu tham số cốt lõi của DBSCAN:

- `eps`: bán kính vùng lân cận quanh một điểm.
- `min_samples`: số điểm tối thiểu nằm trong bán kính `eps` (tính cả chính nó) để một điểm được gọi là **điểm lõi (core point)**.

| Vai trò điểm | Điều kiện | Xử lý của DBSCAN |
| --- | --- | --- |
| **Core point (lõi)** | Có ít nhất `min_samples` điểm trong bán kính `eps` | Mở rộng cụm sang mọi hàng xóm trong bán kính `eps` |
| **Border point (biên)** | Không đủ `min_samples`, nhưng nằm trong bán kính `eps` của một điểm lõi | Được gán vào cụm của điểm lõi đó |
| **Noise (nhiễu, `-1`)** | Không phải lõi và không nằm gần bất kỳ điểm lõi nào | Đánh nhãn `-1` — đứng ngoài mọi cụm |

## 2. Tự kiểm tra bằng ví dụ số nhỏ

Xét 4 điểm trên đường thẳng: `[0, 0.1, 0.2, 5]`, với `eps = 0.15` và `min_samples = 2`:

1. Điểm `0`: hàng xóm trong bán kính `0.15` là `{0, 0.1}` → có 2 điểm ≥ 2 → **Core** (cụm `0`).
2. Điểm `0.1`: hàng xóm là `{0, 0.1, 0.2}` → có 3 điểm ≥ 2 → **Core** (nối vào cụm `0`).
3. Điểm `0.2`: hàng xóm là `{0.1, 0.2}` → có 2 điểm ≥ 2 → **Core** (cụm `0`).
4. Điểm `5`: hàng xóm trong bán kính `0.15` chỉ có `{5}` → chỉ 1 điểm < 2, và cũng không nằm cạnh điểm lõi nào → **Noise (`-1`)**.

**Rất quan trọng:** Nhãn `Noise (-1)` chỉ nói lên rằng *điểm này đứng lẻ loi theo thang đo khoảng cách và `eps` bạn chọn*. **Nó KHÔNG tự động chứng minh dữ liệu nhập sai!** Đó có thể là một giao dịch VIP hợp lệ, một khách hàng hiếm gặp, hoặc đơn giản là bạn đặt `eps` hơi nhỏ.

## 3. Thực hành chạy thử bằng Python

Chạy thử DBSCAN ngay trên ví dụ `[0, 0.1, 0.2, 5]` và một bộ dữ liệu hình hai vòng cung (`make_moons`) nơi KMeans bất lực:

```python
import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.datasets import make_moons
from sklearn.preprocessing import StandardScaler

# 1. Kiểm chứng ví dụ 1 chiều [0, 0.1, 0.2, 5]
pts = np.array([[0.0], [0.1], [0.2], [5.0]])
db_1d = DBSCAN(eps=0.15, min_samples=2).fit(pts)
print("Nhãn ví dụ 1D:", list(zip(pts.ravel(), db_1d.labels_)))
print("Chỉ số các điểm core:", db_1d.core_sample_indices_)

# 2. Dữ liệu hai vòng cung + 2 điểm lạc lõng
X_moons, _ = make_moons(n_samples=160, noise=0.07, random_state=42)
X_moons = np.vstack([X_moons, [[2.8, 2.2], [-2.2, -1.8]]])
X_scaled = StandardScaler().fit_transform(X_moons)

db = DBSCAN(eps=0.35, min_samples=5).fit(X_scaled)
unique, counts = np.unique(db.labels_, return_counts=True)
print("Phân bố cụm DBSCAN (-1 là noise):", dict(zip(unique, counts)))
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 08 (`projects/08-aiops-log-anomaly`):** Khi gom cụm các vector đặc trưng truy cập hoặc mẫu lỗi hệ thống, các nhóm lỗi lặp lại tạo thành vùng mật độ cao (cụm), còn sự cố mới chưa từng xuất hiện thường bật ra thành `noise (-1)` để kỹ sư trực ca kiểm tra.
- **Repo 12 (`projects/12-video-analytics`):** Khi phân tích bản đồ điểm dừng chân (dwell hotspots) trong không gian cửa hàng hoặc bãi đỗ, vùng tụ tập có hình dáng hành lang uốn lượn — DBSCAN gom đúng hình dáng tự nhiên mà không cắt đứt hành lang như KMeans.

## 5. Lỗi hay gặp ngoài thực tế

- **Dữ liệu có hai cụm mật độ rất khác nhau:** DBSCAN dùng **một `eps` cố định toàn cục**, nên nếu cụm A rất đặc còn cụm B hơi thưa, một giá trị `eps` vừa cho A có thể biến toàn bộ B thành noise (khi đó cân nhắc `HDBSCAN`).
- **Chạy DBSCAN trực tiếp trên dữ liệu nhiều chiều chưa chuẩn hóa:** Không gian càng nhiều chiều (như embedding 384 chiều), khoảng cách Euclidean càng mất độ phân biệt (*curse of dimensionality*); cần chuẩn hóa hoặc chuyển sang `metric="cosine"` / giảm chiều trước.

## 6. Tự kiểm tra

**07.02A.** Với eps=0.15,min_samples=2, điểm 5 ở ví dụ có thành core không?

**07.02B.** Noise có tự chứng minh dữ liệu nhập sai không?

---

**Đáp án ngắn:**

- **07.02A:** **Không.** Trong bán kính `eps = 0.15` quanh điểm `5` chỉ có đúng 1 điểm là chính nó (`1 < 2`), nên điểm `5` không thành core và bị gắn nhãn `noise (-1)`.
- **07.02B:** **Không.** `Noise` chỉ cho biết điểm đó đứng thưa/xa các vùng mật độ cao theo `eps` và `min_samples` đã chọn; nó có thể là một trường hợp thật nhưng hiếm gặp (như khách VIP) chứ chưa chắc là lỗi nhập liệu.

[Mục lục phần](../README.md) · [Bài trước](../../07-unsupervised-learning/lessons/01-kmeans.md) · [Bài tiếp](../../07-unsupervised-learning/lessons/03-pca.md)
