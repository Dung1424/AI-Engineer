# Bài 03.02 — State nghiệp vụ khác lịch sử chat

## State giữ những gì cần tiếp tục

Run lưu dataset snapshot, workflow version, step_count, status, validated data, aggregate, draft, approval, error và publication_id. Database còn có revision/version. Không cần ghi mọi token suy nghĩ để biết bước sau phải làm gì.

Messages giúp model đọc cuộc trao đổi/tool results trong agent loop. Nó không tự là ledger chính xác của nghiệp vụ; model có thể hiểu sai hoặc runtime cắt bớt lịch sử. Core workflow dùng state có cấu trúc làm nguồn điều phối.

## State cần serialize được

Chuỗi, list, dict, số/bool/None có thể ghi JSON. Connection, file handle, coroutine hoặc một object model đang sống không phù hợp làm checkpoint JSON trực tiếp. Tách tài nguyên runtime khỏi dữ liệu cần lưu.

Tiền giữ chuỗi, timestamp có timezone, ID rõ. Nếu đổi schema/graph, phải tính tương thích state đã lưu; project có workflow_version và chặn version không khớp, chưa có migration tự động.

## Áp dụng

Với mỗi trường, hỏi bước nào tạo và ai được sửa. Không cho model viết trực tiếp status=completed/approval vào state chỉ vì nó trả đúng JSON.

## Tự làm

**03.02A.** Messages có tự là sổ cái nghiệp vụ chính xác không?

**03.02B.** Có nên lưu SQLite connection trực tiếp trong JSON checkpoint không?

[Lời giải theo mã 03.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Thiết kế state có cấu trúc, tách khỏi tài nguyên và messages.

[Mục lục phần](../README.md) · [Bài trước](../../03-workflow-and-state/lessons/01-graph-and-transitions.md) · [Bài tiếp](../../03-workflow-and-state/lessons/03-snapshots-and-checkpoints.md)
