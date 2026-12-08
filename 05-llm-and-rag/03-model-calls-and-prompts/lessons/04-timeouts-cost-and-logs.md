# Bài 03.04 — Timeout, retry, thời gian và chi phí

## Tách lỗi vận hành khỏi thiếu bằng chứng

Provider timeout/HTTP lỗi/JSON hỏng không phải “tài liệu không có đáp án”. Project trả 502 cho lỗi provider, 503 khi thiếu index, 422 input sai. Thiếu evidence là 200 có abstained=true.

Bản core đặt timeout và không tự retry/fallback. Khi thêm retry cần phân loại lỗi, số lần, backoff và deadline tổng. Một lần gọi lại có thể tốn thêm tài nguyên; thao tác có tác dụng còn cần chống lặp/idempotency.

## Có đơn vị khi báo số

Với 1000 input token, 200 output, giá giả định a/b mỗi triệu token thì phí =1000*a/1e6+200*b/1e6. Không dùng giá giả định như báo giá hiện hành. Local không trả phí API vẫn dùng RAM, điện và thời gian.

Ghi mode, model, index fingerprint, cấu hình, lỗi và latency. Không tự log hết tài liệu nhạy cảm. Project có tổng latency và mode; offline không có token usage LLM vì không gọi LLM.

## Áp dụng

Đo nhiều câu, phân biệt lần đầu/warm cache và retrieval/generation. Latency trích đoạn offline không đại diện model thật. Token count phải từ tokenizer/provider đúng model, không suy chính xác từ len(text).

## Tự làm

**03.04A.** Provider timeout có nên báo không có đáp án trong tài liệu không?

**03.04B.** a=b=1 đơn vị/triệu token, input 1000/output 200 có phí minh họa nào?

[Lời giải theo mã 03.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân loại lỗi và báo latency/cost theo đúng đơn vị/chế độ.

[Mục lục phần](../README.md) · [Bài trước](../../03-model-calls-and-prompts/lessons/03-json-schema-and-citations.md) · [Bài tiếp](../../04-embeddings-and-search/lessons/01-tfidf-as-a-baseline.md)
