# Bài 07.04 — Đánh giá agent theo nhiệm vụ và chi phí

## Không chỉ chấm câu cuối

Task success cần facts đúng, tool được phép, đạt mục tiêu, không effect ngoài dự kiến và dừng trong budget. Tool choice đúng một lượt chưa chứng minh cả chuỗi tốt. Final text tự nhiên không thay tính đúng.

Ghi turns, calls, lỗi schema, denied calls, latency/cost và vòng lặp. Tỷ lệ thành công cần mẫu số, tập nhiệm vụ và planner/model cụ thể.

## Các mức thử nghiệm khác nhau

ScriptedPlanner kiểm loop do code định nghĩa. Mock HTTP kiểm contract. Chỉ chạy model thật trên tập nhiệm vụ mới đo hành vi chọn tool của model đó. Môi trường đối chiếu chưa có số này.

LLM judge có thể hỗ trợ phần diễn đạt, không thay assertions về tổng tiền, hash, quyền hoặc ledger. Những điều xác định đó có thể kiểm trực tiếp bằng code.

## So baseline

So workflow với agent trên cùng mục tiêu/ràng buộc. Nếu agent tăng chi phí mà không tăng phạm vi hữu ích, chưa có lý do mở thêm quyền. Thiết kế phép so để có thể ghi nhận cả không cải thiện.

## Tự làm

**07.04A.** Scripted success có chứng minh model thật chọn tool tốt không?

**07.04B.** Tổng91.45/publication duy nhất nên chỉ giao LLM judge chấm không?

[Lời giải theo mã 07.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đánh giá facts, quyền, budget và phân biệt các mức thử nghiệm.

[Mục lục phần](../README.md) · [Bài trước](../../07-tracing-and-evaluation/lessons/03-fault-injection.md) · [Bài tiếp](../../08-report-project-and-api/lessons/01-project-contract-and-layers.md)
