# Bài 02.03 — Registry, allowlist và context do server cấp

## Tìm tên trong bảng đã định nghĩa

Registry ánh xạ tên sang input schema, output schema, handler và effect. Allowlist của bước là tập con được phép gọi ở đó. Có tên trong registry không có nghĩa mọi trạng thái/agent đều được sử dụng.

Workflow created chỉ được validate_sales; validated mới aggregate. Agent demo chỉ có validate/aggregate, không có render/publish/shell. Không dùng getattr tùy ý hoặc import một tên module do model gửi để thực thi.

## Arguments và context khác nhau

Arguments là dữ liệu không tin cậy từ người gọi/model. ToolContext chứa snapshot/validated facts do app cấp. Model không tự gửi một csv_text mới đè snapshot hoặc chọn path ngoài catalog.

Tool aggregate còn kiểm đã validate trước chưa. Nếu model gọi quá sớm, nhận lỗi hợp đồng thay vì tự đi đọc dữ liệu khác. Quyền và thứ tự phải được kiểm ở ranh giới thực thi, chứ không chỉ ẩn tool khỏi prompt.

## Áp dụng

Thử ba tình huống:tool lạ, tool có thật nhưng không được phép, tool được phép nhưng arguments sai. Cả ba cần bị dừng trước handler khi điều kiện không đúng.

## Tự làm

**02.03A.** Có tên trong registry có nghĩa được gọi ở mọi bước không?

**02.03B.** Model có nên tự điền trusted snapshot context không?

[Lời giải theo mã 02.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chặn đúng tool/tên/arguments trước handler và giữ ranh giới context.

[Mục lục phần](../README.md) · [Bài trước](../../02-contracts-and-permissions/lessons/02-results-and-exact-numbers.md) · [Bài tiếp](../../02-contracts-and-permissions/lessons/04-untrusted-data-and-authority.md)
