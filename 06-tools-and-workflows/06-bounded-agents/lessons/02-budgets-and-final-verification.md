# Bài 06.02 — Budget và xác minh mục tiêu cuối

## Nhiều loại giới hạn

Demo mặc định max_turns4, max_calls4. Một lượt có thể đề xuất nhiều calls, nên hai số không đồng nghĩa. App kiểm từng call trước khi chạy; khi hết budget không chạy nốt proposal còn lại.

model_finished chỉ nghĩa model không yêu cầu tool tiếp. Nếu nó trả lời ngay, facts có thể None. Thành công nghiệp vụ cần tiêu chí riêng:đã aggregate hợp lệ, đối chiếu facts và không có effect ngoài quyền.

## Vòng xấu phải dừng

Model có thể lặp tool cũ hoặc đòi publish_report. Demo trả lỗi có cấu trúc và giữ allowlist, không mở thêm quyền cho tiện. stop_reason phân biệt tool_budget, turn_budget và model_finished.

Timeout mỗi provider request không là deadline toàn tác vụ. Nhiều lượt chậm vẫn có thể kéo dài; hệ thật cần tổng budget thời gian/chi phí theo mục tiêu.

## Tự kiểm

Dùng planner luôn đòi tool không được phép, kiểm số calls và handler thành công. Không đánh đồng vòng lặp đã dừng với báo cáo đã completed.

## Tự làm

**06.02A.** Một turn có thể có nhiều tool calls không?

**06.02B.** model_finished có chứng minh facts đầy đủ không?

[Lời giải theo mã 06.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chặn loop bằng budget và xác minh kết quả từ dữ liệu thực thi.

[Mục lục phần](../README.md) · [Bài trước](../../06-bounded-agents/lessons/01-tool-calling-loop.md) · [Bài tiếp](../../06-bounded-agents/lessons/03-connect-a-real-planner.md)
