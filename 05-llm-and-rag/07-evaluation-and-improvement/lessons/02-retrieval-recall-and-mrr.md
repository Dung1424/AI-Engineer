# Bài 07.02 — Đo retrieval: Recall@k và MRR

## 1. Hai thước đo cốt lõi của tầng Retrieval

Trước khi chấm câu trả lời của LLM, bạn phải biết **tầng Retrieval có kéo đúng tài liệu lên Top-k hay không**. Hai chỉ số quan trọng nhất:

1. **`Recall@k` (Độ phủ trong Top-k):** trong tập các tài liệu đúng (Relevant Gold), bộ tìm kiếm đã kéo được bao nhiêu phần trăm vào `Top-k`?
   $$\text{Recall@}k = \frac{\lvert \text{Relevant} \cap \text{Top-}k \rvert}{\lvert \text{Relevant} \rvert}$$
2. **`RR` (Reciprocal Rank) và `MRR` (Mean Reciprocal Rank):** tài liệu đúng **đầu tiên** nằm ở hạng số mấy?
   $$\text{RR} = \frac{1}{\text{rank}_{\text{first\_hit}}} \quad (\text{or } 0 \text{ if no hit in Top-}k)$$
   `MRR` đơn giản là trung bình cộng `RR` trên tất cả các câu hỏi có đáp án.

> **Thử kéo trực tiếp ở Phòng thí nghiệm LLM & RAG bên trên:** mở tab **Recall@k & MRR** — mặc định đã đặt sẵn đúng bài toán **`Relevant = {A, C}`** và xếp hạng **`[B, A, D]`** ở `k = 3`! Bấm nút **↑ Đẩy lên** để xem `Recall@3` và `RR` thay đổi ngay trước mắt.

## 2. Tự tính tay với `Relevant = {A, C}` và `rank = [B, A, D]`

- Top-3 gồm `[B, A, D]`:
  - Số tài liệu đúng kéo được vào Top-3: chỉ có **`A`** (`1` trên tổng `2` tài liệu đúng `{A, C}`).
  - **`Recall@3`** $= \frac{1}{2} = \mathbf{0.5}$
- Tài liệu đúng đầu tiên (`A`) nằm ở **hạng `#2`** (`B` ở hạng 1, `A` ở hạng 2):
  - **`RR`** $= \frac{1}{2} = \mathbf{0.5}$

## 3. Đừng nhầm lẫn: Document-level Metric ≠ Chunk-level Metric!

Giả sử file `policy.md` có 10 chunk (`policy#0` đến `policy#9`), nhưng đáp án nằm ở **`policy#7`**. Nếu bộ tìm kiếm kéo về **`policy#0`** (phần giới thiệu chung, không có đáp án):
- **Document-level `Recall@3`:** chấm **`1.0`** (vì trúng tên file `policy.md`!).
- **Chunk-level `Recall@3`:** chấm **`0.0`** (vì kéo nhầm đoạn không chứa đáp án!).

Do đó, **Document-level và Chunk-level metric KHÔNG luôn giống nhau!** Trong RAG thực tế, Document-level dễ gán nhãn hơn nhưng hay lạc quan quá mức nếu file dài — nên cần ghi rõ bạn đang đo ở cấp độ nào.

## 4. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để tự tính `Recall@3` và `RR` cho `Relevant = {A, C}`, `rank = [B, A, D]`:

```python
def recall_at_k(relevant: set[str], ranked: list[str], k: int) -> float:
    top_k = ranked[:k]
    hits = sum(1 for item in top_k if item in relevant)
    return hits / len(relevant) if relevant else 0.0


def reciprocal_rank(relevant: set[str], ranked: list[str], k: int) -> float:
    for rank, item in enumerate(ranked[:k], start=1):
        if item in relevant:
            return 1.0 / rank
    return 0.0


rel = {"A", "C"}
ranked = ["B", "A", "D"]
print(f"Relevant={rel}, Ranked={ranked}")
print(f"Recall@3 = {recall_at_k(rel, ranked, k=3):.2f}")
print(f"RR@3     = {reciprocal_rank(rel, ranked, k=3):.2f}")
```

## 5. Tự kiểm tra

**07.02A.** Relevant {A,C}, rank [B,A,D] có Recall@3 và RR bao nhiêu?

**07.02B.** Có phải document-level và chunk-level metric luôn giống nhau?

---

**Đáp án ngắn:**

- **07.02A:** **`Recall@3 = 0.5`** (trúng `A` trong `{A, C}`, tức `1/2`) và **`RR = 0.5`** (hit đầu tiên `A` đứng ở hạng 2, tức `1/2`).
- **07.02B:** **Không.** Một truy vấn có thể tìm trúng đúng tài liệu (`document-level = 1`) nhưng lại kéo nhầm đoạn chunk không chứa đáp án (`chunk-level = 0`), đặc biệt khi tài liệu dài gồm nhiều chunk.

[Mục lục phần](../README.md) · [Bài trước](../../07-evaluation-and-improvement/lessons/01-gold-questions-and-splits.md) · [Bài tiếp](../../07-evaluation-and-improvement/lessons/03-answer-quality-and-metric-limits.md)
