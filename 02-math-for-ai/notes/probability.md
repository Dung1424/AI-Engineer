> Đọc thêm sau bài chính. Thứ tự học hiện tại xem [mục lục chặng](../README.md).

# Bài 05 — Xác suất: mẫu số thay đổi khi biết thêm thông tin

**Câu hỏi của bài:** vì sao “phát hiện được phần lớn spam” không đồng nghĩa “thư bị đánh dấu gần như chắc là spam”? Cần phân số và tỷ lệ; chưa cần đạo hàm.

## Học bài này đến đâu

Cần hiểu tỷ lệ là “bao nhiêu trong nhóm nào”. Lượt đầu học mục 1–5 và làm luồng cảnh báo. Lượt sau mới đi vào độc lập, phân phối và kỳ vọng ở mục 6–8 để không trộn quá nhiều khái niệm.

| Phần cần học | Kết quả phải tự làm được | Dùng khi nào |
| --- | --- | --- |
| Biến cố, giao, bù | Chỉ ra nhóm đang đếm và kiểm tra tổng xác suất. | Biến câu hỏi thành một tỷ lệ có nghĩa. |
| Có điều kiện và Bayes | Tự chọn mẫu số, đảo điều kiện bằng các tỷ lệ đủ thông tin. | Hiểu cảnh báo đúng trong nhóm nhận cảnh báo. |
| Độc lập | Phân biệt “không ảnh hưởng xác suất” với “không cùng xảy ra”. | Quyết định có được nhân các xác suất riêng không. |
| Phân phối và kỳ vọng | Nêu mô hình phù hợp giả định nào, đọc được trung bình theo xác suất. | Mô tả các kết quả có thể xảy ra và mức không chắc chắn. |

Bài này chưa yêu cầu huấn luyện bộ phân loại xác suất, hiệu chuẩn điểm số hay tự tối ưu ngưỡng sản phẩm. Bạn đang học cách diễn giải các con số một cách đúng nhóm.

## 1. Kết quả, biến cố và nhóm đang xét

Tung một con xúc xắc cân bằng có sáu kết quả 1–6. Biến cố A “ra số chẵn” gồm {2,4,6}. Vì sáu mặt đồng khả năng, P(A)=3/6=1/2. Cách “đếm kết quả thuận lợi chia tổng kết quả” này đòi hỏi các kết quả cơ bản đồng khả năng; không thể áp dụng nguyên xi cho xúc xắc bị lệch.

P(A) nằm từ 0 đến 1. Biến cố chắc chắn có xác suất 1; biến cố không thể xảy ra có xác suất 0. Biến cố bù “không A” có P(không A)=1−P(A).

Trong bảng dữ liệu, lấy ngẫu nhiên đều một hàng thì tỷ lệ hàng thuộc A cũng là xác suất A trong chính bảng đó. Muốn dùng tỷ lệ đó để ước lượng tương lai còn phải xét dữ liệu có đại diện và điều kiện có thay đổi không.

## 2. Cùng một bảng, ba câu hỏi khác nhau

Có 100 email đã biết nhãn thật và kết quả đánh dấu:

| Thực tế | Bị đánh dấu | Không bị đánh dấu | Tổng |
| --- | --- | --- | --- |
| Spam | 40 | 20 | 60 |
| Thư thường | 10 | 30 | 40 |
| Tổng | 50 | 50 | 100 |

Chọn ngẫu nhiên một email. A là “spam”, B là “bị đánh dấu”.

P(A)=60/100=0.6: xét toàn bộ email. P(A và B)=40/100=0.4: phải thỏa cả hai điều kiện. Ký hiệu giao A∩B chính là nhóm 40 email nằm ở ô chung.

Bây giờ biết email đã bị đánh dấu. Ta chỉ còn xét nhóm B gồm 50 email, trong đó 40 spam:

$$
P(A\mid B)=\frac{40}{50}=0.8.
$$

