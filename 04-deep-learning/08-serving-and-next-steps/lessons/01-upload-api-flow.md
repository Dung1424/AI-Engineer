# Bài 08.01 — Từ upload ảnh tới kết quả API

## Khởi động và request là hai thời điểm

Khi API khởi động, lifespan nạp checkpoint thành PredictionService một lần. Mỗi POST /predict nhận file ảnh qua multipart; không tạo model mới, không đọc lại dataset và không chạy train trong request.

Service giải mã ảnh, gọi cùng prepare_image, thêm trục batch [1,1,32,32], chạy TinyCNN trong eval/inference_mode. Logits qua softmax dim=1, chọn argmax và ánh xạ classes. Response gồm label, predicted_probability, probabilities của 10 lớp và model_version.

## Đọc score đúng nghĩa

Ví dụ label='3', score lớn nhất 0.8 chỉ là ước lượng của model theo phân bố đã học. Chưa kiểm tra calibration hoặc ngoài miền, không hứa mỗi ảnh loại này đúng 80%. Một ảnh mèo vẫn có thể bị ép vào một trong 10 chữ số; API hiện không có lớp “không phải số”.

Muốn hỗ trợ từ chối ảnh lạ, cần dữ liệu, tiêu chí và đánh giá riêng. Không thêm một threshold tùy ý rồi coi đã giải quyết out-of-distribution.

## Áp dụng

Dùng /docs hoặc curl gửi cùng ảnh đã dự đoán offline, so cả score và nhãn. Nếu chênh, kiểm tra bytes ảnh, mode/device, preprocessing, checkpoint và thứ tự lớp trước khi đoán do server.

Đường infer không thay state model. Nếu có nhãn mới từ người dùng, đó là đầu vào cho quy trình thu thập/đánh giá/train lại riêng, không tự học ngay sau mỗi lần upload.

## Tự làm

**08.01A.** Service có cần train lại khi nhận mỗi ảnh mới không?

**08.01B.** Tổng 10 softmax gần 1 có chứng minh ảnh chắc thuộc một chữ số không?

[Lời giải theo mã 08.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được request qua decode, transform, forward, mapping và response.

[Mục lục phần](../README.md) · [Bài trước](../../07-image-project/lessons/05-artifacts-and-reloading.md) · [Bài tiếp](../../08-serving-and-next-steps/lessons/02-input-errors-and-limits.md)
