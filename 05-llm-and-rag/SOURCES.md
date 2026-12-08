# Nguồn chính thức để đối chiếu

Thứ tự bài, số minh họa và corpus tiếng Việt được biên soạn cho lộ trình này. Các nguồn sau hỗ trợ khái niệm/API; không cần học trọn tất cả cùng lúc.

| Nguồn | Đối chiếu phần nào |
| --- | --- |
| [Hugging Face LLM Course](https://huggingface.co/learn/llm-course/chapter1/1) | Tokenizer, embedding, Transformer, inference và training nền. |
| [Attention Is All You Need](https://arxiv.org/abs/1706.03762) | Scaled dot-product, multi-head, position và khối Transformer gốc; LLM hiện đại có thể có biến thể. |
| [Retrieval-Augmented Generation](https://arxiv.org/abs/2005.11401) | Kiến trúc kết hợp retrieval và generation trong nghiên cứu gốc; không đồng nhất mọi app RAG hiện tại với đúng mô hình bài báo. |
| [Ollama chat](https://docs.ollama.com/api/chat) | Endpoint, messages, stream, format/schema và envelope. |
| [Ollama embed](https://docs.ollama.com/api/embed) | Input, embeddings và truncate=false. |
| [Ollama structured outputs](https://ollama.com/blog/structured-outputs) | JSON schema và phạm vi định dạng. |
| [scikit-learn TF-IDF 1.6](https://scikit-learn.org/1.6/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html) | Vocabulary, IDF, ngram và normalization của lexical baseline. |
| [PyTorch TransformerEncoder 2.7](https://docs.pytorch.org/docs/2.7/generated/torch.nn.TransformerEncoder.html) | Khối dùng trong tiny LM; causal behavior do mask/mục tiêu được cấu hình. |
| [HTTPX transports](https://www.python-httpx.org/advanced/transports/) | MockTransport kiểm tra hợp đồng, không phải model inference. |
| [Pydantic strict mode](https://docs.pydantic.dev/latest/concepts/strict_mode/) | Kiểm kiểu/khóa/schema response/request. |

Không dùng metric overlap, citation ID membership hoặc một judge model như bằng chứng tự động mọi claim đều đúng. Mốc đủ dùng trong bài là hướng dẫn thực hành của chặng, không phải chứng chỉ chung của ngành. [ENVIRONMENT.md](ENVIRONMENT.md) ghi phiên bản đã chạy và giới hạn chưa chấm model thật.
