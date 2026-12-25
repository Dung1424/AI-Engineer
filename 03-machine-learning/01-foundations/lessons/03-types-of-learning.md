# Bài 01.03 — Hồi quy, phân loại và học không giám sát

## 1. Hiểu nhanh: Chọn đúng "họ bài toán" trước khi chọn thuật toán

Chỉ cần trả lời 2 câu hỏi là bạn định vị đúng loại bài toán ML ngay lập tức:

```mermaid
flowchart TD
    Q1{"Dữ liệu có sẵn nhãn đáp án y không?"}
    Q1 -->|Có · Học có giám sát| Q2{"Đầu ra cần đoán là số liên tục hay nhóm/nhãn?"}
    Q1 -->|Không · Học không giám sát| U["Phân cụm (KMeans/DBSCAN), Giảm chiều (PCA), Phát hiện bất thường"]
    Q2 -->|Số liên tục| R["Hồi quy (Regression): giá nhà, số suất ăn, tải giờ tới (Repo 09)"]
    Q2 -->|Nhóm / Nhãn| C["Phân loại (Classification): spam/thường, cảm xúc 8 lớp (Repo 12), ticket gấp"]
```

## 2. So sánh nhanh 3 nhóm chính

| Nhóm bài toán | Đầu ra là gì? | Thước đo phổ biến | Ví dụ trong 12 Repo AI |
| --- | --- | --- | --- |
| **Hồi quy (Regression)** | Một con số thực (phút, VND, km/h, số đơn) | MAE, RMSE, $R^2$ | Dự báo `next_hour_tickets` trong **Repo 09** |
| **Phân loại (Classification)** | Nhãn rời rạc (`0/1`, hoặc nhiều lớp `A/B/C`) | Precision, Recall, F1, ROC-AUC | Kiểm duyệt ảnh **Repo 04**, 8 cảm xúc **Repo 12** |
| **Không giám sát (Unsupervised)** | Số cụm (`Cluster 0, 1, 2`), điểm bất thường | Silhouette, kiểm tra thực tế | `IsolationForest` bắt giờ bất thường **Repo 09** |

## 3. Chạy thử ngay bằng Python

```python
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.cluster import KMeans
import numpy as np

X = np.array([[1.0], [2.0], [3.0], [8.0], [9.0], [10.0]])
y_num = np.array([2.0, 4.0, 6.0, 16.0, 18.0, 20.0])  # Hồi quy (số)
y_cls = np.array([0, 0, 0, 1, 1, 1])                 # Phân loại (nhãn)

reg = LinearRegression().fit(X, y_num)
clf = LogisticRegression().fit(X, y_cls)
km = KMeans(n_clusters=2, n_init=10, random_state=42).fit(X)

print("Hồi quy đoán x=5   :", round(float(reg.predict([[5.0]])[0]), 2))
print("Phân loại đoán x=5 :", int(clf.predict([[5.0]])[0]), "| xác suất:", np.round(clf.predict_proba([[5.0]])[0], 2))
print("KMeans gán cụm     :", km.labels_.tolist())
```

## 4. Cạm bẫy hay gặp ngoài thực tế

- **Tự gắn nhãn nghiệp vụ cho số cụm KMeans:** KMeans chỉ gán số thứ tự cụm `0, 1, 2` tùy ý (lần chạy sau có thể đảo `0 ↔ 2`). Cụm `2` **không tự mang nghĩa** *"khách VIP"* cho đến khi con người soi đặc trưng từng cụm và kiểm chứng.
- **Nhầm bài toán hồi quy với phân loại:** "Đoán số phút chờ" (12 phút, 37 phút) là **Hồi quy**; "Đoán có chờ quá 30 phút không" (Có/Không) là **Phân loại** — khác cả hàm Loss lẫn cách đánh giá!

## Tự làm

**01.03A.** Dự đoán *số phút chờ* và dự đoán nhãn *chờ lâu / không lâu* là cùng loại bài toán không?

**01.03B.** KMeans cho cụm `2` có nghĩa là nhãn thật “khách quan trọng” không?

> **Mẹo kiểm nhanh:** Câu A nhìn đầu ra (con số liên tục vs 2 nhãn rời rạc); câu B nhớ KMeans học **không có nhãn thật**.

[Lời giải: tìm mã 01.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân loại đúng bất kỳ yêu cầu nghiệp vụ nào vào Hồi quy, Phân loại hay Không giám sát và chọn đúng nhóm metric tương ứng.

[Mục lục phần](../README.md) · [Bài trước](../../01-foundations/lessons/02-samples-features-and-targets.md) · [Bài tiếp](../../01-foundations/lessons/04-fit-predict-and-parameters.md)
