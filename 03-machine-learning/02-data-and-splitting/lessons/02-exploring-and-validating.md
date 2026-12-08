# Bài 02.02 — Khảo sát CSV và kiểm tra giao ước dữ liệu

## Bắt đầu từ kích thước và vài dòng

Đọc `tickets.csv`, xem số hàng, tên cột, kiểu dữ liệu, số giá trị thiếu và số phần tử mỗi nhãn. Quan sát vài dòng giúp phát hiện một cột bị đọc thành chuỗi hoặc đơn vị không đúng. Một con số tổng hợp chưa thay thế đọc mẫu dữ liệu.

Mã ticket cần có và duy nhất. Hai dòng cùng mã có thể là duplicate, hoặc cùng ticket được chụp ở hai thời điểm. Cách giải quyết phải theo ý nghĩa mẫu, không tự xóa mọi dòng trông giống nhau.

## Thiếu khác sai

`message_length` để trống là chưa biết độ dài; giá trị −5 là không hợp lệ với giao ước độ dài. Chuỗi `abc` không chuyển được thành số. `needs_follow_up` thiếu không thể được điền như một đặc trưng thiếu để giả vờ đã có nhãn thật.

Trong loader, kiểm tra đúng tên cột, miền nhãn 0/1, ID, miền số và tập nhóm hợp lệ. Sau đó pipeline mới xử lý các giá trị thiếu được cho phép. Kiểm tra schema diễn ra trước train và API cũng có giao ước đầu vào riêng.

## Không fit thống kê từ tập giữ riêng

Đếm schema/kiểm tra tính hợp lệ không giống fit một phép biến đổi. Median để điền thiếu, mean/std để scale hoặc quy tắc chọn đặc trưng phải được học từ train và trong từng fold CV tương ứng. Nếu dùng toàn bộ dữ liệu để chọn bước xử lý theo score, bạn đã dùng thông tin đánh giá vào lựa chọn.

## Luồng áp dụng

Giữ file nguồn, kiểm tra, chia vai trò dữ liệu, khảo sát train và ghi các quyết định. Không âm thầm đổi giá trị sai thành 0 chỉ để code chạy: 0 có thể mang nghĩa thật và model sẽ học sự thay đổi đó.

Trong project, loader trả một DataFrame có tên cột; báo lỗi rõ khi giao ước không hợp lệ. Người học thử sửa một bản CSV tạm để thấy lỗi mà không phá bản dữ liệu mẫu đã có.

## Tự làm

**02.02A.** Có nên điền nhãn thiếu bằng lớp phổ biến để giữ mọi hàng train không?

**02.02B.** Hai dòng cùng ticket_id nhưng thời điểm khác nhau có nhất thiết là duplicate phải xóa không?

[Lời giải: tìm mã 02.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc được cấu trúc CSV, phân biệt thiếu/sai và xác định những kiểm tra cần làm trước khi fit.

[Mục lục phần](../README.md) · [Bài trước](../../02-data-and-splitting/lessons/01-task-contract.md) · [Bài tiếp](../../02-data-and-splitting/lessons/03-missing-values-and-encoding.md)
