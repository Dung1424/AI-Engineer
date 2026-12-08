# Project — Hỏi đáp tài liệu thư viện có nguồn

Tìm thông tin trong tám tài liệu của **Thư viện Mây giả lập**, trả lời kèm nguồn hoặc từ chối khi không đủ căn cứ theo chính sách. Mục tiêu là đọc được đường đi từ nguồn tới response và biết bằng chứng nào còn thiếu để tin kết quả.

Mặc định là **TF-IDF + trích nguyên chunk**, ghi `mode=offline_extractive`. Nó không gọi LLM. Adapter Ollama cho chat/semantic embeddings là chế độ thật riêng; không tự tải model hoặc fallback ngầm nếu provider hỏng. Corpus/số tiền/quy định đều là dữ liệu học tập.

## Các module và trách nhiệm

Nằm trong `src/library_rag/`:

| File | Việc làm |
| --- | --- |
| `config.py` | Đường dẫn, ngưỡng minh họa, giới hạn và cấu hình provider từ môi trường. |
| `schemas.py` | Request, chunk/hit, draft model và response công khai. |
| `ingestion.py` | Đọc Markdown UTF-8, document ID và fingerprint corpus. |
| `chunking.py` | Cắt ký tự, overlap, offset và ID ổn định theo nguồn/nội dung. |
| `indexing.py` | Lập TF-IDF hoặc gọi embedder để lưu index JSON. |
| `retrieval.py` | Nạp chỉ mục, giữ cùng không gian và xếp hạng cosine. |
| `prompting.py` | Chọn context theo budget ký tự và dựng messages/evidence. |
| `providers.py` | HTTP Ollama, timeout, kiểm envelope/schema/vector; không có logic gold evaluation. |
| `generation.py` | Hai generator: offline trích đoạn hoặc gọi model thật. |
| `service.py` | Retrieval→context→draft→kiểm citations→response. |
| `factory.py` | Ghép service từ backend/generator đã cấu hình. |
| `api.py` | Lifespan nạp một lần, route/mã lỗi. |
| `cli.py` | Hỏi một câu từ Terminal. |
| `evaluation.py` | Chấm retrieval, proxy dữ kiện, abstention và citation membership riêng. |
| `learning.py` | Số học attention/softmax cho lab; không thay model pretrained. |

`tests/` kiểm hành vi giữa các lớp. Module là một ranh giới trách nhiệm, không bắt buộc mỗi file phải có class. Không cần database nghiệp vụ/framework agent để đọc luồng này.

## Luồng lập chỉ mục

Đọc các file `.md` đã cấu hình→giữ document_id/text→chunk max420 ký tự, overlap60→tạo biểu diễn→lưu `index.json`. Tám nguồn hiện ngắn nên tạo tám chunk; lab phần 05 có text dài để thấy overlap. Đây không phải token-aware/semantic chunker hoặc parser PDF/OCR.

TF-IDF lưu vocabulary, IDF, cấu hình, chunks và phiên bản sklearn. Khi nạp, khôi phục thống kê đã lưu và transform chunks để dựng ma trận, không fit lại từ query. Backend Ollama lưu vectors và embedding model; query phải cùng model/recipe và chiều. Cùng chiều chưa bảo đảm cùng không gian nếu tag bị thay weights phía ngoài; hệ thật cần quản lý version/digest chặt hơn.

Fingerprint corpus giúp phát hiện nguồn đổi; fingerprint file index định danh artifact đang phục vụ. Hash không chứng minh nội dung đúng hoặc nguồn có quyền. JSON tránh pickle nhưng vẫn cần artifact có nguồn kiểm soát và kiểm tra giao ước.

## Chạy core từ thư mục chặng

