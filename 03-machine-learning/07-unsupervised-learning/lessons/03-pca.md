# Bài 07.03 — PCA: nén theo hướng biến thiên

## 1. Trực giác hình học: chụp ảnh một vật 3D từ góc rõ nhất

Hãy tưởng tượng bạn cần chụp một chiếc đũa đặt chéo trong không gian để người xem vẫn phân biệt được chiều dài của nó:

- Nếu chụp nhìn thẳng từ đầu đũa → chỉ thấy một chấm nhỏ, mất sạch thông tin.
- Nếu chụp vuông góc với thân đũa → chỉ cần **1 trục dọc theo thân đũa** là giữ lại gần hết sự biến thiên của dữ liệu!

**PCA (Principal Component Analysis)** làm chính xác việc đó về mặt toán học:

1. **Dịch tâm (Centering):** trừ đi trung bình từng cột (và chuẩn hóa `StandardScaler` nếu các cột khác đơn vị).
2. **Tìm trục chính đầu tiên (`PC1`):** hướng đơn vị $d_1$ ($\lVert d_1 \rVert = 1$) sao cho hình chiếu của dữ liệu lên $d_1$ có **phương sai lớn nhất**.
3. **Tìm các trục tiếp theo (`PC2`, `PC3`, ...):** vuông góc với các trục trước và giữ phần phương sai còn lại lớn nhất.

![Từ hai tọa độ đã center tới một tọa độ trên hướng chéo](../../figures/pca-projection.png)

## 2. Tự tính tay phép chiếu lên một trục chính

Để chiếu một điểm đã center $x$ lên vector hướng đơn vị $d$, ta chỉ cần **tích vô hướng** (nhớ lại Chặng 2!):

$$z = x \cdot d$$

Ví dụ: điểm đã center $x = [1, 1]$ chiếu lên hướng chéo đơn vị $d = \frac{[1, 1]}{\sqrt{2}}$:

$$z = 1 \cdot \frac{1}{\sqrt{2}} + 1 \cdot \frac{1}{\sqrt{2}} = \frac{2}{\sqrt{2}} = \sqrt{2} \approx 1.414$$

Nghĩa là thay vì lưu 2 tọa độ `[1, 1]`, sau khi xoay trục sang đường chéo ta chỉ cần lưu đúng **1 con số $\sqrt{2}$**.

## 3. Ranh giới quan trọng: Phương sai lớn ≠ Tín hiệu phân loại mạnh

Đây là hiểu lầm rất hay gặp khi dùng PCA trước mô hình phân loại:

- PCA là thuật toán **không giám sát** — nó **không hề nhìn thấy nhãn $y$**.
- PCA chỉ giữ hướng dữ liệu trải dài nhất (*variance*), nhưng đôi khi hướng phân tách lớp `0` và lớp `1` lại nằm ở trục có phương sai **nhỏ** (ví dụ hai lớp là hai dải song song rất dài nhưng đứng gần nhau).

Vì vậy, **PCA giữ 90% phương sai KHÔNG hề đảm bảo classifier sẽ giữ được 90% accuracy!** Muốn biết PCA có giúp ích hay làm hại, cách duy nhất là đặt `PCA` vào trong `Pipeline` và chấm điểm bằng Cross-Validation.

## 4. Thực hành chạy thử bằng Python

Đoạn mã dưới đây kiểm chứng phép chiếu điểm `[1, 1]`, tính tỷ lệ phương sai giữ lại (`explained_variance_ratio_`), và minh họa rõ rằng PCA phải `fit` chỉ trên tập Train:

```python
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

# 1. Tự kiểm chứng phép chiếu [1, 1] lên d = [1, 1] / sqrt(2)
x = np.array([1.0, 1.0])
d = np.array([1.0, 1.0]) / np.sqrt(2.0)
print(f"Tọa độ chiếu z = x . d = {np.dot(x, d):.4f} (sqrt(2) = {np.sqrt(2):.4f})")

# 2. Nén dữ liệu 4 cột có tương quan xuống 2 thành phần chính
rng = np.random.default_rng(42)
base = rng.normal(size=200)
X = np.column_stack([
    base,
    2.0 * base + rng.normal(scale=0.15, size=200),
    -0.8 * base + rng.normal(scale=0.25, size=200),
    rng.normal(scale=1.0, size=200),
])

X_scaled = StandardScaler().fit_transform(X)
pca = PCA(n_components=2)
Z = pca.fit_transform(X_scaled)

print("Hình dạng trước -> sau PCA:", X.shape, "->", Z.shape)
print("Tỷ lệ phương sai từng PC:", np.round(pca.explained_variance_ratio_, 4))
print(f"Tổng phương sai giữ lại: {pca.explained_variance_ratio_.sum():.2%}")
```

## 5. Liên hệ thực tế với các Repo AI

- **Repo 02 (`projects/02-rag-knowledge-base`) & Repo 05 (`projects/05-semantic-search`):** Embedding văn bản thường có 384–1536 chiều. Chiếu xuống 2 chiều bằng PCA giúp trực quan hóa nhanh các cụm tài liệu bị trùng lặp hoặc lệch chủ đề mà không tốn chi phí lớn.
- **Repo 12 (`projects/12-video-analytics`):** Đặc trưng khuôn mặt hay chuyển động nhiều chiều thường được nén giảm nhiễu trước khi gom cụm hoặc tìm kiếm tương tự.

## 6. Lỗi hay gặp ngoài thực tế

- **Quên chuẩn hóa trước PCA:** Cột có thang đo lớn (như `revenue` hàng triệu) tự động có phương sai khổng lồ và chiếm trọn `PC1` dù chưa chắc quan trọng.
- **`pca.fit_transform` toàn bộ dữ liệu trước khi chia Train/Test:** Làm rò rỉ cấu trúc phương sai của tập Test vào tập Train. Luôn đặt `PCA` bên trong `Pipeline`.
- **Mất khả năng giải thích nghiệp vụ:** Sau PCA, `PC1 = 0.61*age - 0.52*tenure + 0.44*tickets` rất khó giải thích cho đội vận hành so với cột gốc; chỉ nên dùng PCA khi thực sự cần nén chiều, khử đa cộng tuyến hoặc trực quan hóa.

## 7. Tự kiểm tra

**07.03A.** Chiếu điểm đã center [1,1] lên d=[1,1]/√2 được bao nhiêu?

**07.03B.** PCA giữ 90% phương sai có nghĩa classifier chắc giữ 90% accuracy không?

---

**Đáp án ngắn:**

- **07.03A:** Được $\mathbf{\sqrt{2} \approx 1.414}$, vì $1 \cdot \frac{1}{\sqrt{2}} + 1 \cdot \frac{1}{\sqrt{2}} = \frac{2}{\sqrt{2}} = \sqrt{2}$.
- **07.03B:** **Không.** PCA chỉ tối ưu phương sai không giám sát và không nhìn thấy nhãn $y$; hướng phân tách giữa các lớp hoàn toàn có thể nằm trong 10% phương sai bị bỏ đi, nên phải kiểm chứng lại bằng CV trên bài toán phân loại thật.

[Mục lục phần](../README.md) · [Bài trước](../../07-unsupervised-learning/lessons/02-dbscan.md) · [Bài tiếp](../../07-unsupervised-learning/lessons/04-anomaly-detection.md)
