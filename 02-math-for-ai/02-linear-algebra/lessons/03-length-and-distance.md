# Bài 02.03 — Độ dài và khoảng cách: đo hai câu hỏi khác nhau

> **Xem chỉ số `độ dài` của hai mũi tên `a` và `b` ở khung Mô phỏng phía trên** khi bạn đổi dấu tọa độ (ví dụ `[3, 4]` sang `[-3, -4]`) — độ dài luôn không âm!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

Độ dài (**Norm L2**) và **Khoảng cách Euclidean** thực ra chỉ là **định lý Pythagoras mở rộng cho nhiều chiều**:

$$
\|a\|_2 = \sqrt{\sum_{j=1}^{d} a_j^2}, \qquad \text{distance}(a, b) = \|a - b\|_2
$$

| Đại lượng | Hỏi điều gì? | Ví dụ với `a=[3,4]`, `b=[1,2]` | Dùng ở đâu trong AI? |
| --- | --- | --- | --- |
| **Norm `‖a‖₂`** | Mũi tên `a` dài bao nhiêu tính từ gốc `(0,0)`? | `√(3² + 4²) = 5` | Chuẩn hóa vector embedding (L2 norm), **Weight Decay / L2 Regularization** phạt trọng số quá lớn |
| **Distance `‖a - b‖₂`** | Điểm `a` cách điểm `b` bao xa? | `‖[2, 2]‖ = √8 ≈ 2.83` | Phân cụm K-Means, tìm láng giềng gần nhất (kNN), đo khoảng cách giữa 2 khung xe trong **Repo 12** |

## 2. Chuẩn hóa vector về độ dài 1 (Unit Vector)

Khi chia mỗi tọa độ của vector `a ≠ 0` cho chính độ dài `‖a‖` của nó, ta thu được **vector đơn vị dài đúng bằng 1**:
- Ví dụ `a = [3, 4]` có `‖a‖ = 5` → `a_unit = [3/5, 4/5] = [0.6, 0.8]`.
- Kiểm tra lại: $\sqrt{0.6^2 + 0.8^2} = \sqrt{0.36 + 0.64} = 1.0$.
- **Lợi ích cực lớn:** Sau khi mọi vector embedding đều chuẩn về độ dài `1`, phép **Dot Product chính là Cosine Similarity** luôn (tính tìm kiếm nhanh gấp đôi!).

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

a = np.array([3.0, 4.0])
b = np.array([1.0, 2.0])
c = np.array([6.0, 8.0])

norm_a = np.linalg.norm(a)
dist_ab = np.linalg.norm(a - b)
dist_ac = np.linalg.norm(a - c)
a_unit = a / norm_a

print(f"Norm(a) = {norm_a} | dist(a,b) = {dist_ab:.3f} | dist(a,c) = {dist_ac:.3f}")
print(f"Vector đơn vị a/||a|| = {a_unit} -> norm mới = {np.linalg.norm(a_unit):.2f}")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Chênh lệch thang đo giữa các cột:** Nếu cột 1 là *tuổi* (`20–60`) còn cột 2 là *thu nhập VND* (`10.000.000–50.000.000`), khoảng cách Euclidean sẽ bị cột tiền đè bẹp hoàn toàn! Cần chuẩn hóa thang đo ở Phần 03 trước khi đo khoảng cách.
- **Chia cho vector `0`:** Với `[0, 0]`, `norm = 0` nên không thể chia; luôn kiểm tra `norm > 1e-9`.
- **Nhầm chuẩn hóa theo hàng (L2 norm = 1) với chuẩn hóa theo cột (Z-score):** Bài này chia 1 hàng vector cho độ dài của chính nó; bài 03.05 mới chuẩn hóa theo cột qua nhiều mẫu.

## Tự làm

**02.03A.** Tính `norm([5,12])` và khoảng cách từ `[5,12]` tới `[5,0]`.

**02.03B.** Chuẩn `[0,4]` về độ dài `1`. Có làm tương tự với `[0,0]` được không?

> **Mẹo kiểm nhanh:** Câu A: `5² + 12² = 25 + 144 = 169 = 13²`; hiệu `[5,12] - [5,0] = [0,12]`.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt rõ Norm với Distance, tự chuẩn được một vector về độ dài `1` và biết khi nào chênh lệch đơn vị làm méo khoảng cách.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/02-dot-product.md) · [Bài tiếp](../../02-linear-algebra/lessons/04-cosine-similarity.md)
