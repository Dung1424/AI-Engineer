# Bài 01.03 — Workflow cố định và agent chọn bước tiếp

## Ai quyết định đường đi

Workflow quy định đường/nhánh bằng code: validate→aggregate→draft→review→publish. Agent cho model một phạm vi để đề xuất bước tiếp theo dựa vào quan sát. Cả hai vẫn cần schema, trạng thái, giới hạn và kiểm chứng.

Báo cáo CSV có bước tính rõ ràng thường bắt đầu tốt bằng workflow. Một nhiệm vụ khám phá chưa biết cần truy vấn gì có thể cân nhắc agent, nhưng thêm quyền lựa chọn cũng tăng số đường lỗi và chi phí đánh giá.

## Ví dụ so đúng phạm vi

Project chính không gọi LLM để cộng tiền hoặc tự duyệt báo cáo. Agent demo riêng chỉ được validate/aggregate, có budget lượt/call và không được publish. ScriptedPlanner giúp kiểm loop offline, không giả làm một model suy luận thật.

Có thể ghép bước model vào graph cố định khi cần phân loại hoặc soạn nhận xét. Không phải mọi app nhiều bước đều cần agent tự trị hoặc nhiều agent.

## Áp dụng

Trước khi chọn framework, hãy vẽ phần nào biết sẵn thứ tự, phần nào thật sự cần model chọn. Đo baseline workflow rồi mới mở quyền chọn ở nơi có lợi ích cụ thể.

## Tự làm

**01.03A.** Nhiều bước có tự đồng nghĩa cần agent không?

**01.03B.** Workflow có thể chứa một bước gọi model không?

[Lời giải theo mã 01.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn workflow/agent từ nhu cầu điều phối, không từ tên công nghệ.

[Mục lục phần](../README.md) · [Bài trước](../../01-tools-and-workflows/lessons/02-model-proposal-and-execution.md) · [Bài tiếp](../../01-tools-and-workflows/lessons/04-effects-and-trust.md)
