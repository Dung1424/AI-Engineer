# Bài 04.02 — Confusion matrix, precision, recall và F1

## Bốn kiểu kết quả

Lớp dương là ticket cần theo dõi. TP: thật cần và dự báo cần. FP: thật không cần nhưng dự báo cần. FN: thật cần nhưng bỏ sót. TN: thật không cần và dự báo không cần. Ghi lớp dương trước để các tên này có ý nghĩa.

Ví dụ 100 mẫu cho TP=40,FP=10,FN=20,TN=30. Matrix theo thứ tự hàng nhãn thật [0,1], cột dự đoán [0,1] là [[30,10],[20,40]]. Một bảng không ghi thứ tự hàng/cột rất dễ bị đọc ngược.

## Ba câu hỏi khác nhau

Accuracy=(TP+TN)/100=0.7. Precision=TP/(TP+FP)=40/50=0.8: trong các cảnh báo, đúng bao nhiêu. Recall=TP/(TP+FN)=40/60≈0.667: trong những ca thật sự cần, tìm được bao nhiêu.

F1=2TP/(2TP+FP+FN)=80/110≈0.727. Nó cân bằng precision/recall theo một trung bình điều hòa, không trực tiếp biểu diễn mọi chi phí vận hành. Nếu một chi phí bỏ sót đặc biệt cao, cần tiêu chí khác phù hợp.

## Khi mẫu số bằng 0

Không dự đoán mẫu nào dương thì precision không xác định theo công thức chia. Các ví dụ code dùng zero_division=0 để báo số 0 có chủ đích; cần ghi quy ước, không diễn giải như có đủ bằng chứng về chất lượng nhóm cảnh báo.

Một lớp có thể không xuất hiện trong một lát cắt nhỏ. Khi báo metric theo nhóm, kèm số lượng và số dương thật để người đọc biết giới hạn.

## Áp dụng

Chạy cùng bộ mẫu qua model, tạo nhãn theo ngưỡng đã chốt, tính bốn ô rồi metric. Dùng các ô để thấy lỗi nào cần giảm: thêm người xử lý FP có thể gây quá tải, còn FN bỏ lỡ ticket. Chỉ một score F1 không thay được phân tích này.

## Tự làm

**04.02A.** TP=8,FP=2,FN=4,TN=6. Tính precision, recall và accuracy.

**04.02B.** Matrix [[6,2],[4,8]] theo giao ước hàng thật/cột đoán, thứ tự [0,1], có FN ở đâu?

[Lời giải: tìm mã 04.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự dựng được confusion matrix, tính metric và chọn câu hỏi phù hợp lỗi sản phẩm quan tâm.

[Mục lục phần](../README.md) · [Bài trước](../../04-classification/lessons/01-logistic-regression.md) · [Bài tiếp](../../04-classification/lessons/03-imbalance-and-baselines.md)
