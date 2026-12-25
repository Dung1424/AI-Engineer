> Đọc thêm sau bài chính. Thứ tự học hiện tại xem [mục lục chặng](../README.md).

# Bài 04 — Thống kê: giữ lại điều gì khi tóm tắt dữ liệu

**Câu hỏi của bài:** tại sao cần nhiều đại lượng để mô tả cùng một bộ số? Thống kê giúp nhận ra dữ liệu đang tập trung ở đâu, phân tán thế nào và các đặc trưng biến đổi cùng nhau ra sao.

## Học bài này đến đâu

Cần đọc được một cột dữ liệu và các phép bình phương. Học trung tâm và mức phân tán trước; sau đó học cách lấy mẫu, tương quan và chuẩn hóa. Có thể làm luồng chuẩn hóa trước khi đọc lại phép khai triển chứng minh mean tối ưu.

| Phần cần học | Kết quả phải tự làm được | Dùng khi nào |
| --- | --- | --- |
| Mean và median | Chọn con số tóm tắt phù hợp, thấy ảnh hưởng của giá trị lớn. | Khảo sát dữ liệu và xây baseline. |
| Variance và std | Tính độ lệch từng mẫu, giải thích đơn vị và mức phân tán. | Phát hiện cột hằng, hiểu thang đo. |
| Chia n/n−1 và lấy mẫu | Nêu rõ đang mô tả dữ liệu hay ước lượng tổng thể, biết giả định của ước lượng. | Đọc đúng thống kê từ thư viện. |
| Tương quan | Tính liên hệ tuyến tính và nêu một phản ví dụ với quan hệ phi tuyến. | Khảo sát đặc trưng, không suy diễn nhân quả. |
| Chuẩn hóa | Fit mean/std trên train rồi dùng lại, không tính lại cho từng đầu vào mới. | Chuẩn bị dữ liệu nhất quán cho các model cần thang đo phù hợp. |

Chuẩn hóa là một cách xử lý, không phải bước bắt buộc cho mọi thuật toán. Cần hiểu nó đổi ý nghĩa số đầu vào thế nào trước khi gắn vào model.

## 1. Cùng trung bình nhưng hai bộ dữ liệu rất khác

A=[4,4,4] và B=[0,4,8] đều có mean=4. Nếu chỉ giữ mean, ta mất thông tin rằng A hoàn toàn đồng đều còn B trải rộng. Một con số tóm tắt luôn bỏ bớt thông tin; cần biết nó giữ phần nào.

Mean là mức “chia đều tổng”: [2,4,6] có tổng 12, chia ba phần bằng nhau được 4. Nó còn là điểm cân bằng vì các độ lệch khỏi mean cộng lại bằng 0: (2−4)+(4−4)+(6−4)=0.

Median là điểm giữa của dãy đã sắp xếp. [2,4,6] có median 4; [2,4,6,100] có median (4+6)/2=5. Mean của bộ sau là 112/4=28. Giá trị 100 kéo mean mạnh, còn median phụ thuộc vị trí giữa nên đổi ít hơn.

Cả hai đều có ích. Nếu hỏi tổng chi phí bình quân, mean gắn với tổng; nếu hỏi mức điển hình giữa một phân bố lệch, median có thể dễ diễn giải hơn. Không tự loại 100 chỉ vì nó lớn; có thể đó là quan sát thật.

## 2. Mean còn là điểm dự đoán hằng tốt nhất theo MSE

Nếu chưa có đặc trưng và chỉ được dự đoán cùng một số c cho mọi mẫu, ta muốn giảm tổng $\sum(x_i-c)^2$. Viết mỗi sai số thành:

$$
x_i-c=(x_i-\bar x)+(\bar x-c).
$$

Khai triển bình phương và cộng, số hạng chéo chứa $\sum(x_i-\bar x)=0$, nên:

$$
\sum(x_i-c)^2=\sum(x_i-\bar x)^2+n(\bar x-c)^2.
$$

Vế phải gồm một phần cố định và phần không âm. Nó nhỏ nhất khi c=mean. Vì vậy “dự đoán bằng trung bình train” là một baseline có cơ sở toán cho MSE, không phải lựa chọn tùy tiện. Với loss tuyệt đối, median là một lựa chọn tối ưu; có thể có nhiều median tối ưu khi số mẫu chẵn.

## 3. Vì sao phương sai dùng bình phương độ lệch

Với [2,4,6], mean=4:

| Giá trị | Độ lệch | Bình phương độ lệch |
| --- | --- | --- |
| 2 | −2 | 4 |
| 4 | 0 | 0 |
| 6 | 2 | 4 |
| Tổng | 0 | 8 |

