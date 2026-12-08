# Buổi đầu: đi từ một hàm tới một luồng có kiểm soát

Mục tiêu buổi này là giải thích được **tool vẫn là code do ứng dụng thực thi**. Chưa cần hiểu SQLite hay agent framework ngay.

## 1. Ôn đầu vào và đầu ra

Đơn hàng A001 có 2 món, giá mỗi món 10.10 USD. Phép tính cần trả 20.20, không phải văn bản do model đoán. Đọc [bài 01.01](01-tools-and-workflows/lessons/01-functions-as-tools.md), viết input và output trên giấy. Gọi được một hàm chưa đủ: ứng dụng còn cần biết ai được gọi và dữ liệu nào được phép dùng.

## 2. Quan sát code chạy thật

Làm [setup](00-setup/README.md), chạy `python 01-tools-and-workflows/example.py`. Đổi thử giá trong một bản sao nhỏ; giải thích vì sao tạo `Decimal` từ chuỗi. Tiếp tục bài 01.02 để hiểu model chỉ trả tên tool và arguments; app kiểm rồi mới gọi hàm.

## 3. Tự viết và tự kiểm

Mở `01-tools-and-workflows/exercises.py`, viết `line_total`. Thử 2 và `'10.10'`; thử giá sai `'abc'`; dự đoán exception trước khi chạy. Dùng `python check_exercises.py --module 01`, rồi trả lời hai câu cuối mỗi bài. Checker xanh chưa thay thế việc giải thích bằng lời.

## 4. Kết thúc phần 01 rồi mới chuyển phần 02

Bạn cần phân biệt ba câu: “model muốn gọi tool”, “app cho phép gọi tool” và “tool thực thi thành công”. Nếu đang lẫn, vẽ lại ba trách nhiệm trên giấy trước khi thêm schema ở phần sau. Không cần nhảy ngay tới agent.

## Nhịp học gợi ý cho bốn tuần

| Tuần | Phần | Đầu ra tự kiểm |
| --- | --- | --- |
| 29 | 01–02 | Giải thích tool contract; tự chặn tên/arguments sai |
| 30 | 03–04 | Đọc state; mở engine mới; phân biệt retry/resume/cancel |
| 31 | 05–06 | Thử request lặp/version cũ; đọc loop có budget |
| 32 | 07–08 | Đối chiếu trace/số liệu; chạy CLI, review, API |

Đây là nhịp dự kiến, không phải hạn hoàn thành. Nếu chưa hiểu vì sao rollback giữ tính nhất quán, dành thêm buổi cho lab 05 trước khi sang agent. Theo dõi ở [PROGRESS.md](PROGRESS.md).

[Mục lục chặng](README.md)
