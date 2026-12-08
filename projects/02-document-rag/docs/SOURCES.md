# Tài liệu gốc để đọc tiếp

Đối chiếu ngày **08/12/2026**. Tài liệu online có thể mô tả phiên bản mới hơn dependency đã cài; dùng [ENVIRONMENT.md](ENVIRONMENT.md) và lockfile/snapshot để biết bản của repo.

| Chủ đề | Nguồn chính thức | Phần liên quan trong repo |
| --- | --- | --- |
| TF-IDF | [scikit-learn 1.6 — TfidfVectorizer](https://scikit-learn.org/1.6/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html) | Vocabulary, IDF, n-gram và normalization |
| Embedding E5 | [intfloat/multilingual-e5-small — model card](https://huggingface.co/intfloat/multilingual-e5-small) | Prefix query/passage, 384 chiều, giới hạn 512 token và phân phối cosine |
| Nạp model local | [SentenceTransformer API](https://www.sbert.net/docs/package_reference/sentence_transformer/model.html) | `local_files_only`, `trust_remote_code`, normalize embeddings |
| JSON từ LLM | [Ollama — Structured outputs](https://docs.ollama.com/capabilities/structured-outputs) | JSON schema trong `format`, kiểm lại bằng Pydantic |
| Upload | [FastAPI — Request files](https://fastapi.tiangolo.com/tutorial/request-files/) | Multipart và UploadFile |
| PDF | [pypdf — Extract text](https://pypdf.readthedocs.io/en/stable/user/extract-text.html) | Text extraction, khác biệt PDF có chữ/scan và khó khăn thứ tự văn bản |
| Migration | [Alembic — Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) | Nâng schema bằng migration có version |

Kiến trúc, giới hạn và kết quả đo là mô tả implementation của repo này; các trang tham khảo không chứng nhận hệ thống đã đạt production hoặc chất lượng trên dữ liệu khác.