Tổng độ lệch bằng 0 nên không đo mức phân tán được. **Phương sai mô tả bộ số này** lấy trung bình bình phương độ lệch: 8/3≈2.666667. Bộ [4,4,4] có phương sai 0; bộ [0,4,8] có phương sai 32/3, lớn hơn.

**Độ lệch chuẩn** lấy căn của phương sai: √(8/3)≈1.632993. Nếu dữ liệu đo bằng phút, phương sai đo bằng phút²; độ lệch chuẩn trở về phút. Nó là một độ lớn điển hình của độ lệch theo cách bình phương, không phải khẳng định mỗi mẫu cách mean đúng chừng đó.

$$
\bar x=\frac{1}{n}\sum x_i,\qquad
v=\frac{1}{n}\sum(x_i-\bar x)^2,\qquad s=\sqrt v.
$$

## 4. Chia n và n−1 đang trả lời hai câu hỏi

Chia n khi mô tả mức phân tán của chính bộ số đang có. Nếu lấy một mẫu ngẫu nhiên độc lập, cùng phân phối, từ một tổng thể lớn rồi muốn **ước lượng phương sai tổng thể**, thường dùng chia n−1 để hiệu chỉnh độ lệch của ước lượng, khi tổng thể có phương sai hữu hạn.

Vì sao dùng mean của mẫu gây vấn đề? Mean mẫu được chọn từ chính những số đang xét và là điểm khớp chúng tốt nhất theo tổng bình phương. Nó thường làm độ lệch trông nhỏ hơn so với độ lệch quanh mean thật chưa biết.

Có thể thấy hiệu ứng bằng một tổng thể cực nhỏ: giá trị 0 hoặc 2, mỗi giá trị xác suất 1/2. Mean thật=1, phương sai thật=((0−1)²+(2−1)²)/2=1. Lấy hai lần độc lập, có bốn cặp đồng xác suất:

| Mẫu | Mean mẫu | Tổng bình phương lệch | Chia n=2 | Chia n−1=1 |
| --- | --- | --- | --- | --- |
| [0,0] | 0 | 0 | 0 | 0 |
| [0,2] | 1 | 2 | 1 | 2 |
| [2,0] | 1 | 2 | 1 | 2 |
| [2,2] | 2 | 0 | 0 | 0 |

Trung bình kết quả chia n là 0.5, thấp hơn phương sai thật 1. Trung bình kết quả chia n−1 là 1, khớp. Hiệu chỉnh đúng **trung bình qua nhiều lần lấy mẫu**, không bảo đảm từng mẫu cho kết quả gần hơn: [0,2] chia n đã bằng 1 nhưng chia n−1 lại bằng 2.

Trong trường hợp tổng quát, các độ lệch quanh mean mẫu có tổng bằng 0. Biết n−1 độ lệch thì độ lệch cuối đã bị ràng buộc; ta nói còn n−1 bậc tự do. Ví dụ trên giúp nhìn tác động của ràng buộc đó. Một quan sát không đủ cho phép chia n−1.

NumPy dùng `ddof`: mẫu số là n−ddof. `ddof=0` chia n; `ddof=1` chia n−1. Không có quy tắc “cứ làm ML là luôn chia n−1”. Chọn theo mục đích và dùng cùng quy ước khi đối chiếu.

## 5. Tương quan là cosine sau khi bỏ mức nền

Xét x=[1,2,3], y=[2,4,6]. Trừ mean tương ứng được dx=[−1,0,1], dy=[−2,0,2]. Hai vector độ lệch cùng hướng nên cosine bằng 1. Đó chính là Pearson correlation:

$$
r=\frac{\sum(x_i-\bar x)(y_i-\bar y)}
{\sqrt{\sum(x_i-\bar x)^2}\sqrt{\sum(y_i-\bar y)^2}}.
$$

Tử số đo xem hai đại lượng có lệch cùng dấu hay không. Mẫu số loại ảnh hưởng độ lớn. Cộng cùng một hằng số vào mọi y không đổi r vì khi trừ mean, hằng số bị loại. Dãy hằng có vector độ lệch bằng 0 nên r không xác định.

r gần 1 gắn với quan hệ tuyến tính tăng; gần −1 với tuyến tính giảm. Nó không chứng minh nhân quả. r=0 cũng không chứng minh độc lập: x=[−1,0,1], y=[1,0,1] có r=0 dù y=x² hoàn toàn do x quyết định.

## 6. Chuẩn hóa và cách lấy mẫu

Đưa đặc trưng về z=(x−mean)/std giúp biểu diễn độ lệch theo đơn vị độ lệch chuẩn. Với [2,4,6] và std=√(8/3), z≈[−1.224745,0,1.224745]. Mean của z bằng 0, phương sai chia n bằng 1. Nếu std=0, cần xử lý đặc trưng hằng riêng, không chia cho 0.

