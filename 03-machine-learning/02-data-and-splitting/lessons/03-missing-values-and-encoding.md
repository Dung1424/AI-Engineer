# Bài 02.03 — Điền thiếu, mã hóa nhóm và chuẩn hóa trong pipeline

## Model nhận số nhưng dữ liệu có nhiều kiểu

Giả sử cột số dài thông điệp train là [100,200,thiếu,300]. Median từ ba giá trị có mặt là 200, nên điền thiếu thành 200. Dùng median của test để điền sẽ làm quy tắc phụ thuộc tập giữ riêng.

Project dùng median cho số và nhóm phổ biến nhất cho categorical. Đây là lựa chọn minh họa; nếu việc thiếu mang thông tin, có thể cần cờ thiếu hoặc quy tắc khác. Không có một cách điền tốt cho mọi nguồn dữ liệu.

## Nhóm không có thứ tự

Kênh email/chat/phone không tự có quan hệ email<chat<phone. Mã hóa 0,1,2 rồi dùng khoảng cách có thể tạo thứ tự giả. One-hot tạo mỗi nhóm một cột: với thứ tự chat,email,phone, email thành [0,1,0]. Thứ tự cột thực tế được encoder lưu sau fit.

`handle_unknown='ignore'` cho phép encoder gặp nhóm chưa biết mà không lỗi; nhóm đó thành các cột one-hot đều 0 trong phần tương ứng. Điều đó không bảo đảm model hiểu nhóm mới. API của project vẫn giới hạn mã nhóm theo hợp đồng; khi mở rộng nhóm thật cần cập nhật và đánh giá.

## Chuẩn hóa số

Sau imputer, StandardScaler học mean/std của cột số để đưa về thang phù hợp cho logistic regression. Cây thường ít cần scale, nhưng vẫn cần xử lý đầu vào hợp lệ. Project giữ cùng preprocessor trong phép so sánh cho rõ luồng, không khẳng định đây là pipeline tối ưu cho mọi cây.

Ví dụ train sau điền có [100,200,200,300], mean=200, variance=(10000+0+0+10000)/4=5000, std≈70.71 theo quy ước StandardScaler. Giá trị 300 đổi thành (300−200)/70.71≈1.414. Khi request mới là 400, dùng **cùng** mean/std nên được khoảng 2.828; không tính lại thống kê trên riêng số 400. Cột hằng có cách xử lý riêng trong thư viện, tránh chia cho 0.

## Luồng áp dụng

ColumnTransformer chọn nhóm cột số và nhóm categorical; mỗi nhóm có pipeline riêng. Ghép đầu ra số với one-hot rồi đưa vào estimator. Fit cả pipeline trong mỗi fold CV để từng imputer/scaler/encoder chỉ nhìn phần train của fold.

Khi predict, chỉ áp quy tắc đã lưu, không học lại nhóm hoặc thống kê từ request mới.

## Tự làm

**02.03A.** Train [1,3,thiếu,9] có median nào để điền? Vì sao không tính lại median từ một request mới?

**02.03B.** Vì sao mã nhóm [0,1,2] có thể không phù hợp KNN cho email/chat/phone?

[Lời giải: tìm mã 02.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải thích từng bước xử lý của pipeline và chỉ rõ bước nào học thống kê từ dữ liệu.

[Mục lục phần](../README.md) · [Bài trước](../../02-data-and-splitting/lessons/02-exploring-and-validating.md) · [Bài tiếp](../../02-data-and-splitting/lessons/04-train-validation-test.md)
