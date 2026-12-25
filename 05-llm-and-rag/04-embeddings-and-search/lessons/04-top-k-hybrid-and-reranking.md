# Bài 04.04 — Top-k, hybrid và reranking

## 1. Kiến trúc Tìm kiếm 2 Giai đoạn (Retrieval → Reranking)

Ngoài thực tế, kết hợp ưu điểm của cả từ khóa và ngữ nghĩa thường đi theo đường ống chuẩn công nghiệp sau:

```mermaid
flowchart LR
    Q["Câu hỏi người dùng"] --> LEX["Lexical (BM25 / TF-IDF)<br/>Khớp mã đơn, từ khóa chính xác"]
    Q --> SEM["Semantic (Embedding)<br/>Khớp đồng nghĩa, diễn đạt khác"]
    LEX & SEM --> FUS["Hybrid Fusion (RRF / Weighted)<br/>Lấy Top-20 ứng viên (Candidate Set)"]
    FUS --> RR["Cross-Encoder Reranker<br/>Đọc sâu (Query + Chunk) → Xếp lại Top-3"]
```

## 2. Hai sự thật quan trọng giúp bạn không đặt kỳ vọng sai

1. **Reranker KHÔNG THỂ lấy được đoạn văn nằm ngoài `candidate set`!**
   - Reranker (như Cross-Encoder) chỉ làm nhiệm vụ **xếp hạng lại** danh sách ứng viên (ví dụ Top-20) mà tầng Retrieval đầu tiên đã vớt lên.
   - Nếu tầng Retrieval đầu tiên bỏ sót đoạn tài liệu chứa đáp án (không có trong Top-20), thì dù Reranker có thông minh đến mấy cũng **bó tay hoàn toàn**! Vì vậy trước khi thêm Reranker, phải đảm bảo `Recall@candidate_k` đã đủ cao.
2. **`Top-3` KHÔNG bảo đảm cả 3 đoạn đều liên quan!**
   - `Top-k` chỉ là phép **cắt lấy đúng `k` đoạn có điểm cao nhất** trong kho.
   - Nếu kho chỉ có 1 đoạn liên quan (hoặc 0 đoạn với câu hỏi ngoài miền!), `Top-3` vẫn sẽ bốc đủ 3 đoạn — nghĩa là 2 hoặc cả 3 đoạn còn lại chỉ là **nhiễu điểm thấp**! Đó là lý do luôn cần kết hợp **ngưỡng lọc (`min_score`)** chứ không lấy mù quáng mọi phần tử trong `Top-k`.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để thấy: (1) Hybrid RRF (*Reciprocal Rank Fusion*) kết hợp hai danh sách xếp hạng, và (2) Reranker không thể cứu đoạn bị rơi ngoài tập ứng viên:

```python
# Kết hợp hạng từ Lexical và Semantic bằng RRF: score = sum(1 / (k_rrf + rank))
lexical_rank = ["doc_fee", "doc_hours", "doc_borrow"]
semantic_rank = ["doc_borrow", "doc_fee", "doc_hours"]

k_rrf = 60
rrf_scores: dict[str, float] = {}
for ranking in [lexical_rank, semantic_rank]:
    for rank, doc_id in enumerate(ranking, start=1):
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + 1.0 / (k_rrf + rank)

fused = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
print("Kết quả Hybrid RRF:", [(d, round(s, 5)) for d, s in fused])

# Minh họa Top-3 vẫn có thể chứa nhiễu nếu không lọc min_score
top3_with_scores = [("doc_fee", 0.82), ("doc_hours", 0.11), ("doc_rules", 0.05)]
filtered = [(d, s) for d, s in top3_with_scores if s >= 0.25]
print("Top-3 thô:", top3_with_scores)
print("Sau lọc ngưỡng min_score=0.25:", filtered)
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 05 (`projects/05-semantic-search`):** Kết hợp tìm kiếm từ khóa và ngữ nghĩa (Hybrid) giúp vừa tìm chính xác mã lỗi kỹ thuật, vừa tìm trúng các câu hỏi mô tả bằng lời thông thường của người dùng.

## 5. Tự kiểm tra

**04.04A.** Reranker có lấy được đoạn ngoài candidate set không?

**04.04B.** Top-3 có bảo đảm ba đoạn đều liên quan không?

---

**Đáp án ngắn:**

- **04.04A:** **Không.** Reranker chỉ chấm lại và sắp xếp thứ tự trên các ứng viên đã được tầng retrieval đầu tiên trả về; đoạn bị sót ngoài candidate set không thể xuất hiện lại.
- **04.04B:** **Không.** `Top-3` chỉ lấy 3 đoạn có điểm cao nhất trong tập ứng viên bất kể điểm cao hay thấp; có thể chỉ 1 đoạn hoặc không đoạn nào thực sự liên quan nếu không kèm ngưỡng lọc.

[Mục lục phần](../README.md) · [Bài trước](../../04-embeddings-and-search/lessons/03-semantic-model-and-vector-space.md) · [Bài tiếp](../../05-documents-and-indexing/lessons/01-ingestion-and-metadata.md)
