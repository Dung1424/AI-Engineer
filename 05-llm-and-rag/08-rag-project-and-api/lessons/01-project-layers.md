# Bài 08.01 — Project hỏi đáp: các module làm gì

## 1. Bản đồ kiến trúc gọn sạch của `library_rag`

Project cuối Chặng 5 tổ chức các module theo đúng ranh giới trách nhiệm mà ta đã luyện từ Chặng 3 & Chặng 4:

```mermaid
flowchart TD
    subgraph OFF["Module Offline (Indexing)"]
        ING["ingestion.py<br/>Đọc Markdown, gắn doc_id & hash"] --> CHK["chunking.py<br/>Cắt chunk + offset [start, end)"]
        CHK --> IDX["indexing.py<br/>Fit TF-IDF / Embeddings → Lưu Artifact + Fingerprint"]
    end
    subgraph ON["Module Online (Query & API)"]
        SCH["schemas.py<br/>Pydantic Validate Request/Response (KHÔNG chứa logic fit!)"] --> API["api.py (FastAPI)<br/>Định tuyến /health, /ask"]
        API --> SVC["service.py<br/>Retrieve → Pack Context → Generate/Abstain → Validate Citations"]
        SVC --> ADP["adapters/<br/>Offline Extractive hoặc Ollama HTTP"]
    end
    IDX -.->|"Nạp sẵn artifact 1 lần"| SVC
```

## 2. Hai hiểu nhầm kiến trúc cần dứt điểm ngay

1. **Indexing (`library-rag-index`) KHÔNG hề huấn luyện (train) chat model!**
   - Lệnh indexing chỉ đọc văn bản nguồn, cắt chunk và xây dựng chỉ mục tìm kiếm (fit bộ TF-IDF hoặc gọi embedding model tính vector cho chunk rồi lưu ra đĩa).
   - Trọng số của LLM sinh câu trả lời (chat model) **giữ nguyên 100% không thay đổi**.
2. **Schema HTTP (`schemas.py` / Pydantic) TUYỆT ĐỐI KHÔNG chứa trực tiếp logic `fit` vectorizer hay xử lý tìm kiếm!**
   - Nhiệm vụ duy nhất của lớp Schema là **kiểm tra hợp đồng dữ liệu vào/ra** (độ dài câu hỏi hợp lệ, trường bắt buộc, kiểu JSON trả về).
   - Trộn logic `fit` hay truy vấn vào Schema vừa phá vỡ nguyên tắc tách lớp (khó test độc lập, dễ gây rò rỉ/chậm request), vừa vi phạm quy tắc luồng phục vụ chỉ đọc (*read-only*).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cách tách sạch lớp `AskRequest` (chỉ kiểm tra đầu vào) khỏi lớp `RagService` (chỉ suy luận trên index đã dựng sẵn):

```python
from dataclasses import dataclass


@dataclass
class AskRequest:
    question: str
    top_k: int = 3

    def validate(self) -> None:
        if not self.question or not self.question.strip():
            raise ValueError("Câu hỏi không được để trống.")
        if not (1 <= self.top_k <= 10):
            raise ValueError("top_k phải nằm trong khoảng 1..10.")


req = AskRequest(question="Phí thẻ thành viên mỗi năm bao nhiêu?", top_k=3)
req.validate()
print("Schema chỉ kiểm tra hợp đồng đầu vào -> hợp lệ:", req)
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 02 (`projects/02-rag-knowledge-base`):** Được tổ chức đúng theo kiến trúc tách lớp này — tách riêng `ingest/index`, `retriever`, `generator adapter`, `schemas` và `FastAPI routes`, giúp bạn dễ dàng nâng cấp từ TF-IDF lên Vector Embedding hoặc đổi từ Ollama sang Cloudflare AI chỉ bằng cách thay 1 adapter.

## 5. Tự kiểm tra

**08.01A.** Indexing có train chat model không?

**08.01B.** Schema HTTP có nên chứa trực tiếp logic fit vectorizer không?

---

**Đáp án ngắn:**

- **08.01A:** **Không.** Indexing chỉ xử lý tài liệu, chia chunk và xây dựng chỉ mục tìm kiếm (TF-IDF/embeddings), không hề huấn luyện hay cập nhật trọng số chat model.
- **08.01B:** **Không.** Schema HTTP chỉ chịu trách nhiệm xác thực hợp đồng request/response; logic lập chỉ mục (`fit`) phải nằm riêng ở luồng offline indexing.

[Mục lục phần](../README.md) · [Bài trước](../../07-evaluation-and-improvement/lessons/04-error-analysis-and-experiments.md) · [Bài tiếp](../../08-rag-project-and-api/lessons/02-run-index-ask-and-api.md)