Làm [setup](../00-setup/README.md) một lần. Các lệnh dưới chạy từ **05-llm-and-rag**, không từ project:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/05-llm-and-rag
source .venv/bin/activate
library-rag-index
library-rag-ask "Phí thẻ thành viên mỗi năm bao nhiêu?"
library-rag-ask "xyzunknownterm"
```

Lệnh thứ hai tìm/trích đoạn đăng ký thẻ. Câu toàn từ chưa biết từ chối và không gọi generator. Đây chỉ là một trường hợp dễ; câu gần miền thiếu đáp án có thể vượt ngưỡng rồi bị core đánh answered sai.

Tương đương CLI indexing qua module: `python -m library_rag.indexing`. Lập một bản riêng:

```bash
library-rag-index --documents data/documents --output outputs/run-02/index.json
library-rag-ask "Gia hạn sách được bao lâu?" --index outputs/run-02/index.json --min-score 0.18
```

Cùng output sẽ bị ghi đè khi index lại. Sửa file nguồn không tự cập nhật service đang nạp. Reindex rồi khởi động lại API theo thiết kế. Đường dẫn mặc định dựa vào checkout editable; khi đóng gói triển khai cần cấu hình artifact/source rõ.

## Luồng hỏi đáp

```mermaid
sequenceDiagram
    participant U as Người gọi
    participant A as API/schema
    participant S as RagService
    participant R as Retriever/index
    participant G as Generator
    U->>A: question và top_k
    A->>S: Request đã kiểm tra
    S->>R: Query trong cùng biểu diễn
    R-->>S: Hits và cosine scores
    S->>S: Lọc score, đóng gói context
    alt Không có context
        S-->>A: Abstained, không gọi generator
    else Có context
        S->>G: Question và evidence được chọn
        G-->>S: Draft có answer/citation IDs/abstained
        S->>S: Kiểm schema, IDs và gắn quote thật
        S-->>A: Response hoặc lỗi provider
    end
    A-->>U: Kết quả/mã HTTP
```

Mặc định top_k=3, threshold=0.18, budget context=1800 ký tự gồm phần overhead quy ước. Đây là cấu hình minh họa, chưa là giá trị tối ưu đã hiệu chuẩn. Context lấy nguyên chunk theo thứ tự nếu còn budget, không cắt giữa chunk. Giới hạn ký tự không bảo đảm toàn prompt vừa token window; khi dùng model thật phải kiểm tokenizer/budget tương ứng.

Citation phải thuộc **context đã gửi**, không chỉ thuộc hit từng được retrieve. App ánh xạ ID sang quote thật. Nếu model tự bịa ID/lặp ID/không có nguồn khi answered, service báo lỗi; không tự gắn đại một nguồn để làm câu trả lời trông đúng.

ID hợp lệ chưa chứng minh claim được hỗ trợ. Service chưa có bộ xác minh mọi claim; offline chỉ trích nguyên chunk, chưa hiểu answerability về nghĩa. `/search` và `retrieved_ids` giúp truy lỗi, không được trình bày như tất cả nguồn đều liên quan hoặc hỗ trợ answer.

## API cục bộ

```bash
python -m uvicorn library_rag.api:app --host 127.0.0.1 --port 8003
```

Mở http://127.0.0.1:8003/docs. Trong Terminal khác:

```bash
curl http://127.0.0.1:8003/health
curl -X POST http://127.0.0.1:8003/search \
  -H 'Content-Type: application/json' \
  -d '{"question":"Phí thẻ thành viên mỗi năm bao nhiêu?","top_k":3}'