Chuẩn hóa khác chia vector cho norm: ở đây xử lý một **cột đặc trưng qua nhiều mẫu**; bài cosine chuẩn độ dài của **một vector**. Khi làm ML, tính mean/std từ train rồi áp dụng lại cho validation/test; dùng toàn bộ dữ liệu để tính có thể làm rò thông tin từ tập đánh giá.

Mọi con số trên còn phụ thuộc mẫu đã thu. Chỉ khảo sát người trong cùng nhóm có thể bỏ sót nhóm khác; tăng số người trong mẫu lệch không tự sửa được thiên lệch lựa chọn.

## Luồng ứng dụng — Chuẩn bị đặc trưng mà không nhìn trước dữ liệu đánh giá

Bài toán suất ăn có hai cột đầu vào như bài 03. Ta chuẩn hóa từng **cột qua các ngày train**, không chuẩn norm của từng hàng. Mục tiêu là đưa hai cột về một thang đo dễ đối chiếu hơn cho quá trình học.

**Bước 1 — Kiểm tra và chia dữ liệu trước.** Số bàn và đơn giao cần hữu hạn, không âm; thiếu hoặc sai kiểu phải xử lý theo nguồn dữ liệu. Giữ ba dòng train, một validation, hai test như CSV. Không tính thống kê từ cả sáu dòng rồi mới chia.

**Bước 2 — Fit thống kê train theo cột.**

| Cột | Ba giá trị train | Mean | Variance chia n | Std |
| --- | --- | --- | --- | --- |
| Số bàn | [1,2,3] | 2 | 2/3 | √(2/3)≈0.816497 |
| Số đơn giao | [0,0,1] | 1/3 | 2/9 | √(2/9)≈0.471405 |

Chọn chia n vì đang dùng mức phân tán của tập train để biến đổi dữ liệu; không tuyên bố đây là ước lượng không lệch của phương sai tổng thể.

**Bước 3 — Transform train.** Áp z=(value−mean)/std cho từng cột. Hàng [1,0] thành khoảng [−1.224745,−0.707107]; hàng [2,0] thành [0,−0.707107]; hàng [3,1] thành [1.224745,1.414214]. Cả hai cột sau biến đổi có mean gần 0 và variance chia n gần 1.

**Bước 4 — Dùng lại cho ngày mới.** [4,1] thành [(4−2)/0.816497,(1−1/3)/0.471405]≈[2.449490,1.414214]. Không yêu cầu mọi giá trị mới nằm giữa −1 và 1. Nếu tự tính mean/std chỉ từ ngày mới, một hàng sẽ có std=0 và làm mất ý nghĩa so với train.

**Bước 5 — Mang quy tắc sang lúc dự đoán.** Lưu tên/thứ tự cột, mean và std cùng model. Model đã được fit trên dữ liệu chuẩn hóa phải nhận dữ liệu chuẩn hóa bằng đúng bộ thống kê đó. Bộ trọng số [2,1] của bài 03 dành cho số đếm thô, nên không đưa trực tiếp các giá trị z ở trên vào nó.

Nếu lấy sai cả sáu ngày, mean thành [3.5,1], khác [2,1/3] của train. Thông tin từ các ngày validation/test đã ảnh hưởng biểu diễn đầu vào. Đây là ví dụ cụ thể của rò rỉ dữ liệu qua tiền xử lý.

```bash
python 03-statistics/case_study.py
```

Đối chiếu các hàng chuẩn hóa và mean/variance sau biến đổi. Thử cột đơn giao train đều bằng 0: bạn cần nhận ra std=0, không tự chia rồi giữ `nan`. Sau đó giải thích vì sao `mean(axis=0)` tính theo cột, còn `mean(axis=1)` sẽ trộn hai đặc trưng trong từng ngày.

## Dừng lại để tự giải thích

Vì sao mean không đủ mô tả dữ liệu? Vì sao phương sai không lấy trung bình sai số có dấu? Chia n−1 bảo đảm điều gì và không bảo đảm điều gì? Tại sao tương quan 0 vẫn có thể có quan hệ rất rõ?

## Tự làm trước khi code

Làm bài 04 trong [WORKBOOK.md](../WORKBOOK.md), ghi cả tổng độ lệch và tổng bình phương:

```bash
python 03-statistics/example.py
python check_exercises.py --module 03
```

Tự viết bốn hàm trong `exercises.py` bằng Python thường. Median không sửa list gốc; từ chối đầu vào rỗng, mẫu số sai và tương quan không xác định theo docstring. **Đáp án code** (mở tab *Thực hành & đáp án* ngay trong bài) · [Tiếp bài 05 — Xác suất](../04-probability/README.md).
