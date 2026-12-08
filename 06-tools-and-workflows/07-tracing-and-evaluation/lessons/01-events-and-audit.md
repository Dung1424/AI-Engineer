# Bài 07.01 — Trace cho biết điều gì thật sự đã chạy

## Event có cấu trúc

Mỗi event giữ run_id, seq, kind, payload và timestamp UTC. Tool attempt có tên/attempt; step commit có status; review giữ hash; publication giữ report_id/hash. Có thể truy đường đi bằng dữ liệu thay vì tin model text.

Seq sắp event trong DB. Timestamp có timezone tránh nhầm giờ; không lấy giờ hiển thị không rõ múi làm bằng chứng thứ tự tuyệt đối giữa nhiều máy.

## Trace cũng có ranh giới

Core ghi events cùng transaction bước. Crash trước commit có thể rollback event chưa commit. Trace không là lịch sử bền của mọi câu lệnh từng bắt đầu; telemetry attempt độc lập là thiết kế thêm khi cần.

State chứa snapshot CSV, event chủ yếu giữ ID/hash/error type. Dữ liệu thật cần quyền, retention và tránh log nhạy cảm tùy tiện. Lab giả lập không thay chính sách dữ liệu sản phẩm.

## Đọc trạng thái đúng

Requested khác confirmed. Đếm attempts/succeeded/published_local để xem retry/no duplicate. Không báo “đã thực hiện” nếu mới có proposal hoặc intent.

## Tự làm

**07.01A.** Requested có chứng minh effect đã confirmed không?

**07.01B.** Event chưa commit có thể mất khi crash không?

[Lời giải theo mã 07.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc trace theo ID, trạng thái và phạm vi commit.

[Mục lục phần](../README.md) · [Bài trước](../../06-bounded-agents/lessons/04-frameworks-and-mcp.md) · [Bài tiếp](../../07-tracing-and-evaluation/lessons/02-golden-data-and-reconciliation.md)
