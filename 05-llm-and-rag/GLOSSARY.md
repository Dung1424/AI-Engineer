# Từ vựng LLM và RAG

| Thuật ngữ | Ý nghĩa trong chặng |
| --- | --- |
| Token / token ID | Đơn vị tokenizer và chỉ số vocabulary; không tự tương đương một từ/ký tự. |
| Vocabulary / tokenizer | Tập token và quy tắc chuyển text thành IDs theo model. |
| Token embedding | Vector tra/biến đổi cho token trong mạng. |
| Context / weights | Nội dung của lần suy luận / trạng thái tham số đã học. |
| Logits / softmax | Điểm chưa chuẩn hóa / phép tạo phân bố theo trục đã chọn. |
| Q,K,V / attention | Query,key,value và phép kết hợp value theo trọng số. |
| Causal mask | Chặn thông tin tương lai theo mục tiêu autoregressive. |
| Decoding / sampling | Quy tắc chọn token khi sinh, không là bộ xác minh sự thật. |
| KV cache | Trạng thái key/value dùng để tối ưu tính toán sinh theo thiết kế. |
| Pretraining / fine-tuning | Học nền / tiếp tục học tham số với nhiệm vụ/dữ liệu mới. |
| LoRA | Một cách thích nghi tham số theo thiết kế low-rank; vẫn cần dữ liệu và đánh giá. |
| RAG | Truy xuất bằng chứng để tăng cường bước sinh câu trả lời. |
| Ingestion / chunk | Đọc nguồn và metadata / đơn vị văn bản dùng tìm/context. |
| Index / vector store | Artifact/cấu trúc tra cứu; vai trò khác embedding model và generator. |
| TF-IDF / semantic embedding | Baseline theo từ/ngram / biểu diễn học cho mục tiêu cần đánh giá. |
| Top-k / reranker | Số ứng viên / bước chấm lại ứng viên đã có. |
| Grounding / faithfulness | Gắn câu trả lời với evidence / mức claim được evidence hỗ trợ theo tiêu chí. |
| Citation membership | ID nguồn nằm trong tập được phép; chưa chứng minh nội dung claim đúng. |
| Abstention | Quyết định không trả lời khi thiếu căn cứ theo giao ước. |
| Recall@k / MRR | Mức tìm lại relevant / trung bình nghịch đảo hạng relevant đầu. |
| BLEU / ROUGE | Họ metric overlap, không tự xác minh factuality. |
| LLM-as-judge | Dùng model hỗ trợ chấm theo rubric; vẫn cần kiểm chứng/hiệu chuẩn. |
| Prompt injection | Nội dung không tin cậy cố tác động chỉ dẫn/hành vi của hệ thống. |
| Offline extractive | Core trích nguyên chunk theo rule, không sinh bằng LLM. |

Các ví dụ ký tự/byte/vector tự đặt chỉ minh họa quy tắc tương ứng; không dùng chúng như số đo/tokenizer/embedding của mọi model pretrained.
