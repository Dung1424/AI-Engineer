# Bài 04.01 — Lỗi nào sửa dữ liệu, lỗi nào thử lại

## Không gom mọi exception thành retry

CSV thiếu cột, order_id lặp, quantity sai hoặc ngày không hợp lệ là lỗi dữ liệu/hợp đồng. Gọi lại y nguyên thường không sửa được. Core đánh failed và dừng trước aggregate.

Lỗi tạm thời như dịch vụ chưa sẵn sàng có thể thử lại theo budget. Khi hết attempts, run blocked, lưu nơi bị chặn để người vận hành xử lý nguyên nhân rồi resume. Provider model lỗi là lớp riêng trong agent demo, không tự đổi sang planner giả.

## Hợp đồng lỗi phải đọc được

Project có PermanentToolError, TransientToolError, ToolTimeout, ConflictError và NotFoundError. API input sai 422, run không có404, version/trạng thái conflict409. Tool fail sau request hợp lệ có thể là HTTP200 kèm status=failed/blocked; phải đọc state chứ không chỉ status code.

## Áp dụng

Tạo fixture lỗi dữ liệu và fixture tool tạm thời fail rồi hồi phục. Kiểm số handler thực sự được gọi. Nếu mọi lỗi đều retry, app có thể tốn chi phí hoặc lặp tác dụng mà vẫn không tiến bộ.

## Chọn cách xử lý từ nguyên nhân

| Hiện tượng | Phân loại trong bài | Hướng xử lý |
| --- | --- | --- |
| Mã đơn trùng | PermanentToolError | Dừng, sửa dataset, tạo run mới |
| Tool đọc tạm thời chưa sẵn sàng | TransientToolError | Retry trong giới hạn; hết thì blocked |
| Deadline hợp tác hết | ToolTimeout, một lỗi transient | Chặn bước, kiểm nguyên nhân trước resume |
| expected_version cũ | ConflictError | Đọc lại state; không retry mù quyết định cũ |

Lỗi “tạm thời” cần được adapter ánh xạ rõ, không phải catch mọi Exception rồi chạy lại. Một bug code hoặc quyền sai thường không biến mất khi gọi lại nhanh hơn.

## Tự làm

**04.01A.** order_id trùng có nên retry y nguyên vô hạn không?

**04.01B.** HTTP200 của advance có chắc workflow đã completed không?

[Lời giải theo mã 04.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân loại lỗi và gắn đúng quyết định dừng/chặn/thử lại.

[Mục lục phần](../README.md) · [Bài trước](../../03-workflow-and-state/lessons/04-review-the-exact-draft.md) · [Bài tiếp](../../04-errors-and-recovery/lessons/02-retry-budget-and-backoff.md)
