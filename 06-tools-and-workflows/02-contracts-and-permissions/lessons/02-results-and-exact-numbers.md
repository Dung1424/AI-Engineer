# Bài 02.02 — Tool result và số liệu có thể đối chiếu

## Tiền bắt đầu từ chuỗi thập phân

float 0.1+0.2 có thể hiện 0.30000000000000004 vì biểu diễn nhị phân. Decimal('0.1')+Decimal('0.2') cho 0.3 theo cấu hình thông thường. Đừng tạo Decimal từ float rồi nghĩ đã loại sai khác nguồn.

CSV mẫu dùng unit_price chuỗi có đúng hai chữ số lẻ, quantity nguyên. A001:2×10.10=20.20; A003:3×7.25=21.75; khu north tổng41.95. Tổng năm đơn là91.45 USD, số lượng12. Đây là dữ liệu giả lập, không là báo cáo tài chính thật.

## Hợp đồng đầu ra

AggregateResult giữ row_count, quantity, currency, total và groups. Tiền serialize thành chuỗi để không đưa float vào JSON rồi làm mất ý nghĩa. Có schema output giúp bắt tool trả thiếu/sai dạng trước khi state tiếp tục.

Schema không tự chứng minh công thức đúng. Golden fixture và đối chiếu tổng nhóm/tổng nguồn kiểm phần số học. Report dùng trực tiếp facts đã tính, không nhờ LLM tự cộng lại từ văn bản.

## Áp dụng

Ghi đơn vị và quy tắc làm tròn khi bài toán cần. Không trộn USD/VND hoặc tiền/quantity chỉ vì các cột đều là số. Với dữ liệu lớn, precision/rounding cũng phải được thiết kế.

## Đối chiếu từ dòng tới nhóm

A001 = 2 × 10.10 = 20.20 và A003 = 3 × 7.25 = 21.75. Cả hai thuộc north nên north = 41.95. Central = 24.00, south = 25.50; tổng = 24.00 + 41.95 + 25.50 = **91.45 USD**.

`{"total":"91.45","currency":"USD"}` giữ số tiền dạng chuỗi chính xác trong JSON. Khi cộng lại, đổi chuỗi sang Decimal, không sang float trước. Schema nhận một chuỗi hợp lệ không chứng minh công thức đúng; golden fixture và reconciliation mới kiểm điều đó.

![Tổng theo khu vực, đơn vị USD](../../figures/sales-totals.png)

## Tự làm

**02.02A.** Nên dùng Decimal("0.1") hay Decimal(0.1) để bắt đầu từ giá chữ số thập phân đã biết?

**02.02B.** 20.20+21.75 bằng bao nhiêu?

[Lời giải theo mã 02.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giữ số liệu/đơn vị có kiểm chứng và phân biệt schema với tính đúng công thức.

[Mục lục phần](../README.md) · [Bài trước](../../02-contracts-and-permissions/lessons/01-input-schemas.md) · [Bài tiếp](../../02-contracts-and-permissions/lessons/03-allowlists-and-trusted-context.md)
