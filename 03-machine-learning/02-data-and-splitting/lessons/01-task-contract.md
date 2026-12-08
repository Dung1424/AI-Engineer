# Bài 02.01 — Định nghĩa bài toán trước khi chọn thuật toán

## Viết một hợp đồng ngắn

Với project ticket, cần dự báo `needs_follow_up` lúc ticket vừa được tạo. Một mẫu là một ticket; lớp dương 1 nghĩa là cần theo dõi, không phải “khách xấu”. Đầu vào là bốn đặc trưng đã biết. Đầu ra ban đầu là điểm xác suất ước lượng, rồi một quy tắc ngưỡng tạo nhãn.

Nhãn phải có định nghĩa có thể kiểm tra: ai ghi, sau bao lâu và thế nào là cần theo dõi? Dữ liệu trong repo giả lập quy trình đó, còn dữ liệu thật cần thống nhất rõ để tránh hai người gắn nhãn khác nhau.

## Chọn mục tiêu đánh giá

Nếu bỏ sót một ticket cần xử lý tốn nhiều hơn việc xem nhầm, cần quan tâm recall và chi phí lỗi. Nếu nhóm xử lý chỉ có ít thời gian, cần cân nhắc precision hoặc số trường hợp có thể xem. Chưa nên lấy accuracy mặc định làm mục tiêu cho mọi tình huống.

Trong capstone, chọn average precision cho CV và F1 trên validation để minh họa một quy trình xác định. Đây là lựa chọn dạy học có ghi rõ, không phải mục tiêu kinh doanh tối ưu sẵn cho một công ty.

## Xác định phạm vi trước khi thu thập

Nói rõ nhóm ticket nào, ngôn ngữ/kênh nào, thời điểm nào sẽ được phục vụ. Nếu chỉ có dữ liệu chat nhưng sau này dự báo cả phone, tập đánh giá phải xét điều đó. Một model không tự có quyền suy rộng ngoài những gì đã được kiểm tra.

## Luồng áp dụng

Viết mẫu, đầu vào, thời điểm, nhãn, hành động và metric trước. Sau đó mới kiểm tra CSV có thể hiện các khái niệm đó không. Một thay đổi định nghĩa nhãn có thể cần thu/gắn nhãn lại; chỉ đổi thuật toán không sửa được một mục tiêu mơ hồ.

Project có model card ghi nhiệm vụ, cách chọn, kết quả và giới hạn. Nó giúp người dùng sau này hiểu con số được tạo cho việc gì.

## Tự làm

**02.01A.** Nếu nhãn thay từ cần follow-up trong một ngày sang trong một tháng, có còn cùng bài toán như cũ không?

**02.01B.** Vì sao cần ghi lớp dương 1 có nghĩa gì trước khi nói recall?

[Lời giải: tìm mã 02.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Viết được hợp đồng bài toán gồm mẫu, thời điểm, đầu vào, nhãn, hành động và tiêu chí đánh giá.

[Mục lục phần](../README.md) · [Bài trước](../../01-foundations/lessons/05-first-model.md) · [Bài tiếp](../../02-data-and-splitting/lessons/02-exploring-and-validating.md)