Dấu gạch đứng đọc là “biết rằng”. Nếu đảo câu hỏi, biết email là spam thì chỉ xét 60 spam, trong đó 40 bị đánh dấu:

$$
P(B\mid A)=\frac{40}{60}=\frac23.
$$

Hai câu dùng cùng tử số 40 nhưng khác mẫu số. Thay xác suất có điều kiện này bằng xác suất đảo ngược là một lỗi về câu hỏi, không phải lỗi tính chia.

## 3. Suy ra công thức xác suất có điều kiện

Từ cách đếm, số phần tử thuộc cả A,B chia số thuộc B là:

$$
\frac{40}{50}=\frac{40/100}{50/100}
=\frac{P(A\cap B)}{P(B)}.
$$

Vì vậy định nghĩa $P(A\mid B)=P(A\cap B)/P(B)$ khi P(B)>0. Thông tin B thu hẹp nhóm đang xét, nên phải chuẩn hóa lại theo kích thước nhóm mới.

Không dùng công thức này khi P(B)=0. Với xác suất liên tục có các cách định nghĩa điều kiện phức tạp hơn, nhưng chúng nằm ngoài bài này.

## 4. Bayes xuất phát từ cùng một nhóm giao

Nhóm A∩B có thể viết theo hai cách:

$$
P(A\cap B)=P(B\mid A)P(A)=P(A\mid B)P(B).
$$

Chia hai vế thích hợp cho P(B), ta có Bayes:

$$
P(A\mid B)=\frac{P(B\mid A)P(A)}{P(B)}.
$$

Bayes không thêm dữ kiện mới; nó sắp xếp lại các đại lượng để đổi hướng điều kiện. Nếu chỉ biết P(B|A) mà không biết các tỷ lệ còn lại, chưa đủ để tính P(A|B).

Mẫu số P(B) gồm hai nhóm không chồng nhau: spam bị đánh dấu và thư thường bị đánh dấu. Vì A và không A phủ hết các email:

$$
P(B)=P(B\mid A)P(A)+P(B\mid\text{không }A)P(\text{không }A).
$$

Trong bảng: P(A)=0.6; P(B|A)=2/3; P(B|không A)=10/40=0.25. Nhân và cộng:

$$
P(A\mid B)=\frac{(2/3)\times0.6}
{(2/3)\times0.6+0.25\times0.4}
=\frac{0.4}{0.5}=0.8.
$$

Tên dùng trong code: `prior` là P(A) trước khi biết B; `likelihood` là P(B|A); `false_positive_rate` là P(B|không A); `posterior` là P(A|B) sau khi biết B. “Likelihood” ở đây chỉ đại lượng có điều kiện cụ thể này, chưa bàn hàm likelihood tổng quát của thống kê.

## 5. Tại sao sự kiện hiếm dễ tạo kết luận ngược trực giác

Xét một bộ phát hiện khác, bắt đúng 90% spam và đánh dấu nhầm 10% thư thường. Nếu trong 1,000 thư chỉ 1% là spam:

| Nhóm thật | Số thư | Bị đánh dấu |
| --- | --- | --- |
| Spam | 10 | 10×0.9=9 |
| Thư thường | 990 | 990×0.1=99 |

Trong 108 thư bị đánh dấu, chỉ 9 là spam. Posterior=9/108=1/12≈8.33%. Dù tỷ lệ bắt đúng cao, nhóm thư thường quá đông nên số báo nhầm lớn hơn số báo đúng.

Giữ nguyên bộ phát hiện nhưng spam chiếm 50% trong 1,000 thư thì có 450 báo đúng, 50 báo nhầm, posterior=90%. Khác biệt đến từ prior. Các số đếm là minh họa tỷ lệ; dữ liệu thật phải đo các tỷ lệ đó và kiểm tra tính phù hợp.

![Cùng tỷ lệ phát hiện và báo nhầm nhưng tỷ lệ cảnh báo đúng thay đổi theo prior](../figures/bayes_base_rate.png)

