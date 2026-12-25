> Đọc thêm sau bài chính. Thứ tự học hiện tại xem [mục lục chặng](../README.md).

# Bài 01 — Hàm số tạo dự đoán, loss đo độ sai

**Câu hỏi của bài:** biến quy tắc thành dự đoán thế nào, và so hai quy tắc bằng dữ liệu ra sao? Cần phép nhân, phân số và bình phương trong [phần nền tảng](../FOUNDATIONS.md).

## Học bài này đến đâu

Bạn cần đọc được phân số và đồ thị trong phần nền tảng. Bài này chia thành ba lượt: hiểu hàm số ở mục 1; tính và so loss ở mục 2–5; làm quen log ở mục 6 sau khi đã chắc hai phần trước.

| Phần cần học | Kết quả phải tự làm được | Dùng khi nào |
| --- | --- | --- |
| Đầu vào, đầu ra, miền có nghĩa | Chỉ đúng x, y, dự đoán và đơn vị; phân biệt thông tin đã biết với kết quả chỉ có sau đó. | Xác định model thực sự được dự đoán từ cái gì. |
| Hệ số w và b, đồ thị | Thay từng hệ số và giải thích dự đoán/độ dốc thay đổi ra sao. | Hiểu hành vi một quy tắc dự đoán. |
| Sai số, MAE, MSE | Tự dựng bảng theo mẫu, tính tổng rồi trung bình; giải thích lỗi lớn bị phạt ra sao. | Chấm các quy tắc trên dữ liệu có nhãn thật. |
| Loss và ứng dụng | Nói rõ lúc nào có thể tính loss, lúc nào chỉ có dự đoán. | Phân biệt đánh giá với dùng model cho đầu vào mới. |

Chưa cần tự tìm w,b tối ưu ở bài này. Tìm tham số là nhiệm vụ của bài 06–07.

## 1. Một quy tắc có ý nghĩa trước khi có công thức

Cần dự đoán lượng điện theo số giờ chạy máy. Để học phép tính, tạm thử “mỗi giờ thêm 2 đơn vị điện, cộng 1 đơn vị nền”:

$$
\hat y=2x+1.
$$

Với x=2 giờ, dự đoán 5; với x=3 giờ, dự đoán 7. Thực tế máy có thể thay đổi công suất; quan hệ đường thẳng ở đây chỉ là giả định đơn giản để thử.

Một **hàm số** gắn mỗi đầu vào thuộc miền xét với một đầu ra xác định. Giữ w,b cố định thì f(x)=wx+b là một hàm số. Một model còn bao gồm lựa chọn dạng hàm, đầu vào và bộ tham số cụ thể. Chọn đường thẳng là chọn một cách mô tả quan hệ.

Viết tổng quát $\hat y=wx+b$ để không gắn cứng số 2 và 1. w quyết định dự đoán tăng bao nhiêu khi x tăng 1; b quyết định dự đoán tại x=0. Dấu mũ trên y chỉ dự đoán, còn y là giá trị thật được quan sát.

| Quy tắc | Dự đoán tại x=0 | Dự đoán tại x=2 | Điều vừa thay đổi |
| --- | --- | --- | --- |
| w=2, b=1 | 1 | 5 | Quy tắc ban đầu. |
| w=3, b=1 | 1 | 7 | Đường dốc hơn. |
| w=2, b=4 | 4 | 8 | Mọi dự đoán tăng thêm 3. |

Trong AI, ta tìm w,b phù hợp từ các cặp (x,y). Chưa thể nói quy tắc tốt chỉ bằng nhìn công thức; phải so dự đoán với giá trị thật.

## 2. Vì sao cần loss

Tại x=2, model dự đoán 5 nhưng số đo thật là 6. Đặt sai số có dấu:

$$
e=\hat y-y=5-6=-1.
$$

Dấu âm nói đang dự đoán thấp. Nếu dùng tổng sai số có dấu để đánh giá, lỗi −2 ở một mẫu có thể triệt tiêu lỗi +2 ở mẫu khác, dù không mẫu nào đúng.

![Dự đoán 5 và giá trị thật 6 tại cùng đầu vào](../figures/functions_and_loss.png)

**Loss** là quy tắc chấm mức sai để việc so sánh và tối ưu có mục tiêu rõ ràng. Có nhiều loss vì các bài toán coi lỗi nghiêm trọng theo những cách khác nhau. Ở đây dùng trị tuyệt đối và bình phương.

