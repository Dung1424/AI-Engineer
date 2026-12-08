# Hai bộ dữ liệu tự tạo để học

Không có dữ liệu khách hàng thật. `build_datasets.py` sinh CSV bằng seed cố định và các giả định bên dưới; train chỉ đọc file, không tự tái sinh. Giữ file để kiểm chứng; dùng bản sao khi thử sửa đầu vào lỗi.

## meals.csv — hồi quy

240 ca độc lập giả lập, ID không phải lịch thật. `reservations` là số bàn đã đặt và `delivery_orders` là số đơn giao đã biết trước ca; `meal_count` là số suất thực tế sau ca. Bộ sinh dùng khoảng 5+2*reservations+delivery_orders cộng nhiễu Gaussian, làm tròn và không âm. Quan hệ do tác giả định nghĩa, không phải phát hiện trên nhà hàng thật.

Lab chia ngẫu nhiên 60/20/20 để hiểu quy trình IID. Nếu dữ liệu thật có thời gian hoặc nhóm liên quan, cần cách chia phù hợp. Bảng nhỏ cho phép model học nhanh trên CPU.

## tickets.csv — phân loại nhị phân

| Cột | Ý nghĩa/miền | Có khi nào |
| --- | --- | --- |
| ticket_id | Mã duy nhất để truy vết, không là feature. | Khi tạo ticket. |
| message_length | Số ký tự minh họa, số nguyên 1–10000 hoặc thiếu. | Từ thông điệp ban đầu. |
| previous_contacts | Số lần liên hệ trước, nguyên 0–20 hoặc thiếu theo giao ước. | Lịch sử trước lúc tạo ticket. |
| channel | email/chat/phone hoặc thiếu. | Khi tạo ticket. |
| customer_tier | standard/premium hoặc thiếu. | Thông tin có trước. |
| needs_follow_up | Nhãn 0/1 theo kết quả giả lập sau đó. | Sau thời điểm dự đoán. |

960 mẫu, sinh độc lập theo cùng quy trình. Xác suất nhãn được tạo từ một công thức logistic của đặc trưng đầy đủ, rồi lấy mẫu Bernoulli. Một số đầu vào bị che ngẫu nhiên thành thiếu sau khi sinh nhãn để luyện imputation. Không có hàm deterministic từ mọi cột quan sát sang nhãn, nên vẫn có lỗi ngay cả khi code đúng.

Bộ sinh không mô tả hành vi khách hàng thật, nguyên nhân hoặc chính sách chăm sóc phù hợp. Dùng các nhóm chỉ để học dữ liệu trộn kiểu; metric trên bộ này không chứng minh hiệu quả trên khách hàng hay mọi nhóm ngoài thực tế. Cách chia được lưu ở split_manifest.csv khi train; class label không đưa vào request API.
