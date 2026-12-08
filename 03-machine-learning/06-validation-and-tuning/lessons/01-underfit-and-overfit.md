# Bài 06.01 — Underfit, overfit và khoảng cách train/validation

## Hai cách một model có thể chưa phù hợp

Underfit là model/quy trình chưa nắm được cấu trúc hữu ích, thường thể hiện cả train và validation chưa tốt theo metric phù hợp. Overfit là khớp những chi tiết của train không giúp tốt trên dữ liệu mới; có thể thấy train rất tốt nhưng validation yếu hơn đáng kể.

Đây là cách chẩn đoán cần dữ liệu, không chỉ một nhãn gắn cho tên thuật toán. Một model đơn giản vẫn có thể overfit nếu dữ liệu ít hoặc đặc trưng được chọn theo nhãn; một model phức tạp có thể phù hợp khi đủ tín hiệu và regularization.

## Một bảng nhỏ để đọc

Giả sử cùng một split cho ba cây: depth=1 có train F1=0.55,val=0.53; depth=4 có 0.78,0.72; không giới hạn có 1.00,0.60. Cây cuối khớp train nhất nhưng không phải lựa chọn tốt nhất theo validation F1 của lần thử này.

Score có dao động do mẫu/cách chia, nên không suy ra một độ sâu phổ quát từ bảng. Kiểm tra thêm CV, độ ổn định và số lượng mẫu trước khi kết luận.

## Bias và variance như trực giác

Một quy tắc quá cứng có thể bỏ qua quan hệ thật; đó là trực giác về bias mô hình. Một quy tắc thay đổi mạnh theo mẫu train có variance cao theo nghĩa bất ổn giữa các lần lấy mẫu. Trade-off này giúp đặt câu hỏi, nhưng không thay kiểm tra bằng metric và dữ liệu cụ thể.

## Luồng áp dụng

Bắt đầu baseline, đọc train/validation cùng metric, thay một yếu tố hợp lý như độ sâu hoặc regularization, rồi đo lại theo quy trình đã xác định. Nếu cả hai yếu, xem lại đặc trưng/nhãn/mục tiêu chứ không chỉ giảm regularization. Nếu gap lớn, xem độ phức tạp, dữ liệu và cách chia.

Learning curves theo kích thước train có thể giúp biết thêm dữ liệu có vẻ còn ích không. Chúng là bằng chứng chẩn đoán trong bối cảnh đó, không phải bảo đảm thu thêm dữ liệu sẽ luôn cải thiện.

## Tự làm

**06.01A.** Trong bảng trên, cây nào được chọn nếu chỉ tối đa validation F1 trong ba phương án?

**06.01B.** Train và validation cùng yếu có đủ để kết luận chắc chắn thiếu dữ liệu không?

[Lời giải: tìm mã 06.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc được train/validation để đặt giả thuyết về underfit/overfit mà không xem đó là kết luận tự động.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/06-naive-bayes.md) · [Bài tiếp](../../06-validation-and-tuning/lessons/02-cross-validation.md)
