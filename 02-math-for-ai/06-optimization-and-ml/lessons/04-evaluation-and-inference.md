# Bài 06.04 — Fit, đánh giá và inference là ba công việc

## Chia vai trò dữ liệu trước khi thử cấu hình

Train dùng tính gradient và fit tham số. Validation giúp so lựa chọn như đặc trưng hoặc learning rate. Khi đã chốt lựa chọn, test giữ riêng giúp đánh giá cuối theo thiết kế. Không chỉnh liên tục theo test rồi vẫn coi nó độc lập với lựa chọn.

Với dữ liệu có thời gian, giữ những ngày sau để đánh giá có thể phù hợp hơn trộn tùy tiện tương lai vào quá khứ; cách chia cần theo bài toán. CSV suất ăn dùng ba ngày train, một validation, hai test để nhìn rõ vai trò, chưa đủ số lượng cho kết luận thực tế.

## Một model cụ thể để đọc số

Fit model chỉ dùng số bàn trên train (1,3),(2,5),(3,8). Với ví dụ vòng học cố định, hệ số tiến gần w=2.5,b=1/3. Prediction train gần [2.833333,5.333333,7.833333], MSE≈0.055556.

Validation x=4,y=10 cho prediction≈10.333333, MSE≈0.111111. Test x=[5,6], y=[13,15] cho prediction≈[12.833333,15.333333], MSE≈0.069444. Test metric nhỏ hơn validation ở đây không mâu thuẫn vì hai tập rất nhỏ và khác điểm.

## Inference không cần nhãn thật

Với 7 bàn mới, giữ tham số, tính 2.5×7+1/3≈17.833333 suất. Không cần y để tạo dự báo, không tính gradient, không cập nhật w,b. Nhãn thật chỉ cần sau đó để chấm lỗi.

Nếu model đã fit với chuẩn hóa, đầu vào mới phải transform bằng thống kê train. Trong thí nghiệm này dùng số đếm thô để tiện tính, nên không đưa vector z từ bài thống kê vào cùng bộ hệ số đó.

## Áp dụng

Một chức năng dự đoán nhận đầu vào, xử lý theo quy tắc đã lưu, chạy model và trả kết quả. Một công việc huấn luyện nhận dữ liệu có nhãn và tạo một phiên bản model mới. Phân biệt hai luồng giúp biết chính xác toán nào đang hoạt động trong hệ thống.

Tăng số bước không giúp model phản ứng với thông tin nó không nhận: model chỉ dùng số bàn không thấy số đơn giao. Phân tích lỗi có thể dẫn đến bổ sung đặc trưng, sửa dữ liệu hoặc đổi model, không chỉ chỉnh learning rate.

## Tự làm

**06.04A.** Model y_hat=2.5x+1/3 nhận x=4 khi chưa có y. Có dự đoán được không, có tính được loss không?

**06.04B.** Nếu dùng nhãn test để cập nhật gradient dù chỉ một bước, test còn được giữ riêng như ban đầu không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chỉ đúng dữ liệu và phép tính của fit, validation/test và inference; giữ cùng giao ước tiền xử lý.

[Mục lục phần](../README.md) · [Bài trước](../../06-optimization-and-ml/lessons/03-training-loop.md) · [Bài tiếp](../../06-optimization-and-ml/lessons/05-capstone-and-readiness.md)
