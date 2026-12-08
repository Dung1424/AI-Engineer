# Bài 06.01 — Một agent loop có thể đọc hết

## Lặp có kiểm soát

Planner nhận messages và tools schemas, trả assistant tool_calls. App kiểm từng proposal qua executor, chạy handler hợp lệ, append tool result rồi gọi planner tiếp. Dừng khi có final text hoặc hết budget.

Agent demo chỉ có validate_sales và aggregate_sales read-only. Context validated/facts chỉ đổi từ tool result hợp lệ, không do một câu model tự nhận đã tính xong.

## Scripted và model thật

ScriptedPlanner có thứ tự do code đặt để kiểm loop offline. OllamaPlanner mới gọi model thật khi runtime/model hỗ trợ tools đã cấu hình. MockTransport kiểm giao thức, không đo chất lượng chọn tool của model.

Final model_text được giữ tách facts. Nếu text nói tổng khác91.45, cần chấm lỗi đó; không tự dùng text để công bố. Core báo cáo vẫn là graph cố định và không cần LLM.

## Đọc theo từng lượt

Tìm proposal, handler thật, kết quả và context cập nhật. Một message có tool_calls chưa có nghĩa call đã chạy. Budget phải kiểm trước mỗi handler, chứ không chỉ trước request model đầu tiên.

## Đọc trace ba lượt mặc định

| Lượt planner | Đề xuất | App làm gì? | Facts sau lượt |
| --- | --- | --- | --- |
| 1 | validate_sales | Kiểm allowlist/schema, kiểm CSV | Chưa có tổng |
| 2 | aggregate_sales | Tính từ validated rows | total=91.45 |
| 3 | Không tool, trả text | Kết thúc vòng lặp | Giữ facts do tool tạo |

Nếu lượt 1 đòi publish, executor từ chối và trả tool error. Model không có quyền thêm tên mới vào allowlist. Mỗi proposal, kể cả bị chặn, vẫn tiêu ngân sách call để tránh lặp yêu cầu sai không giới hạn.

## Tự làm

**06.01A.** ScriptedPlanner có là LLM thật không?

**06.01B.** Model được tự gán context.aggregate bằng câu trả lời không?

[Lời giải theo mã 06.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được loop và tách proposal/model text khỏi facts.

[Mục lục phần](../README.md) · [Bài trước](../../05-idempotency-and-transactions/lessons/04-concurrency-and-versions.md) · [Bài tiếp](../../06-bounded-agents/lessons/02-budgets-and-final-verification.md)
