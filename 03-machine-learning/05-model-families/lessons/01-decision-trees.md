# Bài 05.01 — Cây quyết định: chia dữ liệu bằng những câu hỏi

## Một nhánh là một điều kiện

Một cây có thể hỏi previous_contacts≤1 không, rồi hỏi message_length≤200 ở một nhánh. Mẫu mới đi theo các điều kiện tới lá; lá cho phân bố lớp hoặc giá trị dự đoán đã học. Các điều kiện được chọn từ train, không phải người dùng luôn viết tay từng nhánh.

Với classification, một tiêu chí phổ biến là Gini=1−sum(p_class²). Nút có nửa dương/nửa âm cho 1−0.5²−0.5²=0.5. Nút toàn một lớp có Gini=0.

## Một phép chia có lợi thế nào

Có 8 mẫu, 4 dương/4 âm. Chia thành trái 3 dương/0 âm và phải 1 dương/4 âm. Gini trái=0, phải=1−0.2²−0.8²=0.32. Gini sau chia có trọng số=(3/8)×0+(5/8)×0.32=0.2. Mức giảm 0.3 so nút gốc là một tín hiệu để chọn split.

Thuật toán thử các ngưỡng/đặc trưng theo tiêu chí và giới hạn đã đặt. Với regression, lá có thể dự đoán mean và criterion khác như squared error; không lấy Gini làm mục tiêu mặc định cho mọi cây.

## Cây sâu dễ nhớ cả nhiễu

Một cây không giới hạn có thể tạo lá rất nhỏ để khớp gần mọi nhãn train. max_depth và min_samples_leaf hạn chế cách phân chia, cần được chọn bằng validation/CV. Lá có hai mẫu không cho cùng độ tin cậy như một nhóm lớn chỉ vì cùng tỷ lệ lớp.

Cây dựa vào ngưỡng theo cột thường không cần scale giống KNN hoặc SVM. Nhưng vẫn cần đúng cột, kiểu dữ liệu, missing-value policy và cách chia. Không tự suy ra cây an toàn với mọi dữ liệu chỉ vì nó không cần chuẩn hóa.

## Áp dụng

Đọc một đường từ gốc tới lá để giải thích prediction, rồi so score train/validation khi đổi độ sâu. Một điều kiện cây tìm thấy là quy tắc dự đoán trong dữ liệu, chưa phải chứng minh nhân quả.

## Tự làm

**05.01A.** Tính Gini của nút có 3 dương,1 âm.

**05.01B.** Vì sao tăng max_depth làm train score tốt hơn chưa đủ để chọn cây sâu nhất?

[Lời giải: tìm mã 05.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính một tiêu chí chia nhỏ và theo được một mẫu qua các nhánh đến lá.

[Mục lục phần](../README.md) · [Bài trước](../../04-classification/lessons/05-probability-and-calibration.md) · [Bài tiếp](../../05-model-families/lessons/02-random-forests.md)
