# Bài 03.03 — Structured output: cú pháp, schema và nghĩa

## Ba mức đúng khác nhau

`{"fee":120000}` là JSON đúng cú pháp. Nếu schema cần currency và source_id, nó vẫn thiếu dữ liệu. Đủ khóa rồi vẫn có thể nói số sai hoặc trỏ nguồn không tồn tại. Syntax, schema và semantics là ba kiểm tra riêng.

Project yêu cầu answer, citation_ids, abstained. Pydantic kiểm tra kiểu/khóa; service yêu cầu IDs nằm trong context đã gửi, không lặp và phải có nguồn nếu không abstain. App lấy quote thật từ index, không dùng quote model tự bịa.

## ID hợp lệ chưa là bằng chứng đủ

Model có thể dẫn đúng ID mà nói điều đoạn đó không hỗ trợ. Membership validation không tự chứng minh faithfulness. Cần đối chiếu từng claim và mức đầy đủ của câu trả lời với nguồn.

Structured decoding giúp định dạng, không là bộ xác minh factuality. Nếu response sai schema, project báo ProviderError; không sửa ngầm thành một câu thành công.

## Áp dụng

Giới hạn kiểu/độ dài/enum ở code. Nếu retry sửa format, giới hạn số lần và chi phí. Với hành động ghi dữ liệu, validate trước khi thực hiện; không trao quyền chỉ vì model tạo JSON trông giống yêu cầu hợp lệ.

## Tự làm

**03.03A.** JSON đúng có bảo đảm số tiền đúng không?

**03.03B.** Citation nằm trong context có chứng minh mọi claim đúng không?

[Lời giải theo mã 03.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt syntax/schema/semantics và kiểm tra draft trước khi dùng.

[Mục lục phần](../README.md) · [Bài trước](../../03-model-calls-and-prompts/lessons/02-prompts-and-instruction-data.md) · [Bài tiếp](../../03-model-calls-and-prompts/lessons/04-timeouts-cost-and-logs.md)
