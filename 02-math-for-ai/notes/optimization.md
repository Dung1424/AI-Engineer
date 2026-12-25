> Đọc thêm sau bài chính. Thứ tự học hiện tại xem [mục lục chặng](../README.md).

# Bài 07 — Gradient descent: biến độ nhạy thành bước học

**Câu hỏi của bài:** gradient cho biết độ nhạy, nhưng sửa tham số thế nào để model học được? Bạn sẽ tính tay một bước, hiểu giới hạn của bước đó rồi viết vòng lặp.

## Học bài này đến đâu

Cần tự tính được MSE và hai gradient. Học một bước trước, sau đó ghép vòng lặp, rồi tách rõ fit với việc dùng model đã fit. Có hai luồng chạy: `run.py` dùng bài tự làm trên đường thẳng đơn giản; `case_study.py` minh họa trọn luồng trên dữ liệu suất ăn.

| Phần cần học | Kết quả phải tự làm được | Dùng khi nào |
| --- | --- | --- |
| Bước cập nhật và learning rate | Tính tham số mới, đo loss lại, nhận ra dao động/phân kỳ. | Sửa tham số theo gradient. |
| Vòng lặp và lịch sử loss | Biết giá trị nào giữ nguyên, giá trị nào được tính lại và khi nào dừng. | Huấn luyện thay cho thử hệ số thủ công. |
| Train, validation, test | Nêu tập nào được dùng cho fit, lựa chọn và đánh giá cuối. | Tránh chỉnh model theo dữ liệu đang dùng để chấm cuối. |
| Inference | Dùng cùng cách xử lý đầu vào và tham số cố định, không cần y thật. | Đưa model vào chức năng dự báo. |
| Theo dõi sau dự đoán | Ghép dự đoán với kết quả thật khi có để tính lỗi. | Phát hiện sai lệch và quyết định đánh giá/huấn luyện lại. |

Bài này đủ để tự chạy một model tuyến tính nhỏ; chưa đòi hỏi tự chọn bộ tối ưu nâng cao hoặc quy trình triển khai sản phẩm hoàn chỉnh.

## 1. Huấn luyện là tìm tham số trên dữ liệu cố định

Model dự đoán $\hat y=wx+b$. Train cung cấp các cặp x,y. Trong mỗi bước, x,y giữ nguyên; ta tính loss ở w,b hiện tại và thay đổi w,b.

Dùng lại cùng dữ liệu nhiều lần không làm công thức tự thay đổi. Sự thay đổi nằm ở tham số, dẫn đến dự đoán, sai số và gradient mới. “Model học” ở đây có nghĩa cụ thể như vậy.

Mục tiêu đang chọn là giảm MSE trên train. Loss giảm không tự bảo đảm dữ liệu đúng, mô hình phù hợp hay dự đoán ngoài train tốt. Ta tách riêng các câu hỏi đó.

## 2. Vì sao trừ gradient

Xét loss một tham số L(w)=(w−3)², đạo hàm 2(w−3). Nếu w=0, đạo hàm −6; muốn tiến về điểm tốt hơn phải tăng w. Công thức sau làm đúng việc đó:

$$
w_{\text{new}}=w-\eta L'(w).
$$

Với η=0.15, w mới=0−0.15×(−6)=0.9. Loss từ 9 xuống (0.9−3)²=4.41. Nếu w=4, đạo hàm +2 và bước trừ sẽ giảm w về 3.7, cũng tiến gần 3.

η đọc là learning rate, hệ số quyết định độ lớn bước. Nó không phải mức giảm loss cố định. Cùng η nhưng gradient lớn hơn thì bước tham số lớn hơn.

![Một tham số tiến về cực tiểu](../figures/gradient_descent.png)

Ở bài 06 đã có $\Delta L\approx\nabla L\cdot\Delta\theta$. Chọn $\Delta\theta=-\eta\nabla L$ cho xấp xỉ $-\eta\|\nabla L\|^2$. Đó là lý do toán học của hướng trừ: khi gradient khác 0 và bước đủ nhỏ, nó cho hướng giảm. Nó không hứa giảm với mọi η.

