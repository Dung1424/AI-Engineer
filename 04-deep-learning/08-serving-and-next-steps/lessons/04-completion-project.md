# Bài 08.04 — Tự hoàn thành một vòng Deep Learning

## Bài thực hành cuối chặng

Tự viết lại hợp đồng bài toán và sơ đồ hai luồng trước khi mở source. Chạy train từ môi trường của mình, ghi cấu hình/seed/phiên bản. Đọc report và xem ít nhất vài ảnh sai bằng ID, giải thích một giả thuyết có thể kiểm tra từ lỗi đó.

Sau đó xuất ảnh mẫu, dự đoán offline, chạy API và so kết quả. Thử một đầu vào sai kiểu/định dạng và một tình huống model chưa có. Tự tắt server bằng Ctrl+C sau khi thử.

## Một thay đổi nhỏ có chủ đích

Chọn một thay đổi như số kênh hoặc dropout, giải thích vì sao nó có thể giúp. Đọc shape/số tham số và thử trên train/validation. Ghi cả trường hợp không cải thiện; không giữ mỗi lần có số tốt hơn.

Nếu bạn đã dùng test để hướng dẫn thay đổi, ghi rõ đó là quá trình học/phát triển. Muốn một kết luận cuối độc lập, cần giữ/tạo protocol kiểm chứng mới phù hợp, không dùng lại chữ “test chưa xem” cho cùng bộ cũ.

## Mốc hoàn thành

Bạn tự tính neuron/gradient nhỏ, đọc tensor, viết loop, giải thích eval/inference_mode, tính shape CNN, phân biệt pretrained/fine-tune, chọn checkpoint đúng và truy ảnh qua API. Không cần chứng minh mọi định lý hoặc train model khổng lồ để đạt mốc này.

Bài tự viết có checker để hỗ trợ; các câu giải thích vẫn cần tự trả lời. Chạy solutions pass không đánh dấu bạn hoàn thành. Cần khả năng thay một số/điều kiện và giải thích điều gì phải đổi theo.

## Tự làm

**08.04A.** Một thay đổi làm train loss thấp hơn nhưng validation xấu hơn có đủ lý do giữ không?

**08.04B.** Nêu ba điều bạn phải giải thích được ngoài việc chạy lệnh train thành công.

[Lời giải theo mã 08.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự chạy và bảo vệ được một vòng từ dữ liệu tới API trong phạm vi đã nêu.

[Mục lục phần](../README.md) · [Bài trước](../../08-serving-and-next-steps/lessons/03-tests-and-serving-consistency.md) · [Bài tiếp](../../08-serving-and-next-steps/lessons/05-architecture-map-and-next-stage.md)
