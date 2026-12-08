# Bài 07.04 — Đọc loss, confusion matrix và từng ảnh sai

## Bắt đầu từ điều kiện thí nghiệm

Trong report.json, xem sizes, seed, device, phiên bản, dataset hash và selected_epoch trước score. history.json cho từng epoch; split_manifest cho biết ID ảnh thuộc tập nào. Nếu hai report dùng split khác nhau, số accuracy không còn là phép so cùng điều kiện đơn giản.

Project báo accuracy và macro F1, confusion matrix 10×10 cùng precision/recall/F1/support từng lớp. Một ô hàng 8 cột 3 là số ảnh thật 8 bị đoán thành 3. Tổng mọi ô phải bằng số mẫu test; tổng đường chéo là số dự đoán đúng.

## Đừng chỉ giữ vài số đẹp

errors.csv ghi sample_id, nhãn thật, nhãn dự đoán và score lớn nhất. Lấy vài ID, xem ảnh gốc và tensor sau preprocessing để đặt giả thuyết: nét quá mờ, hai lớp giống nhau, ảnh lệch hoặc thiếu dữ liệu tương ứng. Score cao nhưng sai là lý do xem calibration/ngoài miền, không tự chứng minh nhãn dataset chắc sai.

Baseline logistic dùng 64 pixel với scaler train-only là mốc so có ý nghĩa. CNN hơn kém một vài ảnh trong bộ test nhỏ chưa chứng minh kiến trúc thắng mọi tình huống. Cân nhắc cả chất lượng, tài nguyên và độ phức tạp.

## Sau khi đọc lỗi

Nếu dùng lỗi test để chọn thay đổi, bạn đã đưa test vào quá trình phát triển. Có thể dùng nó để học, nhưng khi công bố đánh giá độc lập mới cần một tập/protocol phù hợp chưa dùng để chọn. Ghi trung thực điều đã làm.

## Tự làm

**07.04A.** Ô confusion matrix hàng 8 cột 3 có ý nghĩa gì?

**07.04B.** CNN đúng thêm một ảnh test có đủ kết luận mọi CNN đều tốt hơn logistic không?

[Lời giải theo mã 07.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Truy được score về ảnh và đề xuất cải thiện từ bằng chứng lỗi.

[Mục lục phần](../README.md) · [Bài trước](../../07-image-project/lessons/03-run-training.md) · [Bài tiếp](../../07-image-project/lessons/05-artifacts-and-reloading.md)
