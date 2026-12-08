# Tra ký hiệu khi học toán

Ký hiệu là tên ngắn cho một đại lượng. Đọc ý nghĩa trong ngữ cảnh trước khi tính; cùng một chữ có thể mang nghĩa khác ở bài khác.

| Ký hiệu | Cách hiểu trong chặng này | Ví dụ |
| --- | --- | --- |
| `x` | Một giá trị đầu vào. | x=2. |
| `y` | Giá trị thật dùng để đối chiếu. | y=6. |
| `y_hat`, `prediction` | Giá trị model dự đoán. | 2×2+1=5. |
| `w`, `weight` | Trọng số, hệ số nhân với đầu vào. | w=2. |
| `b`, `bias` | Độ lệch cộng thêm. | b=1. |
| `n` | Số phần tử/mẫu đang xét. | [2,4,6] có n=3. |
| `i`, `x_i` | Chỉ số mẫu và giá trị của mẫu thứ i. | Toán đánh số từ 1; Python thường từ 0. |
| `j`, `d` | Chỉ số đặc trưng và số đặc trưng. | Một vector có d=3 tọa độ. |
| `Σ`, `sum` | Cộng các giá trị được chỉ định. | Tổng [2,4,6] là 12. |
| `μ`, `x_bar`, `mean` | Trung bình; μ thường cho tổng thể, x gạch ngang cho mẫu. | 12/3=4. |
| `σ`, `std` | Độ lệch chuẩn; σ thường chỉ của tổng thể. | Căn phương sai; xem quy ước chia n hay n−1. |
| `a · b` | Dot product, nhân từng cặp tọa độ rồi cộng. | [3,4] dot [1,2] = 11. |
| `norm`, `‖a‖` | Độ dài vector theo loại norm đang chọn. | Norm L2 của [3,4] là 5. |
| `L`, `loss` | Đại lượng đo độ sai cần tối ưu. | Một sai số -3 có loss bình phương 9. |
| `η`, `learning_rate` | Hệ số nhân với gradient; bước thực còn tùy độ lớn gradient. | 0.05 nhân gradient −8 tạo thay đổi +0.4 khi trừ. |
| `h`, `δ`, `Δ` | Bước nhỏ hoặc độ thay đổi, đọc theo ngữ cảnh. | Δy = y mới − y cũ. |
| `lim`, `h → 0` | Giá trị tiến tới khi h tiến đến 0, không phải thay h=0 vào phép chia. | (2x+h) tiến đến 2x. |
| `f'(x)` | Đạo hàm của f theo x. | Với f(x)=x² thì f'(3)=6. |
| `∂L/∂w`, `grad_weight` | Đạo hàm loss theo w, giữ tham số khác cố định. | Hướng và độ nhạy khi đổi w. |
| `θ`, `∇L` | Bộ tham số và vector các đạo hàm của loss theo bộ đó. | θ=[w,b], gradient=[grad_weight,grad_bias]. |
| `P(A given B)` | Xác suất A trong nhóm đã biết B. | Spam trong nhóm bị đánh dấu. |
| `A ∩ B` | Biến cố đồng thời thuộc A và B. | Vừa spam vừa bị đánh dấu. |
| `n!` | Giai thừa; tích các số nguyên từ 1 đến n, 0!=1. | 3!=6. |
| `C(n,k)` | Số cách chọn k vị trí từ n vị trí. | C(3,2)=3. |
| `X` | Ma trận gồm nhiều hàng mẫu. | Shape (3,2): 3 mẫu, 2 đặc trưng. |
| `X.T` | Chuyển vị, đổi hàng thành cột. | Shape (3,2) thành (2,3). |
| `@` | Nhân ma trận hoặc dot product theo shape. | [3,4] @ [1,2] = 11. |

Trong code Python, `**2` là bình phương, `*` là nhân từng phần tử và `@` là phép nhân theo quy tắc đại số tuyến tính. Chỉ số hàng/cột trong code bắt đầu từ 0.

## Đọc một công thức thành thao tác

Với $L=\frac{1}{n}\sum_{i=1}^{n}(\hat y_i-y_i)^2$, đọc từ trong ra ngoài: lấy dự đoán trừ thật ở từng mẫu, bình phương, cộng các mẫu, chia n. Đừng đọc chỉ thành tên các ký hiệu.

Với $\partial L/\partial w$, hỏi “loss đổi thế nào nếu chỉ đổi w một chút?”. Với $f'(x)$, hỏi “f đổi thế nào nếu đổi x một chút?”. Xác định biến đang xét trước; cùng một model có nhiều đạo hàm khác nhau.
