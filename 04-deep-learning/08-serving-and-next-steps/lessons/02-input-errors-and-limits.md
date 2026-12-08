# Bài 08.02 — Giao ước upload và các lỗi có thể thử

## Kiểm tra nội dung, không chỉ đuôi file

API nhận PNG/JPEG thật, tối đa 2 MiB và 1,048,576 pixel. Tên file và Content-Type do người gọi cung cấp không đủ xác minh định dạng. Loader kiểm tra định dạng nội dung bằng Pillow, giới hạn pixel trước khi giải mã đầy đủ và không lưu file upload theo tên người dùng.

Một file PNG hợp lệ đặt tên .txt vẫn có thể được xử lý theo nội dung. Ngược lại text đặt tên .png bị từ chối. Giới hạn byte trong route là kiểm tra ứng dụng sau khi multipart được parser nhận; triển khai thật còn cần giới hạn request ở tầng HTTP/proxy.

## Mã lỗi cần hiểu

Thiếu trường file hoặc ảnh hỏng: 422. File vượt giới hạn byte/pixel: 413. Ảnh thật nhưng định dạng chưa hỗ trợ như GIF: 415. Chưa có checkpoint lúc khởi động: health/predict trả 503. Checkpoint sai giao ước hoặc hỏng làm startup thất bại để sửa trước khi phục vụ.

Phân biệt lỗi đầu vào với dự đoán sai: HTTP 200 chỉ nghĩa request hợp lệ và đã có kết quả, không xác nhận nhãn đúng. Một ảnh hợp lệ nhưng ngoài miền vẫn có thể nhận kết quả kém.

## Áp dụng

Thử file rỗng, text giả ảnh, PNG/JPEG thật, ảnh quá nhiều pixel và API chưa có model. Khi train xong sau lúc server đã khởi động mà chưa có checkpoint, cần khởi động lại để nạp service; không có hot-reload model trong bài này.

Những giới hạn giúp lab có hợp đồng rõ, chưa thay các phần vận hành như rate limit, auth và tài nguyên khi triển khai thật.

## Tự làm

**08.02A.** File text đổi tên .png có được coi là PNG hợp lệ không?

**08.02B.** HTTP 200 có xác nhận dự đoán đúng nhãn thật không?

[Lời giải theo mã 08.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự thử và giải thích các mã lỗi, phân biệt validity với chất lượng dự đoán.

[Mục lục phần](../README.md) · [Bài trước](../../08-serving-and-next-steps/lessons/01-upload-api-flow.md) · [Bài tiếp](../../08-serving-and-next-steps/lessons/03-tests-and-serving-consistency.md)
