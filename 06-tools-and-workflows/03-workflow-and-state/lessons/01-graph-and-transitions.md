# Bài 03.01 — Vẽ workflow bằng trạng thái và cạnh

## Bước xử lý không chỉ một danh sách lệnh

Core đi created→validated→aggregated→awaiting_review→approved→completed. Review reject kết thúc rejected; cancel kết thúc cancelled; dữ liệu sai thành failed; lỗi tạm thời có thể blocked.

Một cạnh chỉ hợp lệ khi điều kiện đúng. Không cho advance từ awaiting_review để tự bỏ qua duyệt, không cho reject rồi publish. Graph giúp nhìn tất cả đường có thể đi thay vì rải if tùy ý khắp route.

## Một bước commit có nghĩa gì

Advance nhận expected_version, chạy đúng một bước, sau đó lưu state/event trong transaction. Tool output được lưu để bước sau dùng, không yêu cầu model nhớ trong một đoạn chat dài.

Tên node/trạng thái nên thể hiện nghiệp vụ. validated là điều kiện đã đạt, không chỉ “đã gọi hàm”. Cần biết khi thất bại sẽ lưu gì và bước nào được phép tiếp.

## Áp dụng

Trước khi code, vẽ đường happy path, ít nhất một lỗi và một điều kiện dừng. Nếu chưa nói rõ sau restart nên ở đâu, bạn chưa mô tả đủ state cho workflow đó.

## Tự đi qua ba lần advance

| Lần gọi | State đầu | Tool | State sau | Version sau |
| --- | --- | --- | --- | ---: |
| Start | Chưa có | Snapshot | created | 0 |
| Advance 1 | created | validate_sales | validated | 1 |
| Advance 2 | validated | aggregate_sales | aggregated | 2 |
| Advance 3 | aggregated | render_report | awaiting_review | 3 |

Một `advance` chỉ chạy một bước. Khi ở awaiting_review, gọi advance nữa bị conflict vì chưa có quyết định duyệt. Bảng này cũng giải thích vì sao không suy bước hiện tại từ số message chat.

## Tự làm

**03.01A.** Có thể advance thẳng từ awaiting_review để bỏ qua review không?

**03.01B.** Vì sao cần đường lỗi/dừng trên graph?

[Lời giải theo mã 03.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Vẽ được trạng thái, cạnh và điều kiện chuyển của project.

[Mục lục phần](../README.md) · [Bài trước](../../02-contracts-and-permissions/lessons/04-untrusted-data-and-authority.md) · [Bài tiếp](../../03-workflow-and-state/lessons/02-state-versus-messages.md)
