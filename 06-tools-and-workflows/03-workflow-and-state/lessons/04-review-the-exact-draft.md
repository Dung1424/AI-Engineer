# Bài 03.04 — Duyệt đúng nội dung, không chỉ một ID tác vụ

## Một approval phải gắn vào thứ đã xem

Draft có markdown và SHA-256. Review gửi expected_version, decision và report_sha256 của bản đang chờ. Engine chỉ chấp nhận ở awaiting_review và đúng hash. Một approval chung cho run không đủ nếu nội dung có thể thay sau khi người duyệt đã đọc.

Khi publish, engine kiểm lại hash nội dung và approval trùng draft. Publication ở bài học chỉ là bản ghi SQLite cục bộ, không gửi cho ai hoặc lên dịch vụ ngoài.

## Vai trò trong lab

CLI/API cho phép mô phỏng approve/reject để học luồng. API local chưa có auth/phân vai; không coi ai gọi review route cũng là reviewer hợp lệ trong hệ production. Khi triển khai thật phải bổ sung danh tính/quyền và audit phù hợp.

Demo tự duyệt dữ liệu giả lập trong DB demo riêng để kiểm happy path; không tự phê duyệt tài liệu của người dùng hoặc hành động đối ngoại.

## Áp dụng

Xem report và số liệu trước khi chạy lệnh review. Thử sai hash hoặc version cũ để biết engine từ chối. Đây là một bước trong bài học, không yêu cầu bạn xác nhận việc mình đang tạo file tài liệu.

## Vì sao cần cả hash lẫn version?

Hash trả lời “có phải đúng nội dung đã xem không?”. Version trả lời “state có còn như lúc tôi đọc không?”. Nếu hai tab cùng mở version 3, tab A duyệt làm version 4; tab B gửi quyết định cũ phải bị chặn, dù vẫn cầm đúng hash nội dung.

Hash không nói ai duyệt hoặc có đủ vai trò không. API học tập chưa có auth; môi trường thật phải ràng buộc danh tính/quyền reviewer riêng. Không dùng hash như mật khẩu.

## Tự làm

**03.04A.** Approval có nên gắn với hash nội dung đã xem không?

**03.04B.** Review route local chưa auth có thể đem dùng như phân quyền production không?

[Lời giải theo mã 03.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Gắn quyết định review với đúng draft/version và nêu giới hạn lab.

[Mục lục phần](../README.md) · [Bài trước](../../03-workflow-and-state/lessons/03-snapshots-and-checkpoints.md) · [Bài tiếp](../../04-errors-and-recovery/lessons/01-classify-failures.md)
