# Bài 01.02 — Mẫu, đặc trưng, nhãn và thời điểm quan sát

## Một hàng có ý nghĩa gì

Trong bài suất ăn, một hàng là một ca phục vụ. `reservations` và `delivery_orders` là đặc trưng đầu vào; `meal_count` là mục tiêu. `sample_id` là mã để truy vết, không mặc định là đặc trưng tốt cho model.

Trong bài ticket, một hàng là một ticket. `message_length`, `previous_contacts`, `channel`, `customer_tier` được biết khi tạo ticket. `needs_follow_up` là kết quả sau đó: 1 nếu cần theo dõi, 0 nếu không. Các tên này là giao ước của dữ liệu giả lập trong chặng, không phải nhãn lấy từ khách hàng thật.

## X và y giữ vai trò khác nhau

X là bảng đặc trưng: n hàng mẫu, d cột đầu vào. y là dãy kết quả tương ứng, có n phần tử. Ví dụ ba ca và hai đặc trưng cho X shape (3,2), y shape (3,). Thứ tự hàng trong X và y phải khớp.

Khi fit cần cả X và y. Khi predict chỉ cần X mới vì y chưa biết. Không đưa y vào X để giúp model “dễ học”; đó là đưa đáp án vào đề bài.

## Cột hợp lệ về kiểu chưa chắc hợp lệ về thời gian

Nếu dự đoán nhu cầu ngay trước giờ mở cửa, `actual_revenue_after_service` chưa tồn tại. Dùng nó trong train có thể tạo score đẹp nhưng không thể phục vụ đúng lúc cần dự đoán. Tương tự, số lần nhân viên đã follow-up sau khi xử lý ticket là thông tin tương lai với mục tiêu của project.

Hỏi cho từng cột: nó được tạo khi nào, có thể đọc được trong request thật không, có gián tiếp chứa nhãn không? Đây là một phần thiết kế bài toán, không phải việc thư viện tự kiểm tra hộ.

## Luồng thực hành

Mở CSV, đọc tên cột và vài hàng, viết ý nghĩa/đơn vị/thời điểm của mỗi cột. Tách danh sách FEATURES và TARGET bằng tên, không lấy “mọi cột trừ cột cuối” một cách mù quáng. Trong project, danh sách này nằm ở `config.py` và được dùng lại khi phục vụ API.

## Tự làm

**01.02A.** Có 120 ticket, mỗi ticket 4 đặc trưng. X và y cho một mục tiêu nhị phân có shape nào?

**01.02B.** Cột số lần khách đã được gọi lại sau khi đóng ticket có nên dùng để dự đoán ngay lúc tạo ticket không?

[Lời giải: tìm mã 01.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tách đúng đơn vị một mẫu, FEATURES/TARGET/ID và kiểm tra tính sẵn có của từng đầu vào.

[Mục lục phần](../README.md) · [Bài trước](../../01-foundations/lessons/01-what-learning-means.md) · [Bài tiếp](../../01-foundations/lessons/03-types-of-learning.md)
