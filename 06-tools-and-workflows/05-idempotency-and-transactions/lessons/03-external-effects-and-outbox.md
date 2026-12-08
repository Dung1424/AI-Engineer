# Bài 05.03 — Effect ngoài và khoảng trống khi crash

## Outcome có thể chưa rõ

App gọi gửi email, email đã gửi nhưng process crash trước khi lưu acknowledgement. State cũ sau restart có thể khiến gửi lại. Checkpoint không tự đóng khoảng trống này.

Nếu provider hỗ trợ idempotency key, dùng key ổn định theo effect và đối soát kết quả. Timeout không chứng minh chưa xảy ra; trước khi retry cần hiểu outcome và khả năng dedup của bên nhận.

## Outbox làm gì

Có thể ghi ý định gửi trong cùng transaction nghiệp vụ, rồi worker chuyển đi. Worker vẫn có thể gửi lặp khi mất acknowledgement; nên provider/receiver/ledger còn cần dedup hoặc reconciliation. Outbox không là phép màu exactly-once mọi hệ.

Core chưa có email/payment/outbox. Publication chỉ local; không lấy test local làm chứng nhận phân tán. Khi mở rộng cần trạng thái pending/unknown/confirmed phù hợp.

## Tự áp dụng

Vẽ điểm crash trước call, sau effect và trước lưu acknowledgement. Với từng điểm, nêu chạy lại gây gì và bằng chứng nào xác nhận effect.

## Tự làm

**05.03A.** Mất acknowledgement có nghĩa effect chắc chưa xảy ra không?

**05.03B.** Outbox có tự bảo đảm email gửi đúng một lần không?

[Lời giải theo mã 05.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nhận ra crash gap và đặt idempotency ở đúng effect boundary.

[Mục lục phần](../README.md) · [Bài trước](../../05-idempotency-and-transactions/lessons/02-local-effect-ledger.md) · [Bài tiếp](../../05-idempotency-and-transactions/lessons/04-concurrency-and-versions.md)