## 3. Xây MAE và MSE từng bước

Tính sai số từng mẫu, chuyển sang độ lệch không âm để lỗi trái dấu không che nhau, rồi lấy trung bình.

| Mẫu i | y thật | Dự đoán | e = dự đoán − thật | Trị tuyệt đối | Bình phương |
| --- | --- | --- | --- | --- | --- |
| 1 | 3 | 2 | −1 | 1 | 1 |
| 2 | 5 | 5 | 0 | 0 | 0 |
| 3 | 7 | 9 | 2 | 2 | 4 |
| Tổng | | | 1 | 3 | 5 |

MAE, trung bình sai số tuyệt đối, bằng 3/3=1. MSE, trung bình sai số bình phương, bằng 5/3≈1.6667.

$$
\mathrm{MAE}=\frac{1}{n}\sum_{i=1}^{n}|\hat y_i-y_i|,
\qquad
\mathrm{MSE}=\frac{1}{n}\sum_{i=1}^{n}(\hat y_i-y_i)^2.
$$

Đọc MSE: với từng mẫu i, lấy dự đoán trừ thật, bình phương, cộng hết và chia n. Một mẫu thì MSE chỉ là bình phương sai số mẫu đó.

Vì sao chia n? Nếu lặp lại nguyên bộ dữ liệu hai lần, tổng lỗi gấp đôi dù chất lượng dự đoán không đổi. Trung bình giữ nguyên. Tuy vậy, so hai tập khác phân bố vẫn cần thận trọng; chia n không tự làm mọi tập dữ liệu tương đương.

Nếu y đo bằng kWh, MAE đo bằng kWh còn MSE bằng kWh². Cần cùng metric và dữ liệu phù hợp để so hai model; không so trực tiếp MAE=1 với MSE=1.67 rồi kết luận metric nào “tốt hơn”.

## 4. Bình phương thay đổi cách coi trọng lỗi

Hai model có sai số A=[0,4], B=[2,2]. Cả hai MAE=2. MSE của A=(0+16)/2=8; của B=(4+4)/2=4. MSE ưu tiên B vì A dồn lỗi lớn vào một mẫu.

Độ lệch tăng từ 2 lên 4 thì trị tuyệt đối gấp 2, còn bình phương tăng từ 4 lên 16, gấp 4. Đây là ý nghĩa của “phạt lỗi lớn mạnh hơn”. MSE cũng vì thế nhạy với số liệu bất thường. Nếu có một số nhập nhầm rất lớn, model có thể bị kéo theo nó.

Loss là một lựa chọn về cách đánh giá. Cần xét chi phí lỗi và dữ liệu, không có một loss tốt nhất cho mọi bài toán.

## 5. Đổi tham số làm đổi loss

Giữ dữ liệu x=[1,2], y=[3,5]:

| Model | Dự đoán | Sai số | MSE |
| --- | --- | --- | --- |
| w=1, b=0 | [1,2] | [−2,−3] | (4+9)/2=6.5 |
| w=2, b=1 | [3,5] | [0,0] | 0 |

Khi dữ liệu cố định, loss trở thành một hàm của w,b. Viết L(w,b) để hỏi “cặp tham số này sai bao nhiêu?”. Bài đạo hàm sẽ tìm hướng giảm loss thay vì thử mọi cặp một cách mò mẫm.

MSE=0 chỉ nói model khớp các mẫu vừa xét. Dữ liệu ít hoặc đầu vào mới khác xa có thể cho kết quả khác. Khớp điểm đã thấy và dự đoán tốt trên điểm chưa thấy cần được kiểm tra riêng.

## 6. Làm quen log và hàm mũ

Phần này chuẩn bị cho xác suất, chưa cần dùng trong bài code. 2³=2×2×2=8 là tích ba thừa số 2. log₂(8)=3 hỏi ngược “số mũ nào tạo ra 8?”. exp(z)=eᶻ và ln là hai hàm ngược nhau: ln(exp(z))=z; exp(ln(t))=t với t>0.

Log biến tích thành tổng: log₂(2×4)=3, bằng log₂(2)+log₂(4)=1+2. Tính chất này hữu ích khi có tích nhiều xác suất.