## 3. Learning rate lớn hỏng ra sao — tính được chính xác

Vẫn dùng L(w)=(w−3)², bắt đầu w=0:

| η | w sau một bước | Loss mới | Quan sát |
| --- | --- | --- | --- |
| 0.1 | 0.6 | 5.76 | Tiến chậm hơn. |
| 0.6 | 3.6 | 0.36 | Vượt qua 3 nhưng gần hơn. |
| 1 | 6 | 9 | Không cải thiện. |
| 1.1 | 6.6 | 12.96 | Xa hơn, loss tăng. |

Có thể suy ra quy luật cho mọi bước của **riêng loss này**:

$$
w_{\text{new}}-3=(1-2\eta)(w-3).
$$

Sai lệch tới 3 được nhân với 1−2η mỗi bước. Muốn độ lớn sai lệch thu nhỏ, cần |1−2η|<1, tương đương 0<η<1. Với η=1, hệ số −1 làm w qua lại 0 và 6; với η>1, độ lớn sai lệch tăng.

Ngưỡng 1 không áp dụng chung cho mọi bài toán. Nếu nhân loss trên với 100, gradient cũng gấp 100 và ngưỡng η giảm thành 0.01. Thang đo đặc trưng và độ cong loss ảnh hưởng bước an toàn. Đây là lý do không lấy một learning rate rồi mặc định dùng được cho mọi dữ liệu.

## 4. Tính trọn một bước với cả weight và bias

Dữ liệu tự tạo trong [data](../data/README.md) gồm train x=[0,1,2,3], y=[1,3,5,7]. Khởi tạo w=b=0. Dự đoán đều 0, sai số là [−1,−3,−5,−7].

$$
L=(1+9+25+49)/4=21.
$$

Gradient theo w cần lấy error nhân x: [0,−3,−10,−21], tổng −34; nhân 2/4 được −17. Gradient theo b lấy tổng error=−16, nhân 2/4 được −8.

Dùng η=0.05:

$$
w_{\text{new}}=0-0.05(-17)=0.85,
\qquad b_{\text{new}}=0-0.05(-8)=0.4.
$$

Tính lại toàn bộ dự đoán để kiểm chứng:

| x | y thật | 0.85x+0.4 | Sai số mới | Bình phương |
| --- | --- | --- | --- | --- |
| 0 | 1 | 0.4 | −0.6 | 0.36 |
| 1 | 3 | 1.25 | −1.75 | 3.0625 |
| 2 | 5 | 2.1 | −2.9 | 8.41 |
| 3 | 7 | 2.95 | −4.05 | 16.4025 |

MSE mới=28.235/4=7.05875. Loss giảm là kết quả kiểm chứng được, không chỉ suy đoán từ việc “đã trừ gradient”. Bước sau phải tính gradient bằng cặp tham số mới.

Cả grad_weight và grad_bias ở bước đầu đều dùng w=b=0. Nếu cập nhật w rồi tính lại grad_bias bằng w mới, bạn đang làm một thuật toán cập nhật lần lượt khác, không còn cùng bước gradient descent được định nghĩa ở đây.

## 5. Một vòng lặp cần lưu điều gì

Đầu tiên lưu loss tại tham số khởi tạo. Mỗi bước làm lần lượt: dự đoán bằng tham số hiện tại; tính error; tính hai gradient từ cùng tham số đó; cập nhật cả hai; tính và lưu loss mới.

Nếu chạy 800 bước thì `loss_history` có 801 giá trị, bao gồm bước 0. Nếu chỉ lưu gradient hay tham số cuối, rất khó biết model đã tiến bộ đều, dao động hay phân kỳ.

Bài này dùng **batch gradient descent**: mỗi bước tính trên toàn bộ train. Một **epoch** là một lượt đi qua toàn bộ train, nên ở bài này mỗi bước tương ứng một epoch. Với mini batch, một epoch có nhiều bước; hai khái niệm không còn đồng nhất. Mini batch và stochastic gradient descent sẽ học trong chặng sau.

