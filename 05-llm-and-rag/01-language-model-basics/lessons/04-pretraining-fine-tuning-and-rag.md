# Bài 01.04 — Pretraining, fine-tuning và RAG

## 1. Khi cần model biết tri thức mới: chọn cái nào trong 3 cách?

Nhiều đội dự án mắc sai lầm tốn kém: vừa thấy chatbot trả lời sai chính sách nội bộ liền đòi đi **fine-tune LLM**! Hãy đặt 3 kỹ thuật vào đúng vai trò của chúng:

| Kỹ thuật | Làm gì với `weights`? | Mạnh nhất cho việc gì? | Khi dữ liệu nội bộ đổi hôm nay? |
| --- | --- | --- | --- |
| **Pretraining** | Huấn luyện từ đầu trên hàng nghìn tỷ token | Học ngôn ngữ, suy luận nền, kiến thức phổ thông | Không thực tế (tốn hàng triệu USD) |
| **Fine-tuning (SFT / LoRA)** | Cập nhật trọng số trên bộ mẫu chuyên biệt | Đổi **phong cách, định dạng, giọng điệu, tuân thủ lệnh**, tác vụ chuyên sâu | Phải thu mẫu + train lại + kiểm chứng lại |
| **RAG (Retrieval-Augmented Generation)** | **KHÔNG động vào `weights` LLM!** | Tra cứu **tài liệu nội bộ, chính sách cập nhật liên tục, cần trích dẫn nguồn** | Chỉ cần **Reindex** tệp tài liệu mới trong vài giây! |

```mermaid
flowchart LR
    Q["Chính sách mới cập nhật?"] -->|"Cần tri thức động & trích nguồn"| RAG["Dùng RAG: Reindex tài liệu<br/>(KHÔNG đụng vào weights LLM)"]
    Q -->|"Cần đổi phong cách / format chặt"| FT["Cân nhắc Fine-tuning<br/>(sau khi đã thử Prompt + RAG)"]
```

## 2. Tư duy gỡ lỗi RAG số 1: Retrieval trượt thì đừng vội đổi LLM!

Giả sử người dùng hỏi *"Phí thẻ thành viên bao nhiêu?"* và hệ thống trả lời sai hoặc nói không tìm thấy, sau khi kiểm tra log bạn thấy **bộ Retrieval đã bỏ lỡ không tìm ra đoạn tài liệu chứa phí thẻ**.

**Điều bạn PHẢI kiểm tra trước tiên là toàn bộ tầng dữ liệu & Retrieval:**
1. Tài liệu nguồn đã được **ingest & reindex** đúng bản mới nhất chưa?
2. **Parser / Chunking** có làm mất số liệu hay cắt đôi quy tắc và điều kiện không?
3. **Cách tìm kiếm (TF-IDF / Embedding / từ đồng nghĩa / `top_k` / ngưỡng `min_score`)** có bị lệch từ khóa hoặc quá khắt khe không?

Thay LLM to gấp 10 lần cũng **vô ích** nếu đoạn văn chứa đáp án chưa từng được đưa vào context cho LLM đọc!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa một bảng chẩn đoán nhanh xem lỗi RAG nằm ở tầng **Retrieval** hay tầng **Generation**:

```python
cases = [
    {"q": "Phí thẻ năm?", "retrieved_has_gold": False, "answer_correct": False},
    {"q": "Giờ mở cửa?", "retrieved_has_gold": True, "answer_correct": False},
    {"q": "Gia hạn sách?", "retrieved_has_gold": True, "answer_correct": True},
]

for c in cases:
    if not c["retrieved_has_gold"]:
        action = "Kiểm tra Ingestion, Chunking, Index và Retrieval trước!"
    elif not c["answer_correct"]:
        action = "Retrieval đã trúng -> kiểm tra Context Packing, Prompt và Generator."
    else:
        action = "ĐẠT cả Retrieval lẫn Generation."
    print(f"Câu hỏi '{c['q']:14s}' -> {action}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 02 (`projects/02-rag-knowledge-base`) & Repo 10 (`projects/10-ops-copilot-agent`):** Cả hai hệ thống cập nhật sổ tay quy trình hoàn toàn qua bước **Reindex tài liệu** mà không bao giờ phải train lại trọng số Llama/Qwen — vừa nhanh, vừa rẻ, vừa có mã trích dẫn từng điều khoản rõ ràng.

## 5. Tự kiểm tra

**01.04A.** Reindex có nhất thiết cập nhật weights LLM không?

**01.04B.** Retrieval bỏ lỡ đoạn đúng thì nên kiểm tra gì trước?

---

**Đáp án ngắn:**

- **01.04A:** **Không.** Reindex chỉ xây dựng lại chỉ mục tài liệu (chunk + TF-IDF/vector embedding) cho tầng Retrieval, giữ nguyên hoàn toàn trọng số LLM.
- **01.04B:** Kiểm tra tầng dữ liệu và Retrieval trước: tài liệu đã được ingest/reindex đúng chưa, parser/chunking có làm mất ngữ cảnh không, truy vấn/embedding/từ khóa, `top_k` và ngưỡng điểm lọc có bỏ sót đoạn đúng không.

[Mục lục phần](../README.md) · [Bài trước](../../01-language-model-basics/lessons/03-embeddings-context-and-position.md) · [Bài tiếp](../../02-transformer-and-generation/lessons/01-attention-by-hand.md)
