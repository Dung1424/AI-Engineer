# Bài 04.02 — Retry có giới hạn và chỉ ở ranh giới an toàn

## Một retry chạy lại gì

Executor có max_attempts=2:tổng tối đa hai lần handler trong một advance, chứ không phải lần đầu cộng thêm hai retry. Chỉ TransientToolError được thử lại; schema/permanent error dừng.

Core chỉ cho effect read/draft. Publication nằm ngoài executor retry, do transaction riêng đảm bảo. Nếu sau này thêm tool ghi mạng, không copy chính sách read-only sang nó mà chưa có idempotency.

## Backoff và deadline tổng

Hệ thật có thể dùng exponential backoff+jitter để tránh nhiều worker cùng gọi lại. Ví dụ base0.5, hệ số2 cho các khoảng0.5,1,2 giây trước giới hạn. Đây là minh họa, chưa tính jitter/deadline và không là cấu hình tối ưu cho mọi API.

Executor lab retry ngay để dễ kiểm thử, không có sleep dài. Nó không được mô tả như chính sách network retry production hoàn chỉnh. Còn có max step cấp run và max turn/call cấp agent để chặn vòng lặp.

## Áp dụng

Ghi attempt number, error type và bước kết thúc. Test handler fail một lần rồi thành công, fail hết và permanent fail; đừng chỉ test một đường luôn thành công.

## Đếm attempts bằng timeline

Với max_attempts=2: attempt 1 lỗi tạm thời → attempt 2 lỗi → state blocked. Sau khi sửa nguyên nhân, resume trả state về bước cũ; advance mới bắt đầu ngân sách attempts của bước mới. `step_count` cấp run vẫn tăng để tránh resume vô hạn.

Ví dụ bài tự làm dùng max_attempts=5, base_delay=0.5, cap=2 tạo bốn khoảng chờ `[0.5, 1.0, 2.0, 2.0]`. Số khoảng chờ bằng attempts−1 vì không chờ sau lần cuối. Core hiện retry ngay, không áp dụng lịch chờ này.

![Lịch backoff minh họa, không phải delay của core](../../figures/retry-delays.png)

## Tự làm

**04.02A.** max_attempts=2 cho tối đa mấy lần handler?

**04.02B.** Read-only retry policy có tự an toàn cho gửi email không?

[Lời giải theo mã 04.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đếm đúng attempts và đặt retry ở ranh giới effect phù hợp.

[Mục lục phần](../README.md) · [Bài trước](../../04-errors-and-recovery/lessons/01-classify-failures.md) · [Bài tiếp](../../04-errors-and-recovery/lessons/03-timeouts-and-cancellation.md)