Loss theo bước là một lát cắt của quá trình học; nó không phải toàn bộ bề mặt loss theo hai tham số. Một đường loss đi xuống không cho thấy tất cả cặp w,b chưa từng ghé qua.

![Hành trình trong không gian tham số và loss theo bước trên cùng dữ liệu](../figures/loss_landscape.png)

Hình trái có trục là weight và bias. Mỗi đường xám nối các cặp tham số có cùng MSE, giống đường đồng mức trên bản đồ; số in trên đường là MSE. Đường xanh ghi các cặp được ghé qua trong 40 bước với η=0.05. Hình phải dùng trục ngang là số bước, chỉ vẽ loss tại các cặp đó. Dấu sao là cực tiểu (2,1); 40 bước đã tiến gần hơn nhưng chưa có nghĩa bằng chính xác điểm đó.

## 6. Vì sao một mẫu có thể học khớp mà chưa biết được quy luật

Với đúng một mẫu x=2,y=5, mọi cặp thỏa 2w+b=5 đều dự đoán đúng: (w=2,b=1), (w=1,b=3), (w=0,b=5). Loss bằng 0 nhưng chưa xác định duy nhất đường thẳng; các đường này dự đoán khác nhau tại x=3.

Trong bộ train cuối chặng có nhiều x khác nhau và y đúng đường thẳng 2x+1, ta có đủ ràng buộc để xác định w,b. Dữ liệu thực có nhiễu thường không có một đường thẳng đi qua mọi điểm, nên không nên mong MSE luôn về 0.

Gradient nhỏ có thể gợi ý đang gần điểm dừng, nhưng cũng có thể chịu ảnh hưởng của thang đo hoặc vấn đề số học. Hết số bước chỉ là hết ngân sách chạy. Các tiêu chí đó đều cần đối chiếu loss, dữ liệu và mục tiêu đánh giá.

## 7. Chạy project và đọc kết quả

Hoàn thành `predict`, `mean_squared_error`, `fit_linear_regression` trong `exercises.py`. Hàm fit trả dict gồm `weight`, `bias`, `loss_history`. Không sửa đầu vào, không gọi sklearn/PyTorch học thay.

Từ thư mục `02-math-for-ai`, chạy:

```bash
python 06-optimization-and-ml/run.py
python check_exercises.py --module 06
```

Ban đầu runner báo `CHƯA XONG`. Sau khi tự thử, chạy tham khảo để đối chiếu:

```bash
python 06-optimization-and-ml/run.py --source solutions
```

Mặc định 800 bước, η=0.05, tham số tiến gần w=2,b=1 và dự đoán tại x=6 gần 13. Kết quả được ghi vào `outputs/linear-regression/`:

| File | Câu hỏi giúp kiểm tra |
| --- | --- |
| `report.json` | Tham số cuối và MSE train/test là bao nhiêu? |
| `predictions.csv` | Mẫu nào đang dự đoán cao/thấp và bao nhiêu? |
| `loss_history.csv` | Loss trước học và sau từng bước ra sao? |
| `loss_curve.png` | 60 bước cập nhật đầu có giảm hoặc dao động không? |
| `fit_curve.png` | Đường dự đoán nằm thế nào so với dữ liệu? |

Hai điểm test x=[4,5] được giữ riêng, không dùng trong fit. Không chỉnh learning rate liên tục bằng kết quả test rồi vẫn coi đó là đánh giá độc lập. Chặng 3 sẽ có validation và cách đánh giá đầy đủ hơn.

## Luồng ứng dụng — Học hệ số, kiểm tra rồi phục vụ dự báo mới

**Bước 1 — Chia dữ liệu trước fit.** CSV suất ăn có train ba ngày x=[1,2,3], y=[3,5,8]; validation một ngày (4,10); test hai ngày x=[5,6], y=[13,15]. Model ở luồng này chỉ dùng `table_count`; cột đơn giao được cố ý bỏ qua để đối chiếu với bài 03. Dữ liệu dùng số đếm thô, không nối trực tiếp với vector chuẩn hóa ở bài 04.

