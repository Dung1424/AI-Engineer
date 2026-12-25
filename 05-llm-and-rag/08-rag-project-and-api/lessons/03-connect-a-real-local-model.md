# Bài 08.03 — Kết nối model và embeddings thật

## 1. Kiến trúc Module hóa: ghép tự do Retriever và Generator theo nhu cầu

Vì tầng **Retrieval** và tầng **Generation** được tách hoàn toàn độc lập, bạn không hề bị ép phải "đổi cả hai cùng lúc"! Bốn tổ hợp sau đều hoàn toàn hợp lệ:

| Cấu hình | Tầng Retrieval | Tầng Generation | Khi nào rất hợp lý? |
| --- | --- | --- | --- |
| 1. Offline chuẩn | TF-IDF | `offline_extractive` | Học luồng, debug nhanh, chạy CI 0 chi phí |
| **2. TF-IDF + LLM thật** | **TF-IDF** | **Ollama / Cloud LLM thật** | **Hoàn toàn hợp lệ!** Khi kho tài liệu nhỏ, từ khóa rõ, chỉ cần LLM tổng hợp ngôn ngữ tự nhiên & biết từ chối câu gần miền |
| 3. Semantic + Extractive | Embedding model thật | Trích đoạn nguyên văn | Khi cần tìm đồng nghĩa tốt nhưng yêu cầu câu trả lời 100% nguyên văn không biên tập |
| 4. Full Neural RAG | Hybrid (TF-IDF + Embedding) | LLM thật | Hệ thống sản xuất hoàn chỉnh cho kho tri thức lớn |

```mermaid
flowchart LR
    Q["Câu hỏi"] --> R["TF-IDF Retriever<br/>(nhanh, khớp chính xác từ khóa)"]
    R -->|"Context chunks + ID"| G["LLM Generator thật (Ollama / Cloud)<br/>(tổng hợp tự nhiên + phát hiện câu gần miền để abstain)"]
    G --> V["Kiểm Schema + Citation IDs"]
```

## 2. Quy tắc trung thực về bằng chứng: Test Adapter giả ≠ Đo Model thật!

Khi dự án dùng `httpx.MockTransport` trong `pytest` để kiểm thử Ollama adapter:
- Bộ test đó chứng minh code Python của bạn **gửi đúng URL, đúng JSON payload, xử lý đúng timeout/HTTP 500 và parse đúng cấu trúc phản hồi**.
- **Nó KHÔNG BAO GIỜ thay thế được phép đo chất lượng trên model thật!** Chỉ khi bạn thực sự chạy `library-rag-evaluate` nối với model Ollama/Cloud đang sống (ghi rõ tên model, bản lượng tử hóa, `temperature`, prompt version) thì bạn mới có bằng chứng thật về tỷ lệ trả lời đúng, độ bám nguồn (faithfulness) và độ trễ thực tế.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây kiểm tra bảng cấu hình tổ hợp hợp lệ giữa Retriever và Generator, kèm nhãn minh bạch loại bằng chứng mà mỗi lần chạy tạo ra:

```python
combos = [
    ("tfidf", "offline_extractive", "Kiểm chứng luồng RAG & rule (không đo LLM)"),
    ("tfidf", "ollama_real_llm", "Hợp lệ! Kết hợp tìm từ khóa nhanh + LLM thật tổng hợp & abstain"),
    ("ollama_embed", "ollama_real_llm", "Đầy đủ semantic retrieval + LLM thật (cần reindex & tune lại threshold)"),
    ("tfidf", "mock_transport", "Chỉ kiểm hợp đồng HTTP adapter — KHÔNG thay phép đo model thật!"),
]

for ret, gen, meaning in combos:
    print(f"[{ret:12s} + {gen:18s}] -> {meaning}")
```

## 4. Tự kiểm tra

**08.03A.** TF-IDF retrieval + LLM generator thật có hợp lệ không?

**08.03B.** Test adapter giả có thay phép đo model thật không?

---

**Đáp án ngắn:**

- **08.03A:** **Có, hoàn toàn hợp lệ.** Tầng retrieval và tầng generation độc lập nhau; TF-IDF tìm đoạn nhanh kèm LLM thật tổng hợp và kiểm tra căn cứ là một cấu hình thực tế rất phổ biến để bắt đầu.
- **08.03B:** **Không.** Test adapter giả (mock HTTP) chỉ xác minh hợp đồng kỹ thuật của code gọi mạng/parse dữ liệu, hoàn toàn không đo được khả năng hiểu ngữ cảnh, độ trung thực hay độ trễ của model thật.

[Mục lục phần](../README.md) · [Bài trước](../../08-rag-project-and-api/lessons/02-run-index-ask-and-api.md) · [Bài tiếp](../../08-rag-project-and-api/lessons/04-completion-and-next-stage.md)
