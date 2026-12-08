# Bài 05.01 — Idempotency key: gửi lại không tạo tác vụ mới

## Bấm hai lần hoặc mất response

Server đã tạo run nhưng client mất response. Gửi lại cùng request_key với cùng input/phiên bản cần tìm lại cùng run, không tạo tác vụ thứ hai. Core băm dataset_id, snapshot hash và workflow_version để so yêu cầu.

Cùng key mà nội dung khác phải conflict. Key mới cho một yêu cầu mới có chủ đích, không tự đổi key sau mỗi timeout của cùng tác vụ. Nếu mỗi retry sinh UUID mới, server không có danh tính ổn định để deduplicate.

## Cùng effect, không nhất thiết cùng bytes

Run có thể đã tiến trạng thái khi caller gửi start lần nữa. Response có thể mới hơn, nhưng vẫn là cùng run và không tạo thêm tác vụ. Idempotency của nghiệp vụ không luôn nghĩa response byte-for-byte giống nhau.

Core dùng key trong một DB lab. Hệ thật còn cần phạm vi account, thời gian lưu và chính sách khi version/input thay đổi.

## Tự kiểm chứng

Gọi start hai lần, so run_id và số event run_created. Thử giữ key nhưng đổi snapshot:phải conflict. Đừng chỉ nhìn HTTP200 rồi kết luận không có bản ghi lặp.

## Ba request nhìn giống nhau nhưng ý nghĩa khác nhau

| Key | Fingerprint | Kết quả |
| --- | --- | --- |
| report-001 | Dữ liệu A/version 1 | Tạo run đầu |
| report-001 | Dữ liệu A/version 1 | Trả run cũ |
| report-001 | Dữ liệu B/version 1 | Conflict, không tái dùng key cho nội dung mới |
| report-002 | Dữ liệu A/version 1 | Tạo run mới theo yêu cầu logic mới |

Người gọi giữ key khi gửi lại cùng yêu cầu sau mất response. Nếu cứ tạo UUID mới mỗi lần bấm retry, server không biết đó là cùng yêu cầu. Key không tự là quyền truy cập; tenant/user scope phải bổ sung trong sản phẩm thật.

## Tự làm

**05.01A.** Mỗi retry tạo key mới có giúp nhận ra cùng tác vụ không?

**05.01B.** Cùng key nhưng payload khác có nên ghi đè im lặng không?

[Lời giải theo mã 05.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Gắn key ổn định với fingerprint và kiểm được no-duplicate task.

[Mục lục phần](../README.md) · [Bài trước](../../04-errors-and-recovery/lessons/04-resume-and-stop-conditions.md) · [Bài tiếp](../../05-idempotency-and-transactions/lessons/02-local-effect-ledger.md)
