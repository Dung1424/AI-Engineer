# Bài 06.01 — RAG có hai luồng cần đọc riêng

## 1. Tách rõ Luồng Offline (Indexing) và Luồng Online (Query)

Một hệ thống RAG chuẩn luôn tách thành hai luồng chạy ở hai thời điểm khác nhau:

```mermaid
flowchart TD
    subgraph OFF["Luồng Offline (Chạy khi tài liệu thay đổi: library-rag-index)"]
        D["Đọc tài liệu nguồn"] --> CH["Chia chunk + gắn metadata"] --> IDX["Tính TF-IDF / Embeddings → Lưu Index Artifact"]
    end
    subgraph ON["Luồng Online (Chạy cho mỗi câu hỏi: /ask)"]
        Q["Câu hỏi người dùng"] --> RET["Tìm trong Index đã nạp sẵn"] --> PACK["Lọc score & đóng gói Context"] --> GEN["Trả lời / Abstain + Kiểm Citation"]
    end
    IDX -.->|"Nạp sẵn 1 lần"| RET
```

- **Mỗi query KHÔNG phải ingest lại toàn bộ tài liệu!** Ingest, chunking và lập chỉ mục đã làm sẵn ở Luồng Offline; Luồng Online chỉ biến câu hỏi thành vector, tìm trong index sẵn có và sinh phản hồi trong tích tắc.

## 2. Gọi đúng tên chế độ `offline_extractive` của project

Trong project **Thư viện Mây**, khi chưa kết nối Ollama hay API LLM bên ngoài, hệ thống chạy ở chế độ mặc định **`offline_extractive`**:

- Chế độ này dùng TF-IDF tìm đoạn phù hợp nhất và **trích nguyên đoạn văn bản có sẵn kèm ID nguồn** — nó **KHÔNG hề gọi LLM để sinh văn bản mới!**
- Tại sao chế độ này cực kỳ đáng giá? Vì nó giúp bạn kiểm thử sạch sẽ toàn bộ đường ống kỹ thuật (ingestion, chunking, indexing, filtering, context packing, citation schema, FastAPI) với **chi phí bằng 0 và tốc độ tức thì**, trước khi cắm LLM thật vào để đánh giá tầng Generation!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa rõ 2 luồng tách biệt và nhãn `mode = "offline_extractive"` minh bạch trong phản hồi:

```python
# Luồng Offline: chạy 1 lần tạo index sẵn
offline_index = [
    {"chunk_id": "doc_fee#0", "text": "Phí thẻ thành viên mỗi năm là 120.000đ."},
    {"chunk_id": "doc_hours#0", "text": "Thư viện mở cửa từ 08:00 đến 20:00."},
]


# Luồng Online: chỉ tra trên offline_index sẵn có (KHÔNG đọc/ingest lại file!)
def ask_offline_extractive(question: str, index: list[dict]) -> dict:
    q_words = set(question.lower().split())
    best = max(index, key=lambda c: len(q_words & set(c["text"].lower().split())))
    overlap = len(q_words & set(best["text"].lower().split()))
    if overlap == 0:
        return {"mode": "offline_extractive", "abstained": True, "answer": "Không tìm thấy bằng chứng.", "citations": []}
    return {
        "mode": "offline_extractive",
        "abstained": False,
        "answer": best["text"],
        "citations": [best["chunk_id"]],
    }


print("Câu hỏi có trong kho:", ask_offline_extractive("Phí thẻ mỗi năm?", offline_index))
print("Câu hỏi ngoài kho:   ", ask_offline_extractive("Giá vé xem phim?", offline_index))
```

## 4. Tự kiểm tra

**06.01A.** Mỗi query có phải ingest lại toàn bộ tài liệu không?

**06.01B.** Offline_extractive có đang sinh bằng LLM không?

---

**Đáp án ngắn:**

- **06.01A:** **Không.** Ingestion và indexing thuộc luồng offline (chạy trước hoặc khi tài liệu cập nhật); mỗi query online chỉ truy xuất trên index đã nạp sẵn.
- **06.01B:** **Không.** `offline_extractive` chỉ trích xuất nguyên văn đoạn chunk khớp nhất kèm ID nguồn mà không gọi LLM sinh văn bản.

[Mục lục phần](../README.md) · [Bài trước](../../05-documents-and-indexing/lessons/04-vector-stores-and-access.md) · [Bài tiếp](../../06-rag-and-grounding/lessons/02-context-packing-and-evidence.md)