Thanh màu chỉ gồm các thư bị đánh dấu, không phải toàn bộ 1,000 thư. Phần màu cam có thể chiếm phần lớn cảnh báo khi spam hiếm, dù chỉ 10% thư thường bị báo nhầm.

## 6. Độc lập khác với loại trừ nhau

A,B độc lập nếu biết B không đổi xác suất A; với P(B)>0, P(A|B)=P(A), tương đương P(A∩B)=P(A)P(B). Hai lần tung xu độc lập có thể cùng ngửa.

Hai biến cố loại trừ nhau không thể đồng thời xảy ra, ví dụ cùng một lần tung ra ngửa và ra sấp. Nếu cả hai có xác suất dương, chúng không độc lập: biết đã ngửa thì xác suất sấp thành 0.

Nhân hai xác suất riêng chỉ được dùng cho xác suất giao khi có độc lập. Tổng quát cần P(A∩B)=P(A)P(B|A).

## 7. Phân phối là cách xác suất được rải trên các giá trị

Một **biến ngẫu nhiên** gắn kết quả với con số. Ví dụ một lần tung xu: đặt 1 nếu ngửa, 0 nếu sấp. Phân phối Bernoulli cho P(1)=p, P(0)=1−p.

Tung ba lần độc lập, cùng p=0.5. Muốn đúng hai lần ngửa có ba thứ tự: NNS, NSN, SNN. Mỗi thứ tự xác suất 0.5³=0.125; cộng ba trường hợp loại trừ nhau được 0.375.

Với n lần và đúng k thành công, có $\binom nk=n!/[k!(n-k)!]$ cách chọn vị trí thành công. Dấu ! là giai thừa: 3!=3×2×1=6 và quy ước 0!=1. Vì mỗi thứ tự có cùng xác suất pᵏ(1−p)ⁿ⁻ᵏ:

$$
P(K=k)=\binom nk p^k(1-p)^{n-k}.
$$

Đó là phân phối Binomial. Cần số lần cố định, các lần độc lập và cùng p. Lấy đồ vật không hoàn lại hoặc xác suất thay đổi qua mỗi lần thường không thỏa mô hình này.

Phân phối chuẩn là một họ phân phối liên tục hình chuông, xác định bởi mean μ và độ lệch chuẩn σ>0. Với biến liên tục, xác suất được tính cho khoảng bằng diện tích dưới đường mật độ; chiều cao đường cong tại một điểm không phải xác suất của chính điểm đó. Không mặc định dữ liệu nào cũng chuẩn, và chưa cần tích phân ở bài này.

## 8. Kỳ vọng nối phân phối với trung bình

Nếu biết các giá trị có thể xảy ra và xác suất của chúng, **kỳ vọng** là trung bình có trọng số theo xác suất. X nhận các giá trị v₁,…,vₖ với xác suất p₁,…,pₖ, tổng xác suất bằng 1, thì:

$$
E[X]=\sum_{j=1}^{k}p_jv_j.
$$

E không phải một kết quả chắc chắn sẽ xảy ra. Với Bernoulli p=0.2, kỳ vọng=0×0.8+1×0.2=0.2 dù một lần thử chỉ có thể cho 0 hoặc 1. Trong nhiều lần độc lập cùng phân phối, trung bình thực nghiệm có xu hướng gần kỳ vọng; vài lần thử vẫn có thể lệch nhiều.

Phương sai của phân phối là kỳ vọng bình phương độ lệch khỏi kỳ vọng. Trong ví dụ này: (0−0.2)²×0.8+(1−0.2)²×0.2=0.16. Với hai giá trị 0,2 đồng xác suất của bài thống kê, kỳ vọng là 1 và phương sai là 1. Nếu các giá trị có xác suất khác nhau, không thể lấy trung bình không trọng số của các giá trị phân biệt rồi coi đó là kỳ vọng.

