# Bài 04.02 — Cosine, normalization và score

## 1. Đo độ giống nhau giữa Query và Chunk bằng Cosine Similarity

Để xếp hạng đoạn tài liệu nào gần câu hỏi nhất mà không bị thiên vị bởi đoạn dài hơn (có nhiều từ hơn), hầu hết hệ thống tìm kiếm dùng **Cosine Similarity** (từ Chặng 2):

$$\cos(u, v) = \frac{u \cdot v}{\lVert u \rVert \cdot \lVert v \rVert}$$

- Khi đã chuẩn hóa độ dài L2 ($\lVert u \rVert = \lVert v \rVert = 1$), Cosine Similarity chính là **tích vô hướng $u \cdot v$** cực nhanh!
- Với hai vector vuông góc như $u = [1, 0]$ và $v = [0, 1]$ (không chung đặc trưng nào):
  $$\cos([1, 0], [0, 1]) = \frac{1 \cdot 0 + 0 \cdot 1}{1 \cdot 1} = \mathbf{0}$$
- **Chú ý Zero-vector:** Nếu query không khớp từ nào trong TF-IDF nên $\lVert q \rVert = 0$, ta **không chia cho 0** (tránh `NaN`), mà quy ước điểm giống bằng `0.0`.

## 2. Hiểu đúng ý nghĩa của con số `Score = 0.8`

Một hiểu lầm cực kỳ phổ biến khi nhìn giao diện RAG hiển thị `score = 0.80`:

> **`Cosine score = 0.80` KHÔNG có nghĩa "câu trả lời chắc chắn đúng 80%"!**

Hãy nhớ 3 lý do:
1. `0.80` chỉ là **độ gần tương đối về mặt hình học** giữa vector câu hỏi và vector đoạn văn trong không gian của *chính model đó*.
2. Hai câu trái nghĩa nhau hoàn toàn (*"Thư viện mở cửa Chủ nhật"* vs *"Thư viện đóng cửa Chủ nhật"*) vẫn thường có Cosine Embedding rất cao (`0.88–0.94`) vì cùng nói về một chủ đề!
3. Mỗi mô hình embedding có thang phân bố điểm khác nhau (có model mà cặp không liên quan vẫn đạt `0.65`, có model cặp cực khớp chỉ ở mức `0.55`). Vì vậy ngưỡng lọc `min_score` **luôn phải hiệu chỉnh lại trên tập `dev`** mỗi khi đổi model!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng Cosine của `[1, 0]` và `[0, 1]`, đồng thời xử lý an toàn trường hợp zero-vector:

```python
import numpy as np


def safe_cosine(u: np.ndarray, v: np.ndarray) -> float:
    nu, nv = float(np.linalg.norm(u)), float(np.linalg.norm(v))
    if nu == 0.0 or nv == 0.0:
        return 0.0
    return float(np.dot(u, v) / (nu * nv))


print("Cosine([1, 0], [0, 1]) =", safe_cosine(np.array([1.0, 0.0]), np.array([0.0, 1.0])))
print("Cosine([1, 0], [1, 0]) =", safe_cosine(np.array([1.0, 0.0]), np.array([1.0, 0.0])))
print("Cosine([0, 0], [1, 2]) =", safe_cosine(np.array([0.0, 0.0]), np.array([1.0, 2.0])))
```

## 4. Tự kiểm tra

**04.02A.** Cosine [1,0] và [0,1] bằng gì?

**04.02B.** Score 0.8 có nghĩa câu trả lời chắc đúng 80% không?

---

**Đáp án ngắn:**

- **04.02A:** Bằng **`0`** (hai vector vuông góc, tích vô hướng bằng 0).
- **04.02B:** **Không.** `0.8` chỉ là điểm tương đồng vector tương đối của bộ retrieval (không phải xác suất đúng sự thật); đoạn có score 0.8 vẫn có thể chứa nội dung trái nghĩa, thiếu điều kiện hoặc bị generator diễn giải sai.

[Mục lục phần](../README.md) · [Bài trước](../../04-embeddings-and-search/lessons/01-tfidf-as-a-baseline.md) · [Bài tiếp](../../04-embeddings-and-search/lessons/03-semantic-model-and-vector-space.md)
