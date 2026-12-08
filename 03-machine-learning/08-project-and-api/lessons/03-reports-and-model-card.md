# Bài 08.03 — Đọc report, lỗi và model card như một người kiểm chứng

## Những file cần mở

`report.json` ghi phiên bản, cấu hình, CV, lưới threshold, metric train/validation/test/baseline, tỷ lệ lớp và SHA256 CSV. `split_manifest.csv` cho biết mỗi ticket thuộc tập nào. `errors.csv` ghi các dự đoán test sai; `slice_metrics.csv` chia theo channel. Hai PNG vẽ validation theo threshold và confusion matrix test.

`model_card.md` nói nhiệm vụ, thời điểm dự đoán, cách chọn model/ngưỡng và giới hạn dữ liệu. Nó không thay báo cáo số; nó giúp đọc số đúng bối cảnh.

## Đọc theo một trình tự

Trước hết kiểm tra dataset/cách chia có đúng ý định. Xem baseline trước score model. Đọc metric chính cùng confusion matrix và threshold. Sau đó xem các nhóm nhỏ, số lỗi và vài hàng tự tin sai. Nếu chỉ mở một số accuracy, bạn có thể bỏ qua việc model không tìm được lớp cần quan tâm.

## Kết quả đối chiếu không phải mục tiêu phải khớp bằng mọi giá

Trong môi trường kiểm chứng của bài, model được chọn là logistic regression, threshold khoảng 0.4, test AP khoảng 0.834 và F1 khoảng 0.701. Con số có thể lệch theo bộ phiên bản hoặc thay đổi dữ liệu; xem thông tin môi trường và hợp đồng thí nghiệm trước khi kết luận code sai.

Không sửa dữ liệu hoặc chọn seed nhiều lần để khớp số này rồi báo đó là kết quả độc lập. Mục tiêu là hiểu cách tạo và kiểm tra kết quả, không đạt một score trưng bày.

## Bài thực hành phân tích

Đọc ít nhất 10 lỗi nếu có đủ. Với từng lỗi, ghi ID, nhãn thật, dự đoán, điều quan sát được và một giả thuyết cần kiểm tra. Phân biệt “mẫu này thiếu message_length” là quan sát với “thiếu dữ liệu gây ra lỗi này” là giả thuyết cần bằng chứng.

Sau khi test đã ảnh hưởng quyết định sửa, ghi nhận đó là vòng phát triển mới. Không tiếp tục chỉnh và báo cùng một test như thể chưa từng xem kết quả.

## Tự làm

**08.03A.** File nào giúp kiểm tra một ticket có nằm trong hai tập cùng lúc không?

**08.03B.** AP≈0.834 trong bài có phải cam kết hệ thống trên ticket thật đạt tương tự không?

[Lời giải: tìm mã 08.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Dùng báo cáo để truy lại dataset, lựa chọn, metric và lỗi, không chỉ đọc score cuối.

[Mục lục phần](../README.md) · [Bài trước](../../08-project-and-api/lessons/02-training-command.md) · [Bài tiếp](../../08-project-and-api/lessons/04-artifacts-and-reproducibility.md)
