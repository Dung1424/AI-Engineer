# Bài 05.04 — Hai request cùng version: xử lý cạnh tranh

## Hai người cùng advance

Cả hai giữ expected_version0. Core BEGIN IMMEDIATE, đọc/so version trong transaction. Request đầu commit validated/version1. Request sau vẫn kỳ vọng0 sẽ conflict trước handler.

Test hai thread xác minh một validated, một conflict và chỉ một validate attempt. Không âm thầm coi hai request cũ là cho phép chạy hai bước tiếp nhau.

## Lock có giới hạn sử dụng

Core giữ writer lock khi chạy bước CPU ngắn với tối đa1000 dòng. Không đặt LLM call60 giây hoặc dịch vụ mạng dài vào lock này rồi coi như kiến trúc production tốt. Task dài cần queue/lease/checkpoint/effect policy phù hợp.

Revision/version chống state cũ khác workflow_version định danh graph/schema. Đổi graph cần tương thích/migration; core chặn version workflow không khớp, chưa tự migrate.

## Khi gặp conflict

Đọc run mới rồi quyết định lại. Đừng chỉ thay expected_version để ép một review cũ qua bản nội dung mới chưa xem. Cả version và hash đều có ý nghĩa.

## Hai caller cùng đọc version 0

A và B đều thấy created/version 0. A lấy writer lock, kiểm version 0, validate và commit version 1. B chờ khóa rồi load thấy version 1; expected 0 không khớp nên nhận conflict. B phải đọc state mới để quyết định bước tiếp, không coi thao tác A chưa chạy.

Engine kiểm version bên trong `BEGIN IMMEDIATE`, không kiểm ngoài rồi mới mở transaction. Nếu kiểm ở ngoài, hai caller đều có thể vượt qua cổng trước khi một bên ghi state. Lab dùng hai thread để kiểm đường tranh chấp này; chưa phải benchmark tải lớn.

## Tự làm

**05.04A.** Hai request expected_version0 có cùng được advance thành công không?

**05.04B.** Có nên giữ SQLite lock qua một LLM call dài không?

[Lời giải theo mã 05.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được concurrency và phân biệt revision với version graph.

[Mục lục phần](../README.md) · [Bài trước](../../05-idempotency-and-transactions/lessons/03-external-effects-and-outbox.md) · [Bài tiếp](../../06-bounded-agents/lessons/01-tool-calling-loop.md)
