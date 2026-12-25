# Chặng 5 — LLM và RAG từ token tới hỏi đáp có nguồn

**Bắt đầu ở [01.01 Language model học gì?](01-language-model-basics/lessons/01-what-a-language-model-learns.md).** Bạn có thể kéo thử ngay **Phòng thí nghiệm LLM & RAG tương tác** và bấm **Chạy thử** code Python ngay trong từng bài học trước khi cài môi trường chạy project cục bộ. Chưa cần tải model lớn hoặc có API key để bắt đầu.

Chặng có **8 phần, 32 bài nhỏ, 64 câu luyện có đáp án riêng**, **Phòng thí nghiệm LLM & RAG 6 chế độ tương tác**, **8 lab và 12 hàm tự viết**. Có thêm một Transformer ký tự cực nhỏ để quan sát training thật, cùng project hỏi đáp tài liệu tách rõ retrieval, context, generation và kiểm tra nguồn.

## Phòng thí nghiệm LLM & RAG tương tác ngay trong App học

Mở bất kỳ bài học nào của Chặng 5 trên App học, thanh **Phòng thí nghiệm LLM & RAG** cung cấp 6 mô phỏng trực tiếp:

1. **Token & Sampling T:** gõ thử tiếng Việt có dấu để so `len(text)` vs UTF-8 bytes vs ước lượng BPE, kéo **Temperature `T`** (`0.2..2.5`) và **Top-k** để xem phân phối Softmax phẳng hay nhọn.
2. **Attention & Mask:** bật tắt **Causal Mask** trên ma trận 3×3 và kéo score để xem trọng số Attention tự động chặn token tương lai.
3. **TF-IDF & Cosine:** thử 3 nhóm câu hỏi (khớp từ khóa, đồng nghĩa khác từ, ngoài miền) giữa **Lexical TF-IDF**, **Semantic Cosine** và **Hybrid**, kèm thanh kéo ngưỡng `min_score`.
4. **Chunk & Overlap:** đổi độ dài tài liệu, `max_chars` và `overlap` để nhìn trực quan các dải chunk gối lên nhau trên trục ký tự.
5. **Context & Abstain:** kéo `budget` cho Greedy Context Packer và bật thử ca **Prompt Injection** để thấy ranh giới dữ liệu không tin cậy.
6. **Recall@k & MRR:** tự đảo thứ tự xếp hạng tài liệu và kéo `k` để thấy `Recall@k` và `Reciprocal Rank` đổi số ngay lập tức.

## Thứ tự học

| Phần | Học gì | Sau đó tự làm được gì |
| --- | --- | --- |
| [01 Nền language model](01-language-model-basics/README.md) | Token, IDs, embedding, vị trí, context, pretrain/fine-tune/RAG. | Giải thích model nhận gì, học gì và ứng dụng bổ sung gì. |
| [02 Transformer và sinh token](02-transformer-and-generation/README.md) | Attention tính tay, mask, next-token loss, sampling và bộ nhớ. | Theo được một bước attention và loop của tiny LM. |
| [03 Gọi model và prompt](03-model-calls-and-prompts/README.md) | HTTP, message roles, schema, timeout, cost/latency. | Tách lỗi provider khỏi thiếu evidence; kiểm đầu ra bằng code. |
| [04 Embeddings và search](04-embeddings-and-search/README.md) | TF-IDF, cosine, semantic model, top-k, hybrid/rerank. | So retrieval với baseline và giữ đúng không gian vector. |
| [05 Tài liệu và chỉ mục](05-documents-and-indexing/README.md) | Ingestion, metadata, chunk/overlap, artifact, refresh/access. | Theo được nguồn tới chunk/index và cập nhật có phiên bản. |
| [06 RAG và căn cứ](06-rag-and-grounding/README.md) | Hai luồng, context packing, citations, abstention, dữ liệu không tin cậy. | Phân biệt có hit, có nguồn và đủ căn cứ trả lời. |
| [07 Đánh giá](07-evaluation-and-improvement/README.md) | Gold/dev/test, recall/MRR, faithfulness, lỗi và phép so. | Chấm từng tầng, không lấy metric proxy làm chứng nhận chung. |
| [08 Project và API](08-rag-project-and-api/README.md) | Các module, CLI, HTTP, model thật và bài tổng hợp. | Chạy hệ thống, đọc mode/lỗi và chỉ rõ giới hạn. |

Đường chính đi lần lượt 01–08; nhánh train tiny LM ở 02 là tùy chọn để nối với chặng DL. Tuần 23–28 là lịch tham khảo, có thể dành thêm thời gian cho phần mới hoặc ôn toán/Python đúng lúc cần.

## Mỗi buổi học

1. Kéo thử mô phỏng trên **Phòng thí nghiệm LLM & RAG** để nắm trực giác bằng mắt.
2. Đọc bài học ngắn, tự tính ví dụ số, bấm **Chạy thử** khối code Python ngay trong bài rồi trả lời hai câu tự kiểm tra.
3. Chạy lab cục bộ và viết `exercises.py` theo docstring (`solutions.py` chỉ để đối chiếu sau khi tự thử):

