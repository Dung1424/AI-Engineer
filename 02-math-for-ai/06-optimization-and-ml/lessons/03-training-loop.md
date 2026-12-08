# Bài 06.03 — Ghép các bước thành vòng huấn luyện

## Cái gì giữ nguyên, cái gì thay đổi

Train x,y giữ nguyên trong thí nghiệm này. Tham số w,b đổi sau mỗi bước. Mỗi bộ tham số mới tạo dự đoán, sai số và gradient mới; không dùng mãi gradient của bước đầu.

Khởi tạo w=b=0, lưu loss trước học. Mỗi bước: prediction=w*x+b; errors=prediction−y; tính hai gradient từ errors; cập nhật cả hai; tính loss mới và lưu. Nếu chạy 800 cập nhật, lịch sử có 801 giá trị gồm bước 0.

## Tính một bước để kiểm tra vòng lặp

Bộ đường thẳng đơn giản có x=[0,1,2,3], y=[1,3,5,7]. Ban đầu prediction đều 0, errors=[−1,−3,−5,−7], MSE=(1+9+25+49)/4=21.

Tổng error*x=−34 nên grad_weight=2×(−34)/4=−17. Tổng error=−16 nên grad_bias=−8. η=0.05 cho w=0.85,b=0.4. Tính lại MSE được 7.05875. Đây là mốc kiểm tra để phát hiện sai dấu, quên chia n hoặc cập nhật lệch điểm.

## Batch, bước và epoch

Bài dùng toàn bộ train cho mỗi gradient, gọi là batch gradient descent. Một epoch là một lượt đi qua toàn bộ train; ở bài này mỗi bước là một epoch. Khi chia mini batch, một epoch sẽ gồm nhiều bước. Đừng dùng hai từ thay nhau trong mọi ngữ cảnh.

Đồ thị loss theo bước cho biết chất lượng dọc đường đã đi, không phải toàn bộ bề mặt loss. Hình bên trái dưới đây là các cặp tham số, hình phải là loss theo thứ tự bước.

![Không gian tham số và lịch sử loss](../../figures/loss_landscape.png)

## Áp dụng

Viết hàm fit trả tham số và lịch sử, rồi dùng `run.py` để xuất báo cáo, CSV và hai đồ thị. Số bước là ngân sách tính đã chọn, không tự chứng minh đã tìm được giải pháp tốt. Dùng loss, gradient và dữ liệu đánh giá để hiểu kết quả.

Một mẫu x=2,y=5 có vô số cặp thỏa 2w+b=5. Train loss 0 chưa đủ xác định đường thẳng hoặc khả năng dự đoán ngoài mẫu. Bài tiếp theo tách cách học với cách chấm độc lập.

## Tự làm

**06.03A.** Nếu chạy 20 bước, lịch sử có bao nhiêu giá trị khi lưu cả loss trước học?

**06.03B.** Nêu hai cặp w,b khác nhau đều khớp x=2,y=5. Dự đoán tại x=3 của chúng có giống nhau không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Viết được vòng lặp, đối chiếu bước đầu và đọc được lịch sử mà không nhầm train loss với khả năng tổng quát hóa.

[Mục lục phần](../README.md) · [Bài trước](../../06-optimization-and-ml/lessons/02-gradient-descent-step.md) · [Bài tiếp](../../06-optimization-and-ml/lessons/04-evaluation-and-inference.md)