curl -X POST http://127.0.0.1:8003/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Phí thẻ thành viên mỗi năm bao nhiêu?"}'
```

Response có answer, abstained, citations (chunk_id/document_id/quote), mode, retrieval_backend, index_fingerprint, retrieved_ids và latency_ms. Question được trim, cần 3–1000 ký tự, top_k nguyên 1–5; khóa thừa bị từ chối. Người gọi không tự truyền provider URL/model hoặc lệnh để thay cấu hình server.

| Tình huống | Mã HTTP |
| --- | --- |
| Xử lý được, gồm cả abstention thiếu evidence | 200 |
| Input sai/thiếu | 422 |
| Chưa có index khi khởi động | 503 |
| Provider lỗi/timeout/draft schema hoặc citation model không hợp lệ | 502 |

Index có file nhưng sai format/model/phiên bản làm startup fail để sửa. `/health` chỉ xác nhận index/service đã nạp, ghi `provider_connectivity=not_checked`; nó không chứng minh Ollama hoạt động. Tạo index sau khi API đã khởi động không tự nạp, cần restart. Dừng bằng **Ctrl+C**.

Chọn artifact/generator/ngưỡng bằng môi trường trước startup:

```bash
export RAG_INDEX_PATH="$PWD/outputs/run-02/index.json"
export RAG_GENERATOR="offline"
export RAG_MIN_SCORE="0.18"
python -m uvicorn library_rag.api:app --host 127.0.0.1 --port 8003
```

Chỉ đổi ngưỡng sau lựa chọn trên dev/protocol phù hợp. Đổi embedding model cần đánh giá lại score distribution; không coi 0.18 tương đương cho mọi backend.

## Kết nối model thật qua Ollama

Core không tự cài Ollama hoặc tải model lớn. Trên máy đã cài và chạy runtime, `ollama list` cho tên model đang có. Chọn model chat theo khả năng tiếng Việt/schema, RAM và license. **Thay** `your-installed-chat-model` bằng đúng tên có trên máy trước khi dùng:

```bash
export OLLAMA_BASE_URL="http://127.0.0.1:11434"
export OLLAMA_CHAT_MODEL="your-installed-chat-model"
library-rag-ask "Phí thẻ thành viên mỗi năm bao nhiêu?" --generator ollama
```

Đây là TF-IDF retrieval + LLM generation thật, một cấu hình hợp lệ. API tương ứng đặt `RAG_GENERATOR=ollama` rồi restart. Adapter dùng `/api/chat`, stream=false, schema GenerationDraft, temperature0, output budget384 và num_ctx4096. Model/runtime phải hỗ trợ yêu cầu đó; không có bảo đảm mọi model thực hiện đúng nghĩa chỉ nhờ schema.

Muốn thêm semantic retrieval, thay tên embedding model thực đã có:

```bash
export OLLAMA_EMBED_MODEL="your-installed-embedding-model"
library-rag-index --backend ollama --output outputs/semantic/index.json
library-rag-ask "Chi phí làm thành viên bao nhiêu?" --index outputs/semantic/index.json --generator ollama
```

Query dùng cùng embed model. `/api/embed` gửi truncate=false để lỗi thay vì cắt ngầm; kiểm tra số vector/chiều/finite/nonzero. Nếu model cần prefix hoặc recipe đặc biệt, cấu hình thêm và đo lại; adapter không tự đoán mọi model.

Môi trường biên soạn hiện chưa có Ollama server, nên **chưa có kết quả đánh giá generation/semantic retrieval với model thật**. MockTransport kiểm hợp đồng bằng response giả; không đổi tên kết quả đó thành LLM đã chạy. Local chưa cấu hình/timeout sẽ lỗi, không âm thầm chuyển offline.

## Đánh giá từng tầng

```bash
library-rag-evaluate --split dev
library-rag-evaluate --split test
```

Kết quả mặc định `evaluation-dev-offline.json` và `evaluation-test-offline.json`. File có từng câu, response, retrieval metric, proxy dữ kiện và quyết định từ chối. Chọn cấu hình bằng dev trước; report test hiện có các lỗi để học, không tune test để làm đẹp số.

| Chỉ số | Mẫu số/ý nghĩa |
| --- | --- |
| document Recall@3 | Câu answerable; relevant tài liệu tìm được/tổng relevant. |
| document MRR@3 | Hạng tài liệu relevant đầu, unique documents theo thứ tự trong các chunk đã lấy. |
| mean fact-term coverage proxy | Tỷ lệ cụm expected_terms có mặt trong answer, trung bình các câu answerable. |
| abstention accuracy | Tất cả câu: answered/abstained khớp answerable gold. |
| citation membership rate | Chỉ các response answered: IDs nằm trong retrieved IDs; service còn kiểm chặt hơn theo context đã gửi. |

Core lấy top3 chunks trước rồi khử trùng tài liệu khi chấm; không tự lấy thêm để đủ ba tài liệu unique. Nguồn hiện một chunk/file nên hai cấp trùng nhau trong tập này. Câu không đáp án không được cộng vào mẫu số recall.

Kết quả offline đối chiếu trên 10 câu test: recall/MRR và term coverage proxy 1.0, abstention accuracy **0.7**. Sai quyết định ở Wi-Fi, mức bồi thường mất sách và lịch nghỉ cụ thể. Nguồn liên quan nhưng không cung cấp giá trị người hỏi cần; rule trích đoạn không hiểu điều đó. ID membership 1.0 không biến các câu này thành đáp án tốt.

Muốn chấm model thật, dùng `--generator ollama`, cùng corpus/gold/protocol đã chốt. Đọc từng claim/evidence; expected_terms/ID không thay faithfulness/correctness/completeness hoặc đánh giá người dùng. Bộ 15 câu tự biên soạn nhỏ có thiên lệch, không phải benchmark đại diện.

## Kiểm tra và phạm vi

```bash
python -m pytest project/tests -q
```

Tests kiểm chunk offsets, khôi phục index không fit query, context budget, không gọi generator khi thiếu evidence, citation sai, request/error API, provider contract/timeout/vectors, cùng model/dimension và API khớp offline. Client trong tiến trình không mở port.

Project đọc/tìm/trả lời single-turn, chưa có tools executor, ACL nhiều người dùng, parser PDF/OCR, hybrid/reranker, caching hay bộ chống prompt injection toàn diện. Nguồn đều giả lập public. Khi triển khai thật cần quyền truy cập trước context, giới hạn tài nguyên/request, logging phù hợp dữ liệu, model/index version và quy trình cập nhật/rollback.

[Học từng bước](../08-rag-project-and-api/README.md) · [Môi trường đối chiếu](../ENVIRONMENT.md) · [Mục lục](../README.md)
