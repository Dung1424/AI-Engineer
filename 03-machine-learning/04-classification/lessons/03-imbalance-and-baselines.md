# Bài 04.03 — Mất cân bằng lớp và baseline phân loại

## Accuracy đẹp có thể đi cùng bỏ sót toàn bộ lớp cần tìm

Có 100 ticket, chỉ 5 cần theo dõi. Luôn dự đoán 0 cho accuracy=95%, nhưng recall lớp 1 bằng 0. Đây là lý do phải biết tỷ lệ lớp và so với baseline trước khi mừng một score.

DummyClassifier(strategy='most_frequent') học nhãn phổ biến từ train. Strategy='prior' trả điểm theo tỷ lệ lớp train. Điểm xác suất hằng có average precision bằng tỷ lệ dương trên bộ chấm trong bối cảnh nhị phân này, dù nó không biết xếp hạng mẫu nào cần hơn.

## So cùng điều kiện

Fit baseline và model trên cùng train, chấm trên cùng tập. Nếu model có threshold được chọn trên validation, cần ghi cách xử lý threshold của baseline để không so một bên đã tune với bên yếu cố ý. Capstone chọn ngưỡng riêng cho baseline prior bằng cùng validation và báo AP để so ranking không phụ thuộc một ngưỡng.

## Có thể xử lý mất cân bằng thế nào

Bắt đầu bằng metric phù hợp và threshold. Class_weight thay mức coi trọng lỗi các lớp trong fit; nó không đổi tỷ lệ thật của thế giới. Nếu dùng over/under-sampling, chỉ làm trong dữ liệu train của từng fold, không nhân bản rồi chia để mẫu tương tự lọt sang validation/test.

Sampling cũng không tạo thêm thông tin độc lập chỉ vì số hàng tăng. Cần kiểm tra chất lượng nhãn và số ví dụ đa dạng của lớp hiếm.

## Áp dụng

Báo số lượng mỗi lớp ở từng tập, confusion matrix và metric cho lớp quan tâm. Theo dõi khác biệt giữa nhóm/kênh. Không có một tỷ lệ lớp “cân bằng chuẩn” bắt buộc phải ép mọi dự án về 50/50; cách thu và đánh giá cần phản ánh mục tiêu phục vụ.

## Tự làm

**04.03A.** Có 1,000 mẫu, 20 dương. Luôn đoán âm có accuracy và recall dương bao nhiêu?

**04.03B.** Vì sao nhân bản lớp hiếm trước khi chia train/test có thể làm score lạc quan?

[Lời giải: tìm mã 04.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phát hiện được accuracy gây hiểu nhầm, dựng baseline và đặt việc xử lý lớp hiếm đúng trong train/fold.

[Mục lục phần](../README.md) · [Bài trước](../../04-classification/lessons/02-confusion-matrix.md) · [Bài tiếp](../../04-classification/lessons/04-thresholds-and-ranking.md)