**Bước 2 — Khởi tạo rồi lặp trên train.** w=b=0, learning_rate=0.05. Lặp 3,000 lần: dự đoán, tính sai số, tính hai gradient, cập nhật cả hai, đo loss mới. Validation/test không tham gia bất kỳ phép tính gradient nào. Số bước và learning rate được chọn trước cho minh họa này.

**Bước 3 — Đọc model học được.** Kết quả gần w=2.5,b=1/3. Trên train, dự đoán khoảng [2.833333,5.333333,7.833333], MSE=1/18≈0.055556. Model cân bằng sai số giữa các ngày; không đi qua chính xác mọi điểm vì ba cặp không nằm trên cùng một đường thẳng theo riêng x.

**Bước 4 — Giữ model cố định để đánh giá.**

| Tập | Đầu vào x | Dự đoán gần đúng | Giá trị thật | MSE gần đúng |
| --- | --- | --- | --- | --- |
| Validation | [4] | [10.333333] | [10] | 0.111111 |
| Test | [5,6] | [12.833333,15.333333] | [13,15] | 0.069444 |

Ở dự án có nhiều cấu hình, validation giúp lựa chọn. Sau khi chốt, test được dùng đánh giá cuối; nếu cứ điều chỉnh theo test, nó đã tham gia lựa chọn. Luồng này chỉ có một cấu hình cố định và không sửa gì sau khi đọc test. Một hoặc hai mẫu đánh giá ở đây chỉ đủ để nhìn phép tính, chưa đủ kết luận hiệu quả thực tế.

**Bước 5 — Inference, tức dùng model để dự đoán.** Ngày mới có 7 bàn. Tính 2.5×7+1/3≈17.833333 suất. Ở đây không cần y thật, không tính gradient và không cập nhật tham số. Số dự báo có thể không nguyên; cách quy đổi sang số suất chuẩn bị là quy tắc vận hành riêng.

**Bước 6 — Khép vòng khi có kết quả thật.** Lưu mã ngày, dữ liệu đầu vào, phiên bản model và dự báo. Khi ghi nhận số suất thật, ghép đúng ngày để tính sai số. Nếu muốn học lại, cần một lần fit/đánh giá có chủ đích; việc gọi hàm dự đoán không tự làm model học thêm.

```bash
python 06-optimization-and-ml/case_study.py
```

Bạn cần thấy các tham số, metric và dự báo mới gần bảng trên. Sau đó thêm ngày có cùng số bàn nhưng nhiều đơn giao hơn vào phần phân tích: model một đầu vào không thể phản ứng với biến mà nó không nhận. Cần xem xét đặc trưng và dữ liệu, không chỉ tăng số bước học.

Luồng này minh họa một vòng có train. Luồng tìm kiếm ở bài 02 có thể dùng biểu diễn và phép so sánh cố định mà không tự huấn luyện model; xác suất ở bài 05 cũng có thể là cách đọc kết quả đánh giá của hệ thống khác.

## Dừng lại để tự giải thích

Tại sao trừ số âm lại giúp tăng tham số đúng hướng? Vượt qua cực tiểu có luôn thất bại không? Vì sao η=0.05 chạy được trên bộ này chưa đủ để khuyên dùng cho bộ bất kỳ? Loss=0 trên một mẫu có nghĩa đã tìm đúng quy luật không?

## Tự làm trước khi code

Làm bài 07 trong [WORKBOOK.md](../WORKBOOK.md), tính lại bước đầu không nhìn bảng. Sau đó thử `--learning-rate 0.005 --steps 20`, ghi loss trước/sau và so với mặc định. Chỉ thay một yếu tố mỗi lần. Dữ liệu và learning rate có thể khiến loss tăng; không sửa lịch sử để nó trông như đang giảm.

Bạn hoàn thành khi tự giải thích được cả bước toán lẫn file kết quả. **Đáp án code** (mở tab *Thực hành & đáp án* ngay trong bài) · [Chặng 3 — Machine Learning](../../03-machine-learning/README.md).
