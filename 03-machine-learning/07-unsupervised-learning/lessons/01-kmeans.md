# Bài 07.01 — KMeans: gán cụm rồi cập nhật tâm

## 1. Học không giám sát là gì và KMeans làm việc ra sao?

Khác với Chặng 3 từ phần 01–06 (luôn có nhãn $y$ để so), ở **học không giám sát (unsupervised learning)** bạn chỉ có ma trận đặc trưng $X$, **không có cột đáp án**. Mục tiêu là tự tìm cấu trúc ẩn bên trong dữ liệu: nhóm người dùng giống nhau, chủ đề tài liệu, hay các phiên truy cập có hành vi gần nhau.

**KMeans** gom dữ liệu thành đúng $k$ cụm bằng một vòng lặp hai bước cực kỳ đơn giản:

```mermaid
flowchart LR
    A["Khởi tạo k tâm cụm<br/>(k-means++)"] --> B["Bước 1 (Assign):<br/>Mỗi điểm chọn tâm gần nhất"]
    B --> C["Bước 2 (Update):<br/>Cập nhật mỗi tâm = trung bình các điểm trong cụm"]
    C -->|"Tâm còn dịch chuyển"| B
    C -->|"Tâm đứng yên"| D["Hoàn tất k cụm"]
```

> **Kéo thử trực tiếp ở Phòng thí nghiệm ML bên trên:** mở tab **K-Means & Bất thường**, thay đổi số cụm $k$ và xem cách các tâm cụm (centroid) di chuyển để ôm lấy từng đám mây điểm.

## 2. Tự tính tay một vòng cập nhật tâm và hiểu Inertia

Giả sử trên trục 1 chiều, sau bước gán cụm ta có hai nhóm:

- Cụm 1 gồm `[2, 4]` → tâm mới là $\mu_1 = \frac{2 + 4}{2} = 3$.
- Cụm 2 gồm `[10, 12]` → tâm mới là $\mu_2 = \frac{10 + 12}{2} = 11$.

Để đo các điểm bám sát tâm cụm đến mức nào, KMeans tối thiểu hóa **Inertia** (tổng bình phương khoảng cách từ từng điểm tới tâm cụm của nó):

$$\text{Inertia} = \sum_{i=1}^{n} \lVert x_i - \mu_{c(i)} \rVert^2$$

**Cạm bẫy kinh điển với Inertia:** Khi bạn tăng $k$ (từ 2 lên 5, 10, hay bằng đúng số mẫu $n$), Inertia **luôn luôn giảm** (khi $k = n$, mỗi điểm tự làm tâm của chính mình nên $\text{Inertia} = 0$!). Vì vậy **Inertia giảm KHÔNG bao giờ đủ để kết luận $k$ lớn hơn là tốt hơn cho sản phẩm.** Chọn $k$ cần kết hợp:

- Điểm khuỷu tay (Elbow) & **Silhouette Score** (cân bằng giữa độ gọn trong cụm và độ tách giữa các cụm),
- **Tính hành động được (actionability):** đội vận hành hay marketing có thực sự thiết kế được 10 kịch bản khác nhau cho 10 cụm không, hay 3–4 cụm rõ nghĩa mới dùng được?

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây chuẩn hóa dữ liệu (`StandardScaler` là **bắt buộc** vì KMeans dùng khoảng cách Euclidean!), chạy KMeans cho $k = 2 \dots 6$ và so sánh Inertia với Silhouette Score:

```python
import numpy as np
from sklearn.cluster import KMeans
from sklearn.datasets import make_blobs
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

X_raw, _ = make_blobs(
    n_samples=240,
    centers=[(-3, -2), (0, 3), (4, -1)],
    cluster_std=0.9,
    random_state=42,
)
# Giả lập lệch đơn vị: cột 2 lớn gấp 100 lần cột 1
X_raw[:, 1] *= 100

X = StandardScaler().fit_transform(X_raw)

print(f"{'k':>2} | {'inertia':>8} | {'silhouette':>10}")
print("-" * 26)
for k in range(2, 7):
    km = KMeans(n_clusters=k, n_init=10, random_state=42)
    labels = km.fit_predict(X)
    sil = silhouette_score(X, labels)
    print(f"{k:>2} | {km.inertia_:8.2f} | {sil:10.4f}")
```

Chú ý: Silhouette cao nhất tại $k = 3$ (đúng cấu trúc thật), trong khi Inertia vẫn tiếp tục giảm đều ở $k = 4, 5, 6$.

## 4. Liên hệ thực tế với các Repo AI

- **Repo 02 (`projects/02-rag-knowledge-base`) & Repo 05 (`projects/05-semantic-search`):** Gom cụm các vector embedding câu hỏi người dùng bằng KMeans giúp phát hiện nhóm chủ đề được hỏi nhiều nhất để ưu tiên bổ sung tài liệu tri thức.
- **Repo 09 (`projects/09-ml-drift-monitor`):** Theo dõi sự dịch chuyển tỷ lệ mẫu rơi vào từng cụm hành vi qua từng tuần giúp phát hiện phân khúc người dùng mới xuất hiện.

## 5. Lỗi hay gặp ngoài thực tế

- **Quên chuẩn hóa thang đo (`StandardScaler`):** Nếu cột `income` tính bằng triệu (`15_000_000`) còn cột `age` bằng chục (`28`), KMeans sẽ chỉ gom cụm theo `income` và bỏ mặc hoàn toàn `age`.
- **Ép KMeans tìm cụm hình vòng cung hoặc lệch kích thước:** KMeans ngầm giả định các cụm có dạng hình cầu tròn và bán kính gần bằng nhau. Với cụm hình lưỡi liềm hoặc nhiều điểm nhiễu rời rạc, hãy dùng **DBSCAN** ở bài tiếp theo.
- **Nhầm số thứ tự cụm `0, 1, 2` là nhãn cố định:** Chạy lại với `random_state` khác, cụm `0` có thể đổi tên thành cụm `2` dù tập hợp điểm giống hệt nhau.

## 6. Tự kiểm tra

**07.01A.** Với nhóm [2,4] và [10,12], tâm cập nhật là gì?

**07.01B.** Inertia giảm khi tăng k từ 2 lên 10 có đủ để kết luận k=10 tốt hơn cho sản phẩm không?

---

**Đáp án ngắn:**

- **07.01A:** Tâm cập nhật của nhóm `[2, 4]` là **3** và của nhóm `[10, 12]` là **11**.
- **07.01B:** **Không.** Inertia luôn giảm đơn điệu khi tăng $k$ (đến 0 khi $k = n$). Chọn $k$ cho sản phẩm phải dựa thêm vào mức độ tách cụm (như Silhouette) và khả năng giải thích/hành động của nghiệp vụ.

[Mục lục phần](../README.md) · [Bài trước](../../06-validation-and-tuning/lessons/05-error-analysis.md) · [Bài tiếp](../../07-unsupervised-learning/lessons/02-dbscan.md)
