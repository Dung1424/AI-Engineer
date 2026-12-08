# Bài 01.04 — Pretraining, fine-tuning và RAG

## Ba cách tác động khác nhau

Pretraining học mục tiêu nền từ dữ liệu, ví dụ dự đoán token tiếp theo. Fine-tuning tiếp tục tối ưu tham số với dữ liệu/mục tiêu mới. RAG tìm bằng chứng rồi đưa vào ngữ cảnh khi trả lời; retrieval không bắt buộc đổi weights.

Nếu thời hạn mượn sách đổi 14 thành 21 ngày, cập nhật tài liệu/index có thể giúp tra quy định mới. Fine-tuning có thể giúp hành vi/phong cách, nhưng không tự là database đáng tin cho mọi thông tin thường đổi.

## Sửa đúng tầng

Không tìm được nguồn: xem corpus/chunk/query/retrieval. Tìm đúng nhưng trả lời sai: xem context, prompt, model và đánh giá claim. Cần đầu ra ổn định qua nhiều nhiệm vụ: thử prompt/schema trước, cân nhắc fine-tuning khi có dữ liệu và tiêu chí phù hợp.

LoRA là một cách thích nghi tham số hiệu quả trong một số thiết kế, không có nghĩa train miễn phí hoặc bỏ được test. Chặng này không hứa đã fine-tune LLM nhiều tỷ tham số trên Mac.

## Có thể kết hợp

Một hệ thống có thể dùng model fine-tune cùng RAG và tools. Hãy biết mỗi phần giải quyết việc gì, thay vì gán mọi thất bại cho “model chưa đủ thông minh”. Chặng 6 sẽ mở phần công cụ và workflow sau nền này.

## Tự làm

**01.04A.** Reindex có nhất thiết cập nhật weights LLM không?

**01.04B.** Retrieval bỏ lỡ đoạn đúng thì nên kiểm tra gì trước?

[Lời giải theo mã 01.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn đúng lớp cần can thiệp: nguồn, truy xuất, prompt hay training.

[Mục lục phần](../README.md) · [Bài trước](../../01-language-model-basics/lessons/03-embeddings-context-and-position.md) · [Bài tiếp](../../02-transformer-and-generation/lessons/01-attention-by-hand.md)
