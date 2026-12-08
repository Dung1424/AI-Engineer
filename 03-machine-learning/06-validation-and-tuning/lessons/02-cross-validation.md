# Bài 06.02 — Cross-validation và pipeline trong từng fold

## Không phụ thuộc một lần giữ lại

Với k-fold CV, chia phần dữ liệu được phép chọn model thành k fold. Mỗi lượt dùng một fold để chấm, các fold còn lại để fit. Tổng hợp k score để xem hiệu quả và dao động theo các phần giữ lại khác nhau.

Ví dụ 12 mẫu, k=3: mỗi lượt train 8, chấm 4. Sau ba lượt mỗi mẫu từng nằm ở phần chấm một lần trong cách chia k-fold cơ bản. Điều đó không biến ba score thành ba thí nghiệm hoàn toàn độc lập vì các tập train chồng nhau.

## Fit toàn bộ pipeline theo fold

Median, scaler, one-hot, feature selection và estimator cần được fit theo phần train của từng fold. Nếu fit scaler trên tất cả 12 trước rồi chỉ CV classifier, phần giữ lại đã ảnh hưởng tới biến đổi.

Gửi cả Pipeline vào cross_validate/GridSearchCV. Thư viện clone và fit các bước cho từng lượt. Pipeline không sửa được cột chứa nhãn/tương lai hoặc cách chia sai nhóm, nên vẫn cần thiết kế từ phần 02.

## Chọn kiểu CV

StratifiedKFold cố giữ tỷ lệ lớp theo fold trong classification. Với nhóm, xem GroupKFold hoặc cách chia phù hợp; với thời gian, TimeSeriesSplit hoặc thiết kế theo khoảng thời gian. Không shuffle mọi dữ liệu chỉ vì một ví dụ IID có dùng.

Capstone dùng 4-fold stratified CV trên 576 train giả lập, không dùng 192 test để tạo fold. Validation riêng dùng cho chọn threshold sau khi model family/siêu tham số đã được chọn từ CV train.

## Áp dụng

Báo metric, cách chia, số fold và các score thay vì một mean đơn độc. Khi dữ liệu rất ít hoặc lớp hiếm quá ít cho số fold, cần đổi thiết kế/số fold; không xem lỗi chia là lý do tự nhân bản toàn dữ liệu trước khi chia.

## Tự làm

**06.02A.** Có 20 mẫu và 5-fold cơ bản. Mỗi lượt fit/chấm bao nhiêu mẫu?

**06.02B.** Fit StandardScaler trên toàn bộ train pool rồi CV classifier có giữ hoàn toàn fold chấm riêng không?

[Lời giải: tìm mã 06.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Mô tả được một lượt CV và đặt mọi bước học dữ liệu vào đúng phía của từng fold.

[Mục lục phần](../README.md) · [Bài trước](../../06-validation-and-tuning/lessons/01-underfit-and-overfit.md) · [Bài tiếp](../../06-validation-and-tuning/lessons/03-hyperparameter-search.md)
