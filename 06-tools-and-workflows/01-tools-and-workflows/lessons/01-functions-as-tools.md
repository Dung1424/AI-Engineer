# Bài 01.01 — Từ hàm Python tới một tool có hợp đồng

## Bắt đầu bằng một hàm bình thường

Hàm `multiply(quantity, unit_price)` nhận đầu vào và trả kết quả. Khi đưa cho hệ thống AI sử dụng, cần thêm tên, mô tả, schema đầu vào/đầu ra, điều kiện được gọi và cách báo lỗi. Tool vẫn là code hoặc dịch vụ thực, không phải một câu prompt tự có quyền làm mọi việc.

Ví dụ aggregate_sales chỉ nhận group_by=region; dữ liệu lấy từ snapshot mà server đã chọn. Nó không nhận đường dẫn tùy ý, SQL hoặc code do model sinh. Đầu ra gồm tổng, số dòng và nhóm để kiểm chứng.

## Hợp đồng làm rõ trách nhiệm

Tên/mô tả giúp chọn công cụ; schema giúp kiểm cấu trúc; quyền và điều kiện nghiệp vụ do executor/app kiểm. Có schema đúng chưa chắc đủ quyền hoặc đúng thời điểm.

Một tool “xử lý mọi thứ” rất khó kiểm tra. Tách validate, aggregate và render giúp biết lỗi xảy ra trước hay sau phép tính. Tách có mục đích, không tạo nhiều lớp chỉ để có tên kiến trúc.

## Áp dụng

Khi thiết kế tool, viết một input đúng, một input sai và kết quả mong đợi trước. Thử hàm trực tiếp bằng dữ liệu nhỏ; chưa cần LLM để biết phép cộng hoặc kiểm CSV có đúng không.

## Thử phép tính nhỏ trước

```python
from decimal import Decimal

quantity = 2
unit_price = Decimal('10.10')
line_total = unit_price * quantity
print(format(line_total, '.2f'))  # 20.20
```

Đây mới là phép tính của hàm. Khi đưa thành tool, bạn phải xác định quantity có nhận số âm không, giá sai định dạng báo lỗi gì và tool đọc dữ liệu từ đâu. Không để model tự quyết các quy tắc này qua mỗi prompt.

## Tự làm

**01.01A.** Một tool có phải chỉ là mô tả bằng prompt không?

**01.01B.** aggregate_sales nên nhận đường dẫn file bất kỳ do model chọn không?

[Lời giải theo mã 01.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Mô tả được tool bằng input, output, điều kiện và lỗi.

[Mục lục phần](../README.md) · [Bài tiếp](../../01-tools-and-workflows/lessons/02-model-proposal-and-execution.md)
