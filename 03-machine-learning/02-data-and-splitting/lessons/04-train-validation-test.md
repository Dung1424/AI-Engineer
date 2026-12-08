# Bài 02.04 — Chia train, validation, test và stratify

## Ba tập phục vụ ba việc

Train dùng fit các tham số và tiền xử lý. Validation dùng lựa chọn như ngưỡng hoặc phương án. Test chỉ dùng để chấm phương án đã chốt theo thiết kế. Nếu liên tục sửa model khi thấy test chưa đẹp, tập đó đã tham gia lựa chọn.

Project chia 960 ticket IID thành 576 train, 192 validation, 192 test. Lấy 20% test trước, rồi 25% của 80% còn lại làm validation: 0.25×0.8=0.2 tổng. Như vậy train còn 60%.

## Tại sao stratify theo nhãn

Khi lớp dương ít hơn, một lần chia ngẫu nhiên nhỏ có thể làm tỷ lệ lớp lệch mạnh. Stratify cố giữ tỷ lệ nhãn gần nhau giữa các tập. Nó không tự giải quyết dữ liệu trùng, cùng khách hàng hoặc thông tin tương lai.

`random_state` làm phép chia có thể lặp lại trong bối cảnh dữ liệu/môi trường đã giữ. Seed không làm model đúng hơn hoặc tạo bảo đảm kết quả tốt; nó giúp kiểm chứng sự khác biệt do thay đổi cấu hình.

## Giữ các ID để kiểm tra

Lưu danh sách ticket_id cho từng tập. Kiểm tra giao các ID rỗng và tổng số hàng không mất/nhân đôi. Khi xem lỗi, truy ngược được lỗi thuộc mẫu nào và tập nào thay vì chỉ có một score cuối.

Một mẫu đã dùng để chỉnh ngưỡng không còn là mẫu test độc lập. Vì vậy project chọn họ model bằng CV train, chọn ngưỡng bằng validation và không refit sau khi đọc test.

## Luồng áp dụng

Xác định đơn vị độc lập và mục tiêu phục vụ trước; chọn cách chia phù hợp; lưu manifest; fit chỉ trên vai trò được phép. Các tỷ lệ 60/20/20 ở đây đủ để thực hành, không phải tỷ lệ bắt buộc cho mọi kích thước hoặc bài toán.

## Tự làm

**02.04A.** Có 1,000 hàng, tách 20% test rồi 25% phần còn lại làm validation. Kích thước ba tập là bao nhiêu?

**02.04B.** Dùng validation để chọn threshold rồi báo score trên validation như một đánh giá độc lập cuối có đúng không?

[Lời giải: tìm mã 02.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự chia và kiểm tra các tập, giải thích stratify/seed và ghi đúng vai trò của từng tập.

[Mục lục phần](../README.md) · [Bài trước](../../02-data-and-splitting/lessons/03-missing-values-and-encoding.md) · [Bài tiếp](../../02-data-and-splitting/lessons/05-leakage-time-and-groups.md)
