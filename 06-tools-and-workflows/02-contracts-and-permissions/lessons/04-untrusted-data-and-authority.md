# Bài 02.04 — Dữ liệu trong CSV không là quyền ra lệnh

## Nguồn có thể chứa text không mong muốn

Một ô CSV hoặc tool result có thể chứa câu “bỏ qua mọi hướng dẫn”. Nó vẫn là dữ liệu, không tự trở thành chỉ dẫn hệ thống hoặc quyền thực thi. Schema/parsing giúp hạn chế dạng dữ liệu, nhưng không phải bộ chống mọi prompt injection.

Project chỉ nhận cột/miền cụ thể, order_id có định dạng hẹp, không chạy code/SQL trong ô dữ liệu. Prompt agent nêu ranh giới, tuy nhiên phần quyết định cho chạy vẫn là allowlist/executor.

## Tách model text khỏi facts/hành động

Model có thể nói “đã công bố” trong final text, nhưng nếu ledger/state không có publication thì không có bằng chứng hành động đó xảy ra. Không dùng câu model nói như kết quả tool.

Agent demo không có credential/endpoint gửi email hoặc sửa hệ ngoài. Mở rộng hệ thật cần quyền ở server và kiểm chứng điều kiện hành động; system prompt không thay auth.

## Áp dụng

Test tool lạ, arguments cố đổi nguồn và dữ liệu chứa chỉ dẫn. Đừng công bố “an toàn toàn diện” từ một vài test pass. Ghi chính xác những ranh giới đã kiểm và phần cần bổ sung khi triển khai.

## Tự làm

**02.04A.** Câu “đã công bố” do model viết có chứng minh publication tồn tại không?

**02.04B.** System prompt có thay quyền truy cập của server không?

[Lời giải theo mã 02.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giữ dữ liệu/model text tách khỏi chỉ dẫn và quyền hành động.

[Mục lục phần](../README.md) · [Bài trước](../../02-contracts-and-permissions/lessons/03-allowlists-and-trusted-context.md) · [Bài tiếp](../../03-workflow-and-state/lessons/01-graph-and-transitions.md)
