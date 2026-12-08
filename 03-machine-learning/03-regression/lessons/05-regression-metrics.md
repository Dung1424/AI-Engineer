# Bài 03.05 — MAE, RMSE, R² và đọc kết quả theo đơn vị

## Tính từ các sai số nhỏ

Giá trị thật [3,5,7], dự đoán [2,5,9] cho errors=[−1,0,2]. MAE=(1+0+2)/3=1. MSE=(1+0+4)/3=5/3, RMSE=√(5/3)≈1.291. MAE/RMSE cùng đơn vị y; MSE là đơn vị bình phương.

RMSE nhạy hơn với lỗi lớn so với MAE, nhưng không có nghĩa luôn là lựa chọn tốt hơn. Nhu cầu tính chi phí thiếu/dư, nhóm lớn/nhỏ hoặc cực trị cần metric phù hợp hơn một số chung.

![Nửa phải là ba giá trị thật và dự đoán dùng để tính sai số](../../figures/regression-and-errors.png)

Ở nửa phải hình, ba đoạn dọc có độ dài 1,0,2 suất. MAE lấy trung bình những độ dài đó; MSE bình phương chúng trước khi lấy trung bình. Nửa trái là ví dụ fit riêng của bài 01.05.

## R² so với một mốc tham chiếu

R²=1−SSE/SST, với SST là tổng bình phương lệch của y quanh mean của chính bộ đang chấm. Trong ví dụ, SSE=5, mean_y=5, SST=8, R²=0.375. 1 là khớp hoàn toàn; R² có thể âm khi SSE lớn hơn SST.

Định nghĩa mốc trong công thức R² không phải hướng dẫn lấy mean y_test làm dự báo baseline được dùng trong sản phẩm. Baseline học từ train và công thức metric là hai khái niệm cần phân biệt. R² cũng không phải “độ chính xác 37.5%”.

Nếu y thật trong tập chấm đều bằng nhau thì SST=0; công thức cần quy ước xử lý trường hợp đặc biệt. Khi gặp tập hằng hoặc quá ít mẫu, đọc cấu hình metric và xem thêm lỗi theo đơn vị thay vì diễn giải R² như tình huống thông thường.

## Không gộp score mà quên dữ liệu

Một model MAE=5 suất trên ca nhỏ 10 suất có ý nghĩa khác ca 1,000 suất. Xem thêm lỗi theo nhóm và quy mô. MAPE gặp vấn đề khi y bằng hoặc gần 0; không lấy nó mặc định cho mọi dữ liệu đếm.

## Luồng đánh giá

Fit baseline và model trên train, chọn bằng validation/CV, chốt rồi chấm test trên cùng các hàng và cùng metric. Báo kích thước tập, đơn vị, seed/cách chia, cùng bảng lỗi để người khác kiểm chứng. Một con số nhỏ trên CSV tự tạo chưa cho biết chất lượng ngoài thực tế.

## Tự làm

**03.05A.** Với thật [2,4], dự đoán [2,6], tính MAE, MSE, RMSE.

**03.05B.** R² âm có nhất thiết là lỗi code không?

[Lời giải: tìm mã 03.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính các metric hồi quy và diễn giải đúng đơn vị, mốc tham chiếu cùng giới hạn.

[Mục lục phần](../README.md) · [Bài trước](../../03-regression/lessons/04-regularization.md) · [Bài tiếp](../../04-classification/lessons/01-logistic-regression.md)
