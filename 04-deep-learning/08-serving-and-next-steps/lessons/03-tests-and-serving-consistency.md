# Bài 08.03 — Test để biết các lớp nối đúng với nhau

## Những kiểm tra có ý nghĩa

Tập chia phải rời nhau và phủ đúng ID. Ảnh PNG xuất từ dataset qua API phải tạo cùng tensor với dataset. evaluate không đổi weights/buffers. train step phải đổi tham số. Quy tắc chọn checkpoint phải khôi phục đúng epoch validation tốt nhất, không giữ tham chiếu bị thay sau đó.

Artifact sai classes/preprocessing/version phải bị phát hiện. API phải trả cùng kết quả với service offline trên cùng bytes, không thay file model sau nhiều request, và trả đúng lỗi khi dữ liệu không hợp lệ.

## Không chỉ kiểm tra một score đẹp

Test đường học có thể dùng mô hình nhỏ/ngẫu nhiên và dữ liệu nhỏ để xác minh hành vi, không train đủ 12 epoch cho mọi test. Việc model cuối có chất lượng bao nhiêu được ghi trong report của thí nghiệm, không cần hard-code accuracy 0.96 vào test rồi cấm mọi thay đổi hợp lệ.

Freeze test còn so cả BatchNorm buffers, vì chỉ so head/weights không đủ phát hiện một số thay đổi trạng thái backbone. API test dùng client trong tiến trình, không cần mở một cổng server thật.

## Áp dụng

Từ thư mục chặng chạy `python -m pytest project/tests -q`. Nếu test báo sai, đọc hành vi mong đợi và nguyên nhân trước khi sửa assertion cho qua. Khi đổi giao ước có chủ đích, cập nhật đồng thời code, test và tài liệu.

Test pass hỗ trợ tính đúng của đường thực thi đã kiểm tra; không chứng nhận model công bằng, hiệu chuẩn hoặc bền trên mọi ảnh đời thực. Các câu hỏi đó cần dữ liệu/protocol đánh giá riêng.

## Tự làm

**08.03A.** Vì sao so API chỉ bằng status 200 chưa đủ?

**08.03B.** Có nên bắt mọi test train 12 epoch và đạt đúng accuracy của một lần chạy không?

[Lời giải theo mã 08.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn được test kiểm chứng luồng và hiểu giới hạn của test pass.

[Mục lục phần](../README.md) · [Bài trước](../../08-serving-and-next-steps/lessons/02-input-errors-and-limits.md) · [Bài tiếp](../../08-serving-and-next-steps/lessons/04-completion-project.md)
