# Tài liệu gốc để đọc tiếp

Đối chiếu ngày **14/12/2026**. Tài liệu online có thể mô tả phiên bản mới hơn dependency đã cài; dùng [ENVIRONMENT.md](ENVIRONMENT.md) và lockfile/snapshot để biết bản của repo.

| Chủ đề | Nguồn chính thức | Phần liên quan trong repo |
| --- | --- | --- |
| Workers AI | [Cloudflare — OpenAI compatibility](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/) | Embeddings và Chat Completions qua HTTP |
| Qwen 3.8 | [Cloudflare — Qwen3.8 27B](https://developers.cloudflare.com/workers-ai/models/qwen3.8-27b/) | Model trả lời mặc định; cấu hình reasoning và giá provider |
| BGE-M3 | [Cloudflare — BGE-M3](https://developers.cloudflare.com/workers-ai/models/bge-m3/) | Model embedding đa ngôn ngữ đang dùng |
| JSON mode | [Cloudflare — JSON mode](https://developers.cloudflare.com/workers-ai/features/json-mode/) | Schema output, kiểm claims và quote phía backend |
| TF-IDF | [scikit-learn 1.6 — TfidfVectorizer](https://scikit-learn.org/1.6/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html) | Vocabulary, IDF, n-gram và normalization |
| Embedding E5 | [intfloat/multilingual-e5-small — model card](https://huggingface.co/intfloat/multilingual-e5-small) | Prefix query/passage, 384 chiều, giới hạn 512 token và phân phối cosine |
| Nạp model local | [SentenceTransformer API](https://www.sbert.net/docs/package_reference/sentence_transformer/model.html) | `local_files_only`, `trust_remote_code`, normalize embeddings |
| JSON từ LLM | [Ollama — Structured outputs](https://docs.ollama.com/capabilities/structured-outputs) | JSON schema trong `format`, kiểm lại bằng Pydantic |
| Upload | [FastAPI — Request files](https://fastapi.tiangolo.com/tutorial/request-files/) | Multipart và UploadFile |
| PDF | [pypdf — Extract text](https://pypdf.readthedocs.io/en/stable/user/extract-text.html) | Text extraction, khác biệt PDF có chữ/scan và khó khăn thứ tự văn bản |
| Migration | [Alembic — Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) | Nâng schema bằng migration có version |

Kiến trúc, giới hạn và kết quả đo là mô tả implementation của repo này; các trang tham khảo không chứng nhận hệ thống đã đạt production hoặc chất lượng trên dữ liệu khác.
