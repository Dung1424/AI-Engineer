# Bài 08.01 — Project tổng hợp: mỗi lớp chịu trách nhiệm gì

## Một dự án cần nhiều hơn file train

Project [ticket ML](../../project/README.md) nhận CSV giả lập, chọn model, xuất báo cáo, lưu pipeline và cung cấp API dự đoán. Chọn tổ chức theo trách nhiệm để thay một bước không làm mọi thứ trộn trong một file.

`config.py` giữ tên đặc trưng, mục tiêu, seed và đường dẫn mặc định. `data.py` kiểm tra/chia dữ liệu. `preprocessing.py` mô tả transformer và pipeline. `training.py` điều phối fit và lựa chọn. `evaluation.py` tính score, threshold và metric. `reporting.py` ghi bảng/hình/model card. `artifacts.py` lưu/nạp bundle. `schemas.py`, `service.py`, `api.py` lần lượt giữ giao ước HTTP, inference và lớp route.

## Luồng train

CSV đi qua kiểm tra giao ước rồi split. Train đi vào grid search với toàn pipeline. Lựa chọn dựa CV train; validation chọn ngưỡng; sau đó mới chấm test. Report và artifact được ghi vào một thư mục output. Không có bước API nhận request rồi gọi lại hàm train.

## Luồng inference

Khi ứng dụng khởi động, service nạp một bundle tin cậy. Request đi qua schema, tạo DataFrame theo tên/thứ tự đặc trưng, pipeline đã fit transform/predict_proba, lấy cột lớp 1, so ngưỡng trong bundle và trả phản hồi. Không cần nhãn thật để trả dự đoán.

## Những lớp không cần có trong ví dụ

Dự án không cần database hoặc repository vì dữ liệu học là CSV và artifact là file. Thêm một lớp rỗng chỉ để giống một sơ đồ lớn không giúp hiểu luồng. Khi có lưu trữ/nghiệp vụ thật mới tách thêm các thành phần phù hợp.

Đây là project học với API cục bộ và trách nhiệm rõ ràng. Triển khai nhiều người dùng, xác thực, giới hạn tài nguyên và vận hành đầy đủ thuộc chặng triển khai; không coi một lần `uvicorn` chạy là đã hoàn thành tất cả việc production.

## Tự làm

**08.01A.** Route /predict có nên tự điền median bằng thống kê request và fit lại classifier không?

**08.01B.** Vì sao project CSV này chưa có repository/database vẫn hợp lý?

[Lời giải: tìm mã 08.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được trách nhiệm từng module và vẽ được hai luồng train/inference tách nhau.

[Mục lục phần](../README.md) · [Bài trước](../../07-unsupervised-learning/lessons/04-anomaly-detection.md) · [Bài tiếp](../../08-project-and-api/lessons/02-training-command.md)
