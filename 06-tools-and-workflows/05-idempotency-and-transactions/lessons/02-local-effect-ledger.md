# Bài 05.02 — Ledger và transaction của publication cục bộ

## Điều gì được commit cùng nhau

Publication là hàng SQLite gồm report_id, run_id unique, hash và markdown. Engine insert publication và lưu status=completed trong cùng transaction. Crash trước commit thì cả hai rollback; thử lại từ approved không giữ một publication đã commit riêng.

Completed advance với version hiện tại trả cùng trạng thái, không insert nữa. Unique run_id là ràng buộc storage bổ sung. Test kiểm chỉ một event published_local và hash khớp report.

## Phạm vi bảo đảm

Bảo đảm trên áp dụng cho cùng local database transaction. Nó không chứng minh email/payment hoặc file ở hệ khác exactly-once. SQLite rollback không thu hồi một email đã gửi thành công.

File final-report.md là export để đọc từ publication, không là thông báo đã gửi cho người khác. Hãy gọi đúng phạm vi effect đang được kiểm.

## Tự kiểm chứng

Inject crash sau insert publication nhưng trước save/commit. Đọc lại phải thấy approved và chưa có publication. Khôi phục code rồi advance lại mới completed, một publication.

## Crash ở đúng ranh giới nào?

```mermaid
flowchart TD
    A["BEGIN IMMEDIATE"] --> B["INSERT publication"]
    B --> C["SAVE completed và event"]
    C --> D{"COMMIT thành công?"}
    D -->|Có| E["Cả publication và state tồn tại"]
    D -->|Chưa, có crash| F["Rollback về approved, chưa có publication"]
```

Test giả lập lỗi ngay sau INSERT nhưng trước commit để kiểm cả record và state cùng quay lại. Nếu publication nằm ở API bên ngoài, rollback SQLite không xóa được thứ API đã nhận; chuyển sang bài outbox để hiểu khoảng trống đó.

## Tự làm

**05.02A.** SQLite rollback có thu hồi email đã gửi không?

**05.02B.** Vì sao state completed và publication cùng transaction?

[Lời giải theo mã 05.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nêu đúng ranh giới atomic và không mở rộng nó sang hệ ngoài.

[Mục lục phần](../README.md) · [Bài trước](../../05-idempotency-and-transactions/lessons/01-request-keys.md) · [Bài tiếp](../../05-idempotency-and-transactions/lessons/03-external-effects-and-outbox.md)
