# Bài 05.04 — KNN: dự đoán từ các hàng gần nhất

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

**K-Nearest Neighbors (KNN)** là thuật toán "lười học" (*lazy learner*) trực quan nhất: lúc `fit()` nó hầu như chỉ **lưu lại toàn bộ tập Train**; khi có điểm mới cần đoán, nó đo khoảng cách tới mọi điểm trong kho, lấy **`k` láng giềng gần nhất** rồi **bỏ phiếu đa số** (phân loại) hoặc **lấy trung bình** (hồi quy)!

Ví dụ 1 chiều với kho train `x = [1, 2, 8, 9]`, nhãn `y = [0, 0, 1, 1]`:
- Truy vấn `x = 7`, `k = 3`: khoảng cách tới 4 điểm là `[6, 5, 1, 2]` → 3 điểm gần nhất là `8 (1), 9 (1), 2 (0)` → đa số là **`1`**.
- Truy vấn `x = 3`, `k = 3`: khoảng cách là `[2, 1, 5, 6]` → 3 điểm gần nhất là `2 (0), 1 (0), 8 (1)` → đa số là **`0`**.

- **Liên hệ trực tiếp với AI hiện đại:** Hệ thống tìm kiếm vector (**Repo 02 RAG & Repo 05 Semantic Search**) thực chất chính là **KNN siêu tốc trên không gian Embedding** (Approximate Nearest Neighbors — ANN)!

## 2. Chạy thử ngay bằng Python

```python
import numpy as np
from sklearn.neighbors import KNeighborsClassifier

X_train = np.array([[1.0], [2.0], [8.0], [9.0]])
y_train = np.array([0, 0, 1, 1])

knn = KNeighborsClassifier(n_neighbors=3).fit(X_train, y_train)
for q in [7.0, 3.0]:
    dists, idxs = knn.kneighbors([[q]])
    print(f"query={q} -> 3 láng giềng gần nhất: nhãn={y_train[idxs[0]].tolist()} -> đoán={int(knn.predict([[q]])[0])}")
```

## 3. Cạm bẫy hay gặp ngoài thực tế

- **Bẫy `k = 1` trên tập Train đạt 100% giả tạo:** Khi chấm lại trên chính tập Train với `k = 1`, **mỗi điểm tự là láng giềng gần nhất của chính nó (khoảng cách = 0)** nên Accuracy luôn ảo 100% dù ra dữ liệu mới đoán rất tệ!
- **Quên `StandardScaler` trước KNN:** Vì KNN dựa 100% vào khoảng cách Euclidean, cột có thang đo lớn (ví dụ lương `20.000.000`) sẽ nuốt chửng cột có thang đo nhỏ (tuổi `25`).
- **Chậm khi tập Train lớn hàng triệu dòng:** Mỗi lần `predict()` phải đo khoảng cách với toàn bộ kho train (vì vậy ngoài đời với tập lớn người ta đổi sang chỉ mục ANN như FAISS/HNSW).

## Tự làm

**05.04A.** Với dữ liệu trên, `query=3, k=3`, ba nhãn gần nhất là gì và lớp dự đoán nào?

**05.04B.** KNN `k=1` đạt `100%` trên train có chứng minh tốt trên khách hàng mới không?

> **Mẹo kiểm nhanh:** Câu A bấm **Chạy thử** khối Python trên để đối chiếu; câu B giải thích bẫy "mỗi điểm tự làm láng giềng của chính mình".

[Lời giải: tìm mã 05.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Hiểu cách chọn `k` lẻ/chẵn, luôn ghép `StandardScaler` vào Pipeline trước KNN và không bao giờ tin Train score của `k = 1`.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/03-gradient-boosting.md) · [Bài tiếp](../../05-model-families/lessons/05-support-vector-machines.md)
