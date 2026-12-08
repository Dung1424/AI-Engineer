# Bài 04.03 — Deadline, timeout và cancel không phải phép xóa thời gian

## Timeout quan sát khác dừng tác dụng

Báo caller hết thời gian không bảo đảm thao tác bên ngoài đã bị hủy. Một payment/email có thể hoàn tất sau timeout; retry phải kiểm outcome/idempotency. Không hứa “timeout rồi là chưa xảy ra”.

Core dùng cooperative deadline:ToolContext kiểm clock trước/sau và trong vòng đọc/tính. Nếu quá deadline, ToolTimeout được phân loại tạm thời. Nó không kill được một hàm bị kẹt ở lệnh blocking không kiểm deadline.

## Hủy ở ranh giới bước

Cancel route đổi state giữa các bước và chặn advance tiếp. Bài học không có preemption/hard cancel của thread/process đang chạy; transaction ngắn của core còn giữ lock khi bước đang xử lý.

Với network/CPU task dài, thiết kế cancellation của transport/process và xử lý outcome riêng. asyncio wait/cancel cũng có điều kiện hợp tác, không phải bảo đảm mọi side effect đã rollback.

## Áp dụng

Test bằng clock giả để deadline không phụ thuộc sleep. Ghi rõ giới hạn kiểm thử:ta xác minh cooperative timeout/budget, chưa chứng nhận hard timeout mọi thư viện hoặc dịch vụ.

## Tự làm

**04.03A.** Client timeout có chứng minh một thao tác ghi ngoài chưa xảy ra không?

**04.03B.** Deadline của core có kill mọi hàm blocking không?

[Lời giải theo mã 04.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nêu đúng bảo đảm của timeout/cancel và không retry mù khi outcome chưa rõ.

[Mục lục phần](../README.md) · [Bài trước](../../04-errors-and-recovery/lessons/02-retry-budget-and-backoff.md) · [Bài tiếp](../../04-errors-and-recovery/lessons/04-resume-and-stop-conditions.md)
