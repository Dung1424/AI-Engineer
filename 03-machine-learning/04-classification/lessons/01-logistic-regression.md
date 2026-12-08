# Bài 04.01 — Logistic regression: từ điểm số tới lớp

## Đầu ra không còn là một lượng số tự do

Ticket có nhãn 1/0. Dùng một điểm tuyến tính z=w·x+b rồi sigmoid p=1/(1+exp(−z)) để đưa về khoảng (0,1). Với z=0 được p=0.5; z=2 cho khoảng 0.881; z=−2 cho khoảng 0.119.

Model có thể trả p trước khi quyết định nhãn. Dùng ngưỡng t, nếu p≥t thì chọn 1, ngược lại 0 trong các ví dụ của repo. Ngưỡng này là quy tắc quyết định đã khai báo; trường hợp bằng đúng ngưỡng cần thống nhất, không mặc định mọi estimator dùng cùng dấu so sánh.

## Nó học bằng mục tiêu nào

Logistic regression không fit bằng MSE của hồi quy tuyến tính trong triển khai thông dụng. Nó học theo mục tiêu liên quan log-loss và regularization. Với nhãn đúng y=1, p lớn làm −ln(p) nhỏ. Với y=0, xác suất đúng là 1−p nên dùng −ln(1−p).

Công thức khác không làm thay nguyên tắc chung: fit tham số bằng train, chọn cấu hình bằng dữ liệu được phép, rồi predict trên mẫu mới. `predict_proba` trả một cột cho mỗi lớp theo `classes_`; không đoán cột 1 luôn là nhãn mình quan tâm trong mọi bộ nhãn.

## Dùng trên dữ liệu trộn kiểu

Các cột số qua imputer/scaler, nhóm qua one-hot, sau đó classifier nhận một ma trận số. Model tuyến tính theo đặc trưng sau biến đổi; feature engineering có thể làm ranh giới theo dữ liệu gốc linh hoạt hơn.

## Áp dụng

Project bắt đầu so logistic regression với một họ cây bằng CV. Đây thường là một lựa chọn đơn giản để hiểu hệ số, nhanh thử và làm mốc so. Điểm trả về là ước lượng của model, không tự chứng minh đã hiệu chuẩn hoặc đúng cho mọi nhóm ticket.

## Tự làm

**04.01A.** Tính sigmoid khi z=0. Nếu ngưỡng repo dùng p≥0.5, nhãn là gì?

**04.01B.** Vì sao nên đọc classes_ trước khi lấy một cột predict_proba?

[Lời giải: tìm mã 04.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt z, xác suất ước lượng và nhãn quyết định; hiểu lớp dương và mục tiêu học của logistic regression.

[Mục lục phần](../README.md) · [Bài trước](../../03-regression/lessons/05-regression-metrics.md) · [Bài tiếp](../../04-classification/lessons/02-confusion-matrix.md)
