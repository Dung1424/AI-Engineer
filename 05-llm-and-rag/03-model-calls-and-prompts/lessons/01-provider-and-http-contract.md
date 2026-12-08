# Bài 03.01 — Gọi model qua HTTP và adapter

## Request và response có nhiều lớp

Adapter nhận messages/model/cấu hình, gửi HTTP rồi kiểm tra status và envelope. Ollama project dùng POST /api/chat, stream=false để nhận một JSON hoàn chỉnh. Streaming trả nhiều phần, không parse như một object duy nhất.

HTTP 200 chưa xác nhận content của model đúng schema hay đúng sự thật. Phải kiểm tra đã hoàn thành, parse được và theo giao ước ứng dụng.

## Tách nghiệp vụ khỏi provider

Service RAG cần GenerationDraft đã kiểm tra, không cần biết mọi chi tiết URL của mỗi hãng. Adapter chuyển giao ước provider sang object nội bộ. Đổi provider có thể đổi schema/token limit/lỗi; không chỉ thay URL rồi mặc định tương thích.

MockTransport trong test tạo response giả để kiểm tra request/parse/error. Nó không chấm chất lượng model thật. Chế độ offline cũng không giả làm LLM.

## Áp dụng

Địa chỉ/model do cấu hình server chọn, request công khai chỉ có question/top_k. Lỗi model chưa có, quá RAM hoặc timeout phải giữ rõ. Local vẫn có lỗi vận hành; không âm thầm trả câu từ template như một lần inference thành công.

## Tự làm

**03.01A.** HTTP 200 có đủ xác nhận JSON nghiệp vụ đúng không?

**03.01B.** Mock pass có nghĩa đã đo LLM thật không?

[Lời giải theo mã 03.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được ranh giới provider/adapter/service.

[Mục lục phần](../README.md) · [Bài trước](../../02-transformer-and-generation/lessons/04-decoding-and-memory.md) · [Bài tiếp](../../03-model-calls-and-prompts/lessons/02-prompts-and-instruction-data.md)