Như vậy mean của một tập quan sát và kỳ vọng của một phân phối liên quan nhau nhưng không đồng nhất: một bên tính từ mẫu đã có, bên kia tính từ mô hình xác suất đang giả định. Ước lượng từ dữ liệu là cầu nối giữa chúng.

## Luồng ứng dụng — Cảnh báo spam đi tới bước xử lý nào

**Việc cần làm:** hệ thống đã có một bộ đánh dấu spam. Ta muốn biết các cảnh báo đáng tin tới đâu để quyết định cần người kiểm tra hay có thể xét tự động xử lý theo một chính sách giả định.

**Bước 1 — Có kết quả đánh dấu, sau đó có nhãn thật.** Bảng 100 email ở mục 2 cho 40 cảnh báo đúng, 10 cảnh báo nhầm, 20 spam bị bỏ sót và 30 thư thường không bị cảnh báo. Các con số cần nhãn thật; không thể chỉ nhìn số cảnh báo rồi suy ra độ đúng.

**Bước 2 — Chọn câu hỏi ứng với hành động.** Nếu muốn biết bỏ sót bao nhiêu spam, xét 60 spam thật: phát hiện 40/60. Nếu sắp xử lý nhóm nhận cảnh báo, xét 50 thư bị đánh dấu: có 40/50=0.8 thực sự là spam. Hai tỷ lệ phục vụ hai câu hỏi khác nhau.

**Bước 3 — Tính lại bằng Bayes để thấy luồng dữ kiện.** prior=0.6; detection_rate=2/3; false_positive_rate=0.25. Xác suất một thư bị đánh dấu là (2/3)×0.6+0.25×0.4=0.5. Phần vừa spam vừa bị đánh dấu là 0.4; chia 0.4/0.5 được posterior=0.8.

**Bước 4 — Đặt kết quả vào một quy tắc minh họa.** Giả sử quy tắc yêu cầu tỷ lệ cảnh báo đúng của nhóm ít nhất 90% trước khi xem xét xử lý tự động. Bộ dữ liệu cho 80%, nên ví dụ chuyển sang kiểm tra thủ công. Ngưỡng 90% là giả định để hiểu đường đi từ thống kê tới hành động, không phải ngưỡng chuẩn cho mọi hệ thống.

**Bước 5 — Hiểu đúng phạm vi con số.** 0.8 là tỷ lệ của nhóm bị cảnh báo trong bộ đang xét. Nó không cho phép gán mọi email riêng lẻ xác suất 80%, cũng không bảo đảm tương lai giữ cùng tỷ lệ. Dữ liệu, phân nhóm và tỷ lệ spam thay đổi thì phải đo lại; phần hiệu chuẩn điểm model sẽ học sau.

```bash
python 04-probability/case_study.py
```

Bạn cần thấy posterior=0.8 và kết quả kiểm tra thủ công. Sau đó thay số cảnh báo nhầm từ 10 thành 30, giữ ba ô còn lại: tự tính lại các nhóm và dự đoán posterior giảm còn 40/70≈0.571429. Đừng giữ prior cũ khi chính bảng đếm đã thay đổi.

## Dừng lại để tự giải thích

Một model phát hiện được 90% trường hợp có bệnh có đủ để kết luận người nhận cảnh báo có 90% khả năng bị bệnh không? Cần thêm đại lượng nào? Vì sao hai lần tung xu độc lập khác với hai mặt loại trừ nhau của cùng một lần tung?

## Tự làm trước khi code

Làm bài 05 trong [WORKBOOK.md](../WORKBOOK.md), luôn ghi bằng lời nhóm nằm ở mẫu số:

```bash
python 04-probability/example.py
python check_exercises.py --module 04
```

Hoàn thành `conditional_probability`, `bayes_posterior`, `binomial_probability`. Kiểm tra miền đầu vào theo docstring; không gán kết quả tùy ý khi mẫu số bằng 0. [Đáp án code](../04-probability/solutions.py) · [Tiếp bài 06 — Đạo hàm](../05-calculus/README.md).
