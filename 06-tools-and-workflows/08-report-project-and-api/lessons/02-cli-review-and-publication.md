# Bài 08.02 — CLI: đọc bản nháp rồi review

## Đi từng bước

Start với request_key, lấy run_id rồi run-to-review. Ba bước validate/aggregate/render dừng tại awaiting_review. Luồng CLI này không tự approve.

Đọc draft.markdown, aggregate, version và report_sha256. Review gửi decision, version và hash đã xem. Approve mới cho advance tới publication local; reject kết thúc. Hủy run đang mở qua cancel.

## Demo riêng

`python project/demo.py` dùng DB demo riêng, tự review fixture giả lập để kiểm happy path và export Markdown/JSON trace. Đây không phải phê duyệt thay báo cáo thật hoặc gửi ra ngoài.

Chạy lại demo dùng cùng key, tìm lại run/publication, không tạo effect công bố thứ hai. Muốn thử tác vụ khác dùng key/DB phù hợp, giữ rõ từng lần thử.

## Khi bị chặn

Đọc state/error trước khi hành động tiếp. JSON trả thành công không tự nghĩa completed. Với version/hash sai, không sửa ngẫu nhiên để qua kiểm tra; phải xem đúng bản hiện tại.

## Tự làm

**08.02A.** run-to-review có tự approve không?

**08.02B.** Demo tự approve áp dụng cho dữ liệu nào?

[Lời giải theo mã 08.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chạy và giải thích được điểm review và publication local.

[Mục lục phần](../README.md) · [Bài trước](../../08-report-project-and-api/lessons/01-project-contract-and-layers.md) · [Bài tiếp](../../08-report-project-and-api/lessons/03-api-and-recovery.md)
