# Bài 07.01 — Project chữ số: định nghĩa đúng việc model làm

## Một ảnh, một chữ số đã cắt sẵn

Mẫu là ảnh xám của một chữ số 0–9 trong sklearn digits. Có 1,797 ảnh gốc 8×8, pixel 0–16. Nhãn là chữ số của ảnh. Đầu ra là 10 logits rồi score/nhãn khi phục vụ, không phải một câu mô tả nội dung ảnh.

Dataset có sẵn sau khi cài sklearn nên luồng chính không cần tải thêm ảnh. Đây là ảnh chữ số quan sát thật từ một bộ dữ liệu nhỏ, khác CSV giả lập của chặng 3. Nhưng nguồn nhỏ không đại diện toàn bộ ảnh điện thoại, chữ viết tay mới hoặc trang giấy nhiều số.

## Giao ước đánh giá

Code chia stratified seed 42 thành 1,077 train, 360 validation, 360 test. Ảnh qua preprocessing xác định, không fit mean/std từ các tập. Không lấy biến thể gần giống của test thêm vào train. Split hiện tại theo ảnh, chưa chứng minh đánh giá độc lập theo người viết.

CNN từ đầu chạy tối đa số epoch đã khai báo, giữ checkpoint có validation loss nhỏ nhất. Baseline đoán lớp phổ biến và logistic regression với scaler chỉ học trên train; cấu hình baseline tuyến tính cố định trước. Sau khi chốt mới xem test của các phương án đã khai báo, không quay lại chọn CNN vì nhìn test đẹp hơn.

## Áp dụng

Viết lại hợp đồng này bằng lời của bạn trước khi chạy lệnh. Nếu mục tiêu là đọc số từ ảnh hóa đơn, hợp đồng hiện tại chưa đủ: còn định vị vùng, nhiều ký tự, thứ tự đọc và dữ liệu đánh giá tương ứng.

Tên nhãn, nguồn dữ liệu, shape, thời điểm lựa chọn và giới hạn đầu vào phải có trong README/model card, không chỉ ở trí nhớ người train.

## Tự làm

**07.01A.** Project này có tự tìm nhiều chữ số trong một tờ giấy không?

**07.01B.** Dataset này là ảnh thật nhưng nhỏ; có thể coi test score là bảo đảm cho mọi ảnh chụp điện thoại không?

[Lời giải theo mã 07.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nêu đúng đầu vào, nhãn, cách chia, baseline và giới hạn project.

[Mục lục phần](../README.md) · [Bài trước](../../06-transfer-learning/lessons/05-design-a-transfer-experiment.md) · [Bài tiếp](../../07-image-project/lessons/02-project-layers.md)
