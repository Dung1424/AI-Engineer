# Bài 07.02 — Đo retrieval: Recall@k và MRR

## Recall nói bỏ lỡ bao nhiêu

Có hai tài liệu liên quan {A,C}; top-3 unique documents [B,A,D] tìm được một trong hai nên document Recall@3=1/2. Không cần LLM để đo phần này.

MRR@3 xét hạng của relevant document đầu tiên: A ở hạng 2 nên reciprocal rank=1/2. Nếu không có relevant trong k thì 0. Trung bình các query thành MRR. Recall và MRR trả lời hai câu khác nhau.

## Đơn vị xếp hạng phải ghi rõ

Nhiều chunk cùng một document có thể chiếm nhiều vị trí. Hàm của project loại trùng document trước khi tính hạng tài liệu; retriever lấy ba chunk trước nên có thể còn ít hơn ba tài liệu unique. Đây không phải chunk-level MRR hoặc phép lấy đủ ba document sau khi tăng candidate pool.

Câu không có đáp án không có relevant set để dùng cùng mẫu số recall; project chấm abstention riêng. Không tự gán recall=1 cho mọi câu không đáp án rồi làm phình số chung.

## Áp dụng

Nếu recall kém, xem corpus/ingestion/chunk/query/retriever. Nếu recall tốt mà câu trả lời sai, chuyển sang context/generator. Đừng dùng một điểm answer tổng để bỏ qua tầng retrieval.

## Tự làm

**07.02A.** Relevant {A,C}, rank [B,A,D] có Recall@3 và RR bao nhiêu?

**07.02B.** Có phải document-level và chunk-level metric luôn giống nhau?

[Lời giải theo mã 07.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính recall/MRR và đọc đúng mẫu số/đơn vị.

[Mục lục phần](../README.md) · [Bài trước](../../07-evaluation-and-improvement/lessons/01-gold-questions-and-splits.md) · [Bài tiếp](../../07-evaluation-and-improvement/lessons/03-answer-quality-and-metric-limits.md)
