> Phiên bản trước để tra cứu. Học theo [mục lục mới](../README.md), không theo số bài cũ.

# Nền tảng — Đọc toán mà không bị ngợp bởi ký hiệu

Khi chưa hiểu một biểu thức, hãy thay nó bằng vài con số và tính. Ký hiệu là cách viết gọn một ý tưởng; học thuộc ký hiệu mà không hiểu các đại lượng sẽ rất khó dùng lại.

## 1. Biến, giá trị và một quy tắc

Dịch vụ tính phí mở đầu 10 nghìn đồng, thêm 2 nghìn mỗi đơn vị sử dụng. Gọi số đơn vị là x, tổng phí tính bằng nghìn đồng là y:

$$
y=2x+10.
$$

Chọn x=3 thì y=2×3+10=16. Chọn x=5 thì y=20. Số 2 cho biết mỗi đơn vị thêm làm phí tăng bao nhiêu; số 10 vẫn có khi x=0.

Trong toán, `2x` nghĩa là 2 nhân x. Python viết `2 * x`. Dấu bằng trong công thức nói hai vế có cùng giá trị. Dấu `=` trong lệnh Python gán giá trị cho tên biến; kiểm tra bằng nhau dùng `==`.

Ở model `y_hat = w*x+b`, x là đầu vào của từng mẫu, w và b là tham số dùng chung cho các mẫu tại một thời điểm, còn y_hat là kết quả. Đổi x là xét mẫu khác. Đổi w,b là đổi quy tắc dự đoán.

## 2. Phân số là tỷ lệ có mẫu số cụ thể

Trong 20 món có 5 món lỗi: 5/20=1/4=0.25=25%. Đây là cùng một đại lượng viết theo bốn cách. Đổi thành 5/10=50% là đổi nhóm đang xét, không thể tùy ý thay.

Trung bình cũng là một tỷ lệ: tổng giá trị chia số phần tử. [2,4,6] có tổng 12, số phần tử 3, trung bình 12/3=4. Chia cho 2 sẽ không còn là trung bình của ba số đó.

Khi lấy tỷ lệ, hỏi: **“Lấy bao nhiêu trong nhóm nào?”** Câu hỏi này giúp tránh nhầm xác suất ở bài 05.

Không chia cho 0. Nhóm không có email nào thì “số spam chia số email trong nhóm” không xác định; không được tự gán bằng 0.

## 3. Số âm, trị tuyệt đối và bình phương

Dự đoán 5 trong khi giá trị thật 8. Quy ước sai số là dự đoán trừ thật: 5−8=−3. Dấu âm nói dự đoán thấp hơn thật; độ lệch về lượng là 3.

| Biểu diễn | Tính trên sai số −3 | Ý nghĩa |
| --- | --- | --- |
| Giữ dấu | −3 | Thấp hơn mục tiêu 3 đơn vị. |
| Trị tuyệt đối | abs(−3)=3 | Cách mục tiêu 3 đơn vị. |
| Bình phương | $(-3)^2=9$ | Một cách phạt lỗi, tăng nhanh khi độ lệch lớn. |

−3 và +3 có cùng trị tuyệt đối và bình phương, nhưng cộng lại bằng 0. Vì vậy tổng sai số có dấu có thể che mất việc model đang sai.

Python dùng `abs(error)` và `error ** 2`. Cần ngoặc khi bình phương số âm: `(-3) ** 2` bằng 9; `-3 ** 2` được hiểu là `-(3 ** 2)`, bằng −9. Toán cũng phân biệt $(-3)^2$ và $-3^2$.

Căn bậc hai không âm của 9 là 3 vì 3²=9. Bình phương độ dài tạo đơn vị bình phương; lấy căn đưa trở về đơn vị độ dài. Ý tưởng này xuất hiện ở norm và độ lệch chuẩn.

## 4. Dấu ngoặc quyết định phần nào được tính chung

$$
\frac{(2-4)^2+(6-4)^2}{2}=\frac{4+4}{2}=4.
$$

Tử số là toàn bộ tổng 4+4. Python viết `((2-4)**2 + (6-4)**2) / 2`. Viết `(2-4)**2 + (6-4)**2 / 2` chỉ chia số hạng sau, kết quả thành 6.

Tính trong ngoặc trước, rồi lũy thừa, nhân/chia, cộng/trừ. Khi chuyển công thức thành code, chỉ rõ tử số và mẫu số trước.

## 5. Chỉ số và ký hiệu tổng

Cho x₁=2, x₂=4, x₃=6. Chỉ số i chỉ phần tử thứ mấy; không phải nhân x với i.

$$
\sum_{i=1}^{3}x_i=x_1+x_2+x_3=2+4+6=12.
$$

Đọc “cộng x_i khi i chạy từ 1 đến 3”. Thay 3 bằng n nghĩa là cộng n phần tử. Vì vậy:

$$
\frac{1}{n}\sum_{i=1}^{n}x_i
$$

nghĩa là cộng tất cả rồi chia số phần tử. Với bộ trên, kết quả là 12/3=4. Sigma không thêm phép tính bí mật nào.

Python `values = [2, 4, 6]` có `values[0]` là phần tử đầu. Toán ở đây đánh số từ 1; Python từ 0. `sum(values) / len(values)` chính là biểu thức trung bình.

## 6. Đọc đồ thị bằng câu hỏi cụ thể

Với y=2x+1, trục ngang là x, trục dọc là y. Điểm (2,5) nói khi x=2 thì y=5, không phải hai dự đoán riêng.

| x | y=2x+1 |
| --- | --- |
| 0 | 1 |
| 1 | 3 |
| 2 | 5 |
| 3 | 7 |

Từ x=1 đến x=3, x tăng 2 còn y tăng 4. Tỷ lệ tăng Δy/Δx=4/2=2. Dấu Δ đọc là “độ thay đổi”; đây là nền để hiểu độ dốc và đạo hàm.

Xem tên trục và đơn vị trước khi diễn giải. Đồ thị dự đoán theo đầu vào và đồ thị loss theo số bước học trả lời hai câu hỏi khác nhau.

## 7. Tự kiểm tra nền

Không mở code, hãy tính 3/12 theo số thập phân và phần trăm; tính sai số khi dự đoán 9 nhưng thật là 6; đọc $\frac{1}{2}\sum_{i=1}^{2}x_i^2$ với x=[2,4]; tìm mức tăng y khi x tăng từ 2 lên 5 trong y=3x−1.

Đối chiếu sau khi thử: 0.25=25%; sai số +3, trị tuyệt đối 3, bình phương 9; (2²+4²)/2=10; y từ 5 lên 14 nên tăng 9. Câu thứ ba bình phương từng phần tử rồi mới lấy trung bình; bình phương trung bình sẽ khác.

Khi tính được và nói được vì sao, mở [Bài 01 — Hàm số và loss](../01-algebra-and-functions/README.md). Gặp ký hiệu chưa rõ thì tra [SYMBOLS.md](../SYMBOLS.md).