Sau này, nếu model gán xác suất p cho đáp án đúng, một loss thường gặp là −ln(p): p=1 cho 0; p=0.5 cho khoảng 0.693; p=0.1 cho khoảng 2.303. Gán xác suất càng thấp cho đáp án đúng thì bị phạt càng lớn. Log thực không nhận 0 hay số âm; khi p tiến sát 0 từ phía dương, −ln(p) tăng không giới hạn.

## Luồng ứng dụng — Dự báo số suất ăn

**Việc cần làm:** trước giờ phục vụ, dùng số bàn đã đặt để dự báo số suất. Số bàn là thông tin đã biết, số suất thực tế chỉ được ghi nhận sau buổi phục vụ. Dùng `table_count` làm x, `meal_count` làm y. Các con số bên dưới lấy từ ba dòng train của [meal_samples.csv](../data/meal_samples.csv).

**Bước 1 — Xác định đầu vào và mục tiêu.** Ba ngày cũ có số bàn [1,2,3], số suất thật [3,5,8]. Ta thử hai quy tắc chọn sẵn: A dự đoán 2x+1, B dự đoán x+1. Chưa có quá trình học tham số ở bước này.

**Bước 2 — Tính từng dự đoán, rồi so với nhãn thật.**

| Số bàn x | Số suất thật y | A: 2x+1 | Sai số A | B: x+1 | Sai số B |
| --- | --- | --- | --- | --- | --- |
| 1 | 3 | 3 | 0 | 2 | −1 |
| 2 | 5 | 5 | 0 | 3 | −2 |
| 3 | 8 | 7 | −1 | 4 | −4 |

**Bước 3 — Chấm quy tắc.** A có MSE=(0+0+1)/3=1/3. B có MSE=(1+4+16)/3=7. Trên đúng ba bản ghi này, A có lỗi nhỏ hơn theo MSE. Ta mới kết luận về điểm trên dữ liệu vừa chấm; chưa kiểm tra khả năng dự báo tương lai.

**Bước 4 — Dùng quy tắc cho ngày mới.** Có 4 bàn, A dự báo 2×4+1=9 suất. Dự đoán có thể đưa lên giao diện cho người vận hành cân nhắc chuẩn bị. Không tính được loss của ngày này trước khi biết số suất thật; và dự báo 9 không tự quyết định phải chuẩn bị chính xác 9, vì chi phí thiếu/dư còn là lựa chọn sản phẩm.

**Bước 5 — Khi số thật về, mới đánh giá lại.** Nếu ngày đó dùng 10 suất, sai số là 9−10=−1. Lưu cặp dự đoán/thực tế để xem model có thường dự báo thấp hay không. Bài 07 sẽ thay việc chọn hai bộ hệ số sẵn bằng quá trình fit và giữ riêng dữ liệu đánh giá.

Chạy luồng tính đầy đủ:

```bash
python 06-optimization-and-ml/loss_case_study.py
```

Bạn phải thấy MSE A≈0.333333, B=7 và dự báo mới 9. Sau đó đổi quy tắc B thành 3x, tự tính điểm trước khi chạy lại. Cuối cùng trả lời: số suất thật của ngày mới có được dùng làm đầu vào để dự báo chính nó không? Nếu làm vậy, bạn đã đưa thông tin tương lai vào phép dự báo.

## Dừng lại để tự giải thích

Vì sao sai số −2 không có nghĩa chất lượng tốt hơn sai số +1? Nếu nhân mọi sai số với 10 thì MAE và MSE đổi thế nào? Khi lặp bộ dữ liệu hai lần, tổng loss và trung bình loss khác nhau ra sao?

## Tự làm trước khi code

Làm phần bài 01 trong [WORKBOOK.md](../WORKBOOK.md), sau đó tính x=4, w=1.5, b=−1, y=6. Dự đoán phải ra 5, sai số −1; giải thích từng bước trước khi chạy.

```bash
python 06-optimization-and-ml/loss_example.py
python check_exercises.py --module 06
```

Tự viết `linear_predict`, `mean_absolute_error`, `mean_squared_error` trong `exercises.py`. List chứa số hữu hạn, phải cùng độ dài và không rỗng; vi phạm báo `ValueError`. Xem **solutions.py** (mở tab *Thực hành & đáp án* ngay trong bài) sau khi thử.

Bạn đạt bài khi tự dựng được bảng sai số và giải thích tác động của w,b cùng sự khác nhau giữa MAE/MSE. [Tiếp bài 02 — Vector](../02-linear-algebra/README.md).