```bash
python 01-language-model-basics/example.py
python check_exercises.py --module 01
```

Ban đầu checker báo CHƯA XONG là đúng vì bài của bạn còn TODO. Chạy `--source solutions` chỉ kiểm đáp án, không đánh dấu bạn hoàn thành. [PROGRESS.md](PROGRESS.md) để tự ghi nhận khi giải thích được.

## Ba chế độ phải gọi đúng tên

Hình attention/mask, chunk overlap và giới hạn metric nằm trong các bài liên quan. Có thể tạo lại bằng `python build_visuals.py` sau khi cài môi trường và chạy evaluation.

| Chế độ | Điều thực sự diễn ra | Bằng chứng nó cung cấp |
| --- | --- | --- |
| **Offline mặc định** | TF-IDF tìm theo từ, trả nguyên chunk có nguồn. Không gọi LLM. | Học luồng index/search/context/citation/API và đánh giá rule. |
| **Tiny character LM tùy chọn** | Một Transformer 12,168 tham số học văn bản lặp rồi sinh ký tự. | Quan sát next-token training, causal mask và inference; không chứng minh chatbot tốt. |
| **Ollama model thật** | Adapter gọi chat và/hoặc embeddings của model do bạn cấu hình. | Cần chạy/đánh giá model thực. Test HTTP giả không thay phép đo chất lượng model. |

Môi trường kiểm chứng hiện chưa có Ollama server. Adapter đã có kiểm tra hợp đồng bằng MockTransport; chưa có báo cáo chất lượng generation/semantic retrieval với model thật. Hướng dẫn kết nối nằm trong [project README](project/README.md). Không tự tải model lớn hoặc âm thầm fallback khi provider lỗi.

## Project xuyên suốt & Cầu nối tới 12 Repo AI

[Thư viện Mây giả lập](data/README.md) có tám tài liệu Markdown ngắn và 15 câu dev/test, có cả câu không có đáp án. Dữ liệu hoàn toàn được biên soạn cho bài học, không là chính sách của thư viện thật. Các khái niệm trong Chặng 5 kết nối thẳng với **Repo 02 (`02-rag-knowledge-base`)**, **Repo 05 (`05-semantic-search`)**, **Repo 10 (`10-ops-copilot-agent`)** và **Repo 11 (`11-voice-support-agent`)**.

```mermaid
flowchart TD
    D["Tài liệu và metadata"] --> C["Chia chunk, giữ ID/offset"]
    C --> I["Tạo biểu diễn và lưu index"]
    Q["Câu hỏi"] --> R["Retriever dùng cùng không gian"]
    I --> R
    R --> P["Lọc score và đóng gói context"]
    P -->|Thiếu evidence| A["Abstain có cấu trúc"]
    P -->|Có context| G["Trích đoạn offline hoặc generator thật"]
    G --> V["Kiểm schema và citation IDs"]
    V --> O["Answer, nguồn, mode và fingerprint"]
```

Một ID nguồn hợp lệ chưa chứng minh mọi claim được nguồn hỗ trợ. Report core cho thấy retrieval có thể tìm đúng nhưng quyết định từ chối vẫn sai; đó là nội dung phải đọc, không che bằng một số tổng.

## Chạy khi học tới project

```bash
library-rag-index
library-rag-ask "Phí thẻ thành viên mỗi năm bao nhiêu?"
library-rag-evaluate --split dev
library-rag-evaluate --split test
python -m pytest project/tests -q
```

Đọc protocol dev/test trước khi thử đổi cấu hình. Kết quả ở `outputs/library-capstone/`. Chỉ khi cần mở API:

```bash
python -m uvicorn library_rag.api:app --host 127.0.0.1 --port 8003
```

Mở http://127.0.0.1:8003/docs, dừng bằng Ctrl+C. Các lab/test/CLI không mở server chạy lâu.

## Mốc hoàn thành

Bạn giải thích được token→embedding→attention→logits, phân biệt weights/context/RAG, gọi model theo schema, xây index và giữ cùng biểu diễn query, đóng gói evidence, kiểm citation/abstention và chấm từng tầng. Bạn phải chỉ ra một lỗi cùng giới hạn của các metric và của mode đang chạy.

Core chưa là parser PDF/OCR, vector database nhiều người dùng, hội thoại nhiều lượt, hybrid/reranker, bộ kiểm chứng mọi claim hoặc agent tự thực hiện hành động. Các khái niệm liên quan được đặt đúng vị trí để mở rộng sau khi có nhu cầu và cách đo. Chặng 6 sẽ tiếp tools/workflow.

[Bài luyện](WORKBOOK.md) · [Đáp án](WORKBOOK_ANSWERS.md) · [Từ vựng](GLOSSARY.md) · [Tiến độ](PROGRESS.md) · [Nguồn chính thức](SOURCES.md) · [Môi trường đối chiếu](ENVIRONMENT.md)
