# Bài 03.03 — Snapshot đầu vào và checkpoint giữa bước

## Dữ liệu không được đổi âm thầm giữa run

Khi start, server đọc CSV từ catalog, lưu nội dung và SHA-256 vào run. Nếu file nguồn sau đó đổi, run vẫn dùng snapshot ban đầu. Cùng request_key nhưng snapshot/phiên bản khác sẽ conflict thay vì coi như cùng tác vụ.

Điều này giúp report có thể truy về đúng đầu vào. Hash định danh nội dung, không tự chứng minh nó đúng hoặc có quyền sử dụng.

## Checkpoint đã commit

Sau validate, output lưu vào state; process restart thì advance từ validated để aggregate, không validate lại tùy ý. Nếu crash giữa một bước trước commit, transaction rollback và bước đó có thể cần chạy lại.

Các tool core chỉ đọc/tạo nháp nên thiết kế cho re-execution. Với effect ngoài transaction, cần idempotency/reconciliation riêng; checkpoint không biến mọi call thành exactly-once.

## Áp dụng

Test restart sau một bước đã commit và crash trước commit. Hai tình huống có kết quả khác nhau cần được giải thích rõ. Trace bền ghi các event đã commit, chưa là bằng chứng mọi thao tác chưa commit từng xảy ra.

## Thử nghĩ về hai lần mở chương trình

Lần đầu tạo run rồi validate và commit: DB giữ snapshot, validated rows, status=validated và version=1. Tắt Python không xóa record. Lần sau tạo engine mới với cùng DB, load run, gửi expected_version=1; engine chạy aggregate từ snapshot cũ, không đọc lại một file có thể đã đổi.

Nếu crash trước commit validate, DB vẫn created/version=0; bước validate có thể chạy lại. Vì vậy cần biết boundary commit ở đâu, không chỉ thấy “đã lưu state” là kết luận mọi bước chỉ chạy một lần. Lab 03 tạo engine mới để bạn trực tiếp quan sát sự khác nhau này.

## Tự làm

**03.03A.** Nguồn CSV đổi sau start thì run có dùng dữ liệu mới không?

**03.03B.** Crash trước commit có nghĩa output bước đó đã được lưu bền không?

[Lời giải theo mã 03.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Truy đúng đầu vào và ranh giới checkpoint/re-execution.

[Mục lục phần](../README.md) · [Bài trước](../../03-workflow-and-state/lessons/02-state-versus-messages.md) · [Bài tiếp](../../03-workflow-and-state/lessons/04-review-the-exact-draft.md)
