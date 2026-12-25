# Bài 02.04 — Cosine: so hướng sau khi bỏ độ dài

> **Bấm lần lượt 4 nút mẫu ở khung Mô phỏng phía trên** (*Cùng hướng → Dài gấp đôi → Vuông góc 90° → Ngược chiều*) để khắc sâu 3 mốc `1`, `0`, `-1` của Cosine Similarity!

## 1. Hiểu nhanh & Dùng ở đâu trong AI?

**Cosine Similarity** đo độ giống nhau về **hướng** giữa hai vector bằng cách **bỏ qua độ dài**:

$$
\operatorname{cosine}(q, a) = \frac{q \cdot a}{\|q\|_2 \, \|a\|_2}
$$

| Giá trị Cosine | Góc giữa 2 vector | Ý nghĩa thực tế trong AI |
| --- | ---: | --- |
| **`+1.0`** | `0°` (Cùng hướng) | Nội dung / tỷ lệ đặc trưng giống hệt nhau (dù một bên dài gấp đôi) |
| **`0.0`** | `90°` (Vuông góc) | Không liên quan / không chung chiều đặc trưng nào |
| **`-1.0`** | `180°` (Ngược chiều) | Hai hướng hoàn toàn đối nghịch |

- **Dùng trực tiếp ở Repo 02 (Document RAG) & Repo 05 (Semantic Search):** Câu hỏi của khách hàng là vector `q`, hàng nghìn đoạn tài liệu là các vector `a₁, a₂, ...` — hệ thống tính `cosine(q, aᵢ)` rồi lấy **Top-K đoạn có Cosine cao nhất** đưa vào prompt LLM!

## 2. Tính tay từng bước: Xếp hạng 3 tài liệu

Giả sử từ điển gồm 3 từ `[python, data, cooking]`, câu hỏi `q = [1, 1, 0]` (*"python data"*):

| Tài liệu | Vector | `q · doc` | `‖q‖ × ‖doc‖` | Cosine | Xếp hạng |
| --- | --- | ---: | ---: | ---: | :---: |
| **Doc A** (*lặp từ gấp đôi*) | `[2, 2, 0]` | `4` | `√2 × √8 = 4` | **`1.000`** | **#1** |
| **Doc B** (*khớp 1 từ*) | `[1, 0, 0]` | `1` | `√2 × 1 ≈ 1.414` | **`0.707`** | **#2** |
| **Doc C** (*khác chủ đề*) | `[0, 0, 3]` | `0` | `√2 × 3 ≈ 4.243` | **`0.000`** | **#3** |

## 3. Chạy thử ngay bằng Python

```python
import numpy as np

def cosine_sim(u: np.ndarray, v: np.ndarray) -> float:
    denom = np.linalg.norm(u) * np.linalg.norm(v)
    if denom < 1e-12:
        raise ValueError("Không tính được cosine khi có vector 0")
    return float((u @ v) / denom)

q = np.array([1, 1, 0])
docs = {"Doc A": [2, 2, 0], "Doc B": [1, 0, 0], "Doc C": [0, 0, 3]}
ranked = sorted(
    ((name, cosine_sim(q, np.array(vec))) for name, vec in docs.items()),
    key=lambda item: item[1],
    reverse=True,
)
for name, score in ranked:
    print(f"{name}: cosine = {score:.3f}")
```

## 4. Cạm bẫy hay gặp khi làm AI

- **Đọc Cosine như "% xác suất giống nhau":** `cosine = 0.70` không có nghĩa là *"70% đúng"*, mà chỉ là điểm so sánh tương đối để xếp hạng (một số model embedding phổ biến có điểm nền tự nhiên quanh `0.5–0.8`).
- **Truy vấn ra vector `0`:** Khi câu hỏi không chứa từ nào trong từ điển (hoặc input rỗng), mẫu số bằng `0` — phải trả *"không đủ tín hiệu"* chứ không gán bừa `0` rồi trả đại kết quả đầu tiên.

## Tự làm

**02.04A.** Tính `cosine([1,0],[1,1])` và giải thích độ dài có được giữ lại không.

**02.04B.** Cosine của `[2,4]` với `[1,2]` bằng `1`. Khoảng cách hai vector có bằng `0` không?

> **Mẹo kiểm nhanh:** Câu A: `dot = 1`, `‖[1,0]‖ = 1`, `‖[1,1]‖ = √2`; câu B tính thử `‖[2,4] - [1,2]‖` để thấy cùng hướng chưa chắc cùng điểm!

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính và xếp hạng tài liệu bằng Cosine, xử lý được vector `0` và giải thích vì sao Cosine khác với khoảng cách Euclidean.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/03-length-and-distance.md) · [Bài tiếp](../../02-linear-algebra/lessons/05-matrices-and-batches.md)
