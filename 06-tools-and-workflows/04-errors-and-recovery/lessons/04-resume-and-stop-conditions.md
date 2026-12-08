# Bài 04.04 — Resume, terminal state và điều kiện dừng

## Resume không phải chạy lại từ đầu

Blocked giữ blocked_from, error và step_count. Resume sau khi xử lý nguyên nhân trả về trạng thái trước bước bị chặn; advance thử bước đó tiếp, không bỏ qua output cần có. Failed do dữ liệu sai là terminal, chưa có cơ chế sửa input ngay trong cùng run.

Completed, rejected, cancelled, failed là trạng thái kết thúc. Completed advance với version hiện tại trả lại cùng kết quả, không tạo publication lần hai. Version cũ vẫn conflict để người gọi biết đang giữ trạng thái lỗi thời.

## Budget cấp run

MAX_STEPS=8 tính số bước xử lý đã thử, publish cũng tính một bước; review/resume không tự reset bộ đếm. Sau tám lần bước fail rồi resume, lần advance tiếp dừng budget_exhausted. Ngân sách này không tự là deadline thời gian toàn workflow.

Agent có budget riêng max_turns/max_calls; loop không được kéo dài vô hạn vì model cứ đề xuất tool cũ. Một stop_reason không đồng nghĩa nghiệp vụ đã đạt mục tiêu.

## Áp dụng

Tạo test bị chặn, khởi động lại, resume và hết budget. Luôn nói rõ trạng thái nào được tiếp và output nào được giữ bền trước khi quyết định retry/resume.

## Tự làm

**04.04A.** Resume có xóa toàn bộ step_count không?

**04.04B.** model_finished có tự nghĩa báo cáo đã được công bố không?

[Lời giải theo mã 04.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được phục hồi có giới hạn và phân biệt stop với thành công nghiệp vụ.

[Mục lục phần](../README.md) · [Bài trước](../../04-errors-and-recovery/lessons/03-timeouts-and-cancellation.md) · [Bài tiếp](../../05-idempotency-and-transactions/lessons/01-request-keys.md)
