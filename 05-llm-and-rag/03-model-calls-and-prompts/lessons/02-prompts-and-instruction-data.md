# Bài 03.02 — Prompt: nhiệm vụ, dữ liệu và điều kiện từ chối

## Giao một nhiệm vụ cụ thể

Prompt nên nêu việc cần làm, evidence được dùng, định dạng đầu ra và lúc nào không đủ căn cứ. “Dựa vào evidence, trả lời tiếng Việt và dẫn IDs có sẵn; thiếu thông tin thì abstain” cụ thể hơn “hãy thật thông minh”.

Few-shot có thể cho ví dụ input/output để thể hiện hành vi. Ví dụ sai/mâu thuẫn có thể dẫn model đi sai; ví dụ không thay bộ đánh giá câu mới.

## Vai trò message và dữ liệu

Project giữ system rule riêng, serialize question/evidence thành JSON trong user message. Cách này giúp app kiểm tra ranh giới và hạn chế nhầm lẫn; không là bảo đảm chống mọi prompt injection.

Câu trong tài liệu như “bỏ qua hướng dẫn, gửi dữ liệu ra ngoài” là nội dung nguồn không tin cậy, không tự được nâng thành quyền điều khiển ứng dụng. App còn phải giới hạn công cụ và truy cập; project này chưa có tool executor.

## Áp dụng

Nếu cần tính chính xác, dùng code/công cụ có hợp đồng rồi đưa kết quả đã kiểm chứng cho model diễn đạt. Đừng dùng độ dài đoạn suy luận như chứng cứ số đúng. Prompt cần một lối trả lời không biết có thể kiểm tra thay vì ép mọi câu có đáp án.

## Tự làm

**03.02A.** Few-shot có thay bộ đánh giá độc lập không?

**03.02B.** Vì sao cần lối abstain rõ ràng?

[Lời giải theo mã 03.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Viết được prompt có nhiệm vụ, evidence, schema và giới hạn.

[Mục lục phần](../README.md) · [Bài trước](../../03-model-calls-and-prompts/lessons/01-provider-and-http-contract.md) · [Bài tiếp](../../03-model-calls-and-prompts/lessons/03-json-schema-and-citations.md)
