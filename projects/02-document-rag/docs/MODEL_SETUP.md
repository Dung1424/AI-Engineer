# Chuẩn bị model khi cần

Trước tiên chạy **TF-IDF + Trích đoạn** theo [README](../README.md). Khi đã thấy được retrieved/context/citation, đổi từng công đoạn một để biết model mới cải thiện điều gì. Các lệnh tải model dưới đây là bước tùy chọn, chưa được chạy trong môi trường đã kiểm.

## 1. Dùng embedding neural E5

Trong backend và venv của repo 02:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/02-document-rag/backend
source .venv/bin/activate
python -m pip install -e '.[semantic]'
rag-workspace prepare-model
```

Bước cài thêm Sentence Transformers/PyTorch và có thể tải nhiều dependency. `prepare-model` chủ động tải **intfloat/multilingual-e5-small** từ Hugging Face, lưu vào `runtime/embedding-model` và ghi manifest SHA-256. API chỉ đọc bundle đã có, không tự tải trong request. CLI từ chối ghi đè thư mục model đã có dữ liệu; nếu lần chuẩn bị bị gián đoạn, đổi tên thư mục chưa hoàn chỉnh trước khi thử lại.

Sau đó khởi động lại app, chọn **Sentence Transformers / E5** ở bảng chỉ mục và lập chỉ mục mới. Có thể giữ chế độ trả lời **Trích đoạn** để chỉ thử chất lượng retrieval.

Recipe hiện hỗ trợ riêng E5 small: thêm `passage: ` trước đoạn tài liệu, `query: ` trước câu hỏi và chuẩn hóa vector. Model card yêu cầu các prefix này kể cả khi dùng ngôn ngữ khác tiếng Anh. Bundle chạy CPU, `local_files_only=True`, `trust_remote_code=False`. Fingerprint giúp phát hiện model bundle đã đổi so với index; nó không phải chứng thư xác nhận nguồn tải.

E5 small trả vector 384 chiều và có giới hạn đầu vào 512 token. Chunking hiện đếm ký tự, chưa đếm token; văn bản dài có thể bị tokenizer cắt. Cần đo lại bằng tokenizer khi dùng dữ liệu thực tế. Đổi kích thước chunk hoặc parser cần xây lại dữ liệu/chỉ mục phù hợp, không chỉ thay một con số rồi coi chunk cũ đã đổi.

**Đừng chuyển nguyên ngưỡng TF-IDF sang E5 và coi như đã hiệu chỉnh.** Phân phối cosine khác nhau; E5 thường có điểm cao kể cả với nhiều cặp không đủ hỗ trợ câu trả lời. Chọn `min_score`, `top_k` trên tập dev, kiểm lại cả câu ngoài miền và câu cùng miền nhưng thiếu đáp án. Sau khi chốt mới đánh giá test riêng. Model card và API tham khảo tại [SOURCES.md](SOURCES.md).

## 2. Dùng Ollama để tổng hợp câu trả lời

Repo dùng Ollama local qua HTTP; không cần cài Python SDK Ollama. Cài/chạy Ollama từ [trang chính thức](https://ollama.com/), rồi xem model đã có trên máy:

```bash
ollama list
```

Trong `backend/.env`, đặt `RAG_OLLAMA_MODEL` bằng **đúng tên/tag một model local** ở danh sách đó. Repo 01 đã cấu hình model thì có thể dùng lại cùng dịch vụ Ollama; hai repo vẫn có `.env` và database riêng.

```dotenv
RAG_OLLAMA_BASE_URL=http://127.0.0.1:11434
RAG_OLLAMA_MODEL=
RAG_REPLY_TIMEOUT_SECONDS=45
```

Dòng model trống ở trên là cấu hình ban đầu, cần điền trước khi chọn LLM. Nếu máy chưa có model, chọn model phù hợp RAM và hỗ trợ structured output từ danh mục chính thức; tải model là bước riêng, ứng dụng không tự kéo model. Hướng dẫn này không cố định một model chưa được thử trên máy của bạn.

Khởi động lại app, giữ index TF-IDF đang sẵn sàng hoặc build E5, rồi chọn **LLM local · Ollama**. Adapter gửi `/api/chat` với `stream=false` và JSON schema gồm `answer`, `citation_ids`, `abstained`. Server kiểm lại schema và ID thuộc context, sau đó tự gắn quote từ DB. Một model có tên trong `ollama list` chưa đồng nghĩa đã đạt chất lượng hỏi đáp tiếng Việt hoặc tuân thủ citation.

Nếu model trả sai schema/citation, hệ thống báo lỗi; không âm thầm chuyển sang trích đoạn. Khi model xử lý chậm, cân nhắc model nhỏ hơn hoặc tăng timeout trong giới hạn cấu hình; tăng timeout không sửa được chất lượng câu trả lời.

## 3. Đọc lỗi theo đúng công đoạn

| Hiện tượng | Cần kiểm tra |
| --- | --- |
| `embedding_not_prepared` | Đã cài extra semantic và hoàn thành `prepare-model` chưa? |
| `embedding_load_failed` | Dependency có tương thích không, bundle/manifest có đầy đủ và khớp nhau không? |
| `embedding_recipe_changed` | Model/recipe khác index; chuẩn bị bundle đúng rồi build lại |
| `index_missing` / `index_stale` | Chưa build hoặc tài liệu đã thay đổi; lập chỉ mục |
| `model_not_configured` | Điền tên/tag model Ollama trong `.env`, khởi động lại |
| `provider_unavailable` / `provider_timeout` | Dịch vụ/model local đã sẵn sàng, đủ RAM và phản hồi trong timeout chưa? |
| `invalid_model_output` / `invalid_citations` | Model không theo giao ước; kiểm model/prompt/output, không bỏ qua validator |

`GET /api/v1/system` cung cấp trạng thái cấu hình/provider. Trạng thái semantic `prepared` chỉ kiểm dependency và sự hiện diện manifest; lần sử dụng thực tế mới kiểm hash và nạp bundle. Readiness DB cũng không chứng minh model đã hoạt động.
