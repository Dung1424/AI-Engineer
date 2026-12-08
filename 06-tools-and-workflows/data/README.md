# Dữ liệu doanh số giả lập

Hai CSV được tạo để học, không chứa dữ liệu kinh doanh thật. Đơn vị **USD** chỉ phục vụ ví dụ hai chữ số thập phân, không có thuế, phí, hoàn tiền hay quy đổi ngoại tệ. Mỗi dòng là một đơn đơn giản, không mô hình hóa đơn nhiều sản phẩm.

| Cột theo đúng thứ tự | Quy tắc |
| --- | --- |
| `order_id` | Mã chữ/số/gạch dưới/gạch ngang, duy nhất trong file |
| `order_date` | Ngày ISO `YYYY-MM-DD` |
| `region` | `north`, `south` hoặc `central` |
| `quantity` | Chuỗi chữ số biểu diễn số nguyên 1–10000 |
| `unit_price` | Chuỗi giá không âm, 1–8 chữ số phần nguyên và đúng 2 chữ số thập phân |

File giới hạn 100000 bytes và 1000 dòng. Header phải đúng cả tên lẫn thứ tự. Dòng sai làm **toàn bộ run failed**, không âm thầm bỏ dòng hoặc sửa số liệu.

## Tự kiểm trước khi chạy chương trình

| Đơn | Phép tính | Thành tiền USD |
| --- | --- | ---: |
| A001 | 2 × 10.10 | 20.20 |
| A002 | 1 × 15.50 | 15.50 |
| A003 | 3 × 7.25 | 21.75 |
| A004 | 2 × 12.00 | 24.00 |
| A005 | 4 × 2.50 | 10.00 |
| Tổng | 5 dòng, 12 sản phẩm | **91.45** |

Nhóm `central=24.00`, `north=41.95`, `south=25.50`; tổng nhóm cũng bằng 91.45. Xem [biểu đồ đối chiếu](../figures/sales-totals.png).

`sample-sales.csv` là fixture hợp lệ. `invalid-sales.csv` lặp `order_id=A001`; expected là dừng ở validate, không có aggregate/draft/publication. Ngày thuộc tháng 12/2026 là dữ liệu mẫu, không phải dữ liệu live.

Ứng dụng chỉ nhận `dataset_id` trong catalog. Nội dung được chụp và hash khi start; bước sau dùng snapshot đã lưu. Nếu sửa file nguồn rồi dùng lại request key cũ, start báo conflict vì fingerprint thay đổi. Muốn học dữ liệu mới, chọn key mới. Hash chỉ nhận diện bytes, không chứng minh dữ liệu đúng về nghiệp vụ.

[Mục lục](../README.md)
