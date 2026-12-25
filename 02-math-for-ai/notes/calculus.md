> Đọc thêm sau bài chính. Thứ tự học hiện tại xem [mục lục chặng](../README.md).

# Bài 06 — Đạo hàm: đổi một chút thì kết quả đổi bao nhiêu

**Câu hỏi của bài:** nếu model đang sai, làm sao biết nên tăng hay giảm một tham số? Bài này suy ra gradient từ phép thay đổi nhỏ, rồi dùng chain rule để tổ chức phép tính.

## Học bài này đến đâu

Cần hiểu hàm số và MSE. Học tỷ lệ thay đổi và giới hạn ở mục 1–2; phân biệt biến đang xét và suy ra gradient ở mục 3–6; sau đó đối chiếu bằng sai phân ở mục 7–8.

| Phần cần học | Kết quả phải tự làm được | Dùng khi nào |
| --- | --- | --- |
| Đạo hàm một biến | Từ một bước thay đổi nhỏ, giải thích đạo hàm dự báo thay đổi đầu ra ra sao. | Hiểu độ nhạy tại một điểm. |
| Đạo hàm riêng | Chỉ rõ biến thay đổi và các biến giữ cố định. | Biết tác động của từng tham số model lên loss. |
| Chain rule | Viết chuỗi phụ thuộc và nhân các độ nhạy, cộng các nhánh nếu cần. | Tính gradient xuyên qua các phép toán của model. |
| Gradient MSE | Tính từ từng mẫu rồi lấy trung bình đúng quy ước loss. | Đề xuất hướng sửa các tham số. |
| Kiểm tra số | So với sai phân và phân biệt xấp xỉ với đạo hàm chính xác. | Phát hiện công thức/code gradient sai. |

Đạo hàm cung cấp độ nhạy, chưa tự quyết định bước sửa lớn bao nhiêu. Learning rate và vòng lặp là phần bài 07.

## 1. Tốc độ thay đổi trung bình chưa phải tại một điểm

Với f(x)=x², từ x=3 đến x=4, f tăng từ 9 lên 16. Tỷ lệ tăng trung bình là (16−9)/(4−3)=7. Nhưng đoạn từ 3 đến 3.1 cho (9.61−9)/0.1=6.1. Đường cong không có cùng độ dốc ở mọi chỗ.

Muốn biết độ dốc **ngay gần x=3**, thu nhỏ khoảng xét:

| Bước h | f(3+h) | Mức tăng f | Chia cho h |
| --- | --- | --- | --- |
| 1 | 16 | 7 | 7 |
| 0.1 | 9.61 | 0.61 | 6.1 |
| 0.01 | 9.0601 | 0.0601 | 6.01 |
| 0.001 | 9.006001 | 0.006001 | 6.001 |

Các tỷ lệ tiến gần 6. **Đạo hàm** là giới hạn tỷ lệ thay đổi khi h tiến đến 0, nếu giới hạn tồn tại:

$$
f'(x)=\lim_{h\to0}\frac{f(x+h)-f(x)}{h}.
$$

Không thay h=0 vào phép chia. Giới hạn nói về giá trị mà các tỷ lệ với h khác 0 tiến đến khi khoảng xét ngày càng nhỏ.

![Đường nối hai điểm, tiếp tuyến và tỷ lệ thay đổi khi thu nhỏ bước h](../figures/derivative.png)

Đường nối x=3 với x=4 có độ dốc 7; tiếp tuyến tại x=3 có độ dốc 6. Hình bên phải cho thấy tỷ lệ tiến về 6 khi h tiến về 0. Trục h dùng thang log để đọc được cả bước 1 và 0.001; đi sang trái là thu nhỏ h.

## 2. Tự suy ra đạo hàm x²

Khai triển bình phương:

$$
\frac{(x+h)^2-x^2}{h}
=\frac{x^2+2xh+h^2-x^2}{h}=2x+h.
$$

Khi h→0, phần h mất dần, còn 2x. Vậy f'(x)=2x; tại x=3 đạo hàm là 6. Công thức này là kết quả của phép biến đổi, không cần học thuộc mà không biết xuất xứ.

Cách dùng: với thay đổi δ đủ nhỏ, f(x+δ)≈f(x)+f'(x)δ. Tại x=3, tăng δ=0.01 thì dự đoán f tăng khoảng 6×0.01=0.06. Mức tăng thật 0.0601; chênh 0.0001 chính là δ² đã bỏ qua.

Đạo hàm dương: tăng x một chút làm f tăng, trong vùng đủ nhỏ. Đạo hàm âm: tăng x một chút làm f giảm. Độ lớn đạo hàm là độ nhạy theo đơn vị x. Nó không phải bản thân giá trị f: f(3)=9 còn f'(3)=6.

![Độ dốc đoạn và giới hạn khi thu nhỏ bước h](../figures/derivative.png)

Ở hình trái, đường thẳng đi qua hai điểm x=3 và x=4 có độ dốc 7. Đường màu cam đi qua (3,9) với độ dốc 6 là **tiếp tuyến**: đường thẳng mô tả xấp xỉ của đường cong ngay gần điểm đó. Nó không cần trùng đường cong ở xa.

Hình phải đọc từ phải sang trái để thu nhỏ h: 1, 0.1, 0.01, 0.001. Các vạch ngang cách đều nhưng h giảm theo tỷ lệ 10 lần; trục này dùng thang log, không phải khoảng cách số học đều. Tỷ lệ thay đổi càng gần 6 khi h nhỏ đi.

## 3. Đang lấy đạo hàm theo đại lượng nào

Trong model, có hai câu hỏi khác nhau:

| Biểu thức | Cho thay đổi | Giữ cố định | Ý nghĩa |
| --- | --- | --- | --- |
| prediction=w*x+b | x | w,b | Dự đoán đổi thế nào giữa các đầu vào lân cận? |
| L(w,b) trên dữ liệu đã cho | w | x,y,b | Loss đổi thế nào nếu sửa trọng số? |
| L(w,b) trên dữ liệu đã cho | b | x,y,w | Loss đổi thế nào nếu sửa bias? |

Huấn luyện quan tâm hai dòng cuối. Đạo hàm prediction theo x bằng w, nhưng đó không phải gradient loss theo w. Nhìn rõ cái gì đang biến thiên trước khi dùng công thức.

## 4. Suy ra gradient một mẫu bằng khai triển

Đặt prediction=wx+b, error e=prediction−y, loss L=e². Giữ x,y,b cố định và tăng w thêm δ. Dự đoán tăng xδ nên error mới e+xδ:

$$
L(w+\delta,b)-L(w,b)
=(e+x\delta)^2-e^2=2ex\delta+x^2\delta^2.
$$

Chia δ rồi cho δ→0, được **∂L/∂w=2ex**. Dấu ∂ nhắc đây là đạo hàm theo một tham số khi các tham số còn lại giữ nguyên.

Tăng b thêm δ làm error tăng δ. Tương tự $(e+\delta)^2-e^2=2e\delta+\delta^2$, suy ra **∂L/∂b=2e**.

Với x=2,y=5,w=1,b=0: prediction=2, error=−3, loss=9. Hai đạo hàm là 2×(−3)×2=−12 và 2×(−3)=−6. Cả hai âm: tăng riêng w hoặc b một chút sẽ giảm loss ở điểm hiện tại.

## 5. Chain rule giúp đọc lại cùng phép tính

Chuỗi phụ thuộc là w → prediction → error → loss. Khi w đổi một chút, prediction đổi khoảng x lần mức đó; error đổi 1 lần mức prediction; loss đổi khoảng 2e lần mức error. Nhân các độ nhạy dọc chuỗi:

$$
\frac{\partial L}{\partial w}
=\frac{\partial L}{\partial e}
\frac{\partial e}{\partial\hat y}
\frac{\partial\hat y}{\partial w}
=2e\times1\times x.
$$

Theo b, mắt xích cuối bằng 1 nên được 2e. Đây là **chain rule**, quy tắc đạo hàm hàm hợp. Những dấu phân số ở đây mô tả quan hệ đạo hàm; không cần coi chúng là phân số thông thường để “rút gọn” một cách tùy ý.

Ví dụ gấp đôi một thay đổi ở mắt xích đầu rồi mắt xích sau nhạy gấp ba thì tác động cuối gấp sáu, trong xấp xỉ cục bộ. Ở mạng nơ ron, backpropagation tổ chức chính việc truyền độ nhạy qua nhiều phép tính; đồ thị có nhiều nhánh thì phải cộng đóng góp từ các nhánh liên quan.

## 6. Nhiều mẫu: vì sao có phép lấy trung bình

Với n mẫu:

$$
L(w,b)=\frac1n\sum_{i=1}^{n}(wx_i+b-y_i)^2.
$$

Đạo hàm của tổng bằng tổng các đạo hàm; hệ số 1/n giữ nguyên. Vì vậy:

$$
\frac{\partial L}{\partial w}=\frac2n\sum_i e_ix_i,
\qquad
\frac{\partial L}{\partial b}=\frac2n\sum_i e_i.
$$

Với x=[1,2], y=[3,5], w=1,b=0:

| Mẫu | Dự đoán | e | 2ex | 2e |
| --- | --- | --- | --- | --- |
| 1 | 1 | −2 | −4 | −4 |
| 2 | 2 | −3 | −12 | −6 |
| Trung bình | | | −8 | −5 |

Loss=(4+9)/2=6.5; gradient theo w là −8, theo b là −5. Nếu chỉ cộng mà không chia n, bạn đã lấy đạo hàm của **tổng bình phương**, khác với MSE; khi tăng số mẫu, độ lớn bước cập nhật cũng thay đổi.

## 7. Gradient là tập hợp các độ nhạy theo tham số

Với hai tham số, gradient là vector ∇L=[∂L/∂w,∂L/∂b]. Khi đổi cả hai một lượng nhỏ Δw,Δb:

$$
\Delta L\approx\frac{\partial L}{\partial w}\Delta w
+\frac{\partial L}{\partial b}\Delta b
=\nabla L\cdot\Delta\theta.
$$

Nó là dot product giữa độ nhạy và thay đổi tham số. Chọn Δθ=−η∇L với η>0, vế phải thành −η‖∇L‖², không dương. Nếu gradient khác 0 thì xấp xỉ này dự báo loss giảm. Vì chỉ là xấp xỉ cục bộ, bước quá lớn vẫn có thể làm loss tăng. Bài 07 sẽ tính cụ thể.

Gradient bằng 0 chưa chứng minh cực tiểu. Với f(x)=−x², đạo hàm tại 0 bằng 0 nhưng đó là cực đại. Với x³, tại 0 cũng đạo hàm 0 mà hàm vẫn đi từ âm sang dương.

## 8. Đối chiếu bằng sai phân, không nhầm với đạo hàm chính xác

Sai phân trung tâm dùng $[f(x+h)-f(x-h)]/(2h)$ để ước lượng đạo hàm. Có thể kiểm tra gradient theo w bằng cách chỉ đổi w±h, giữ b cố định; rồi làm riêng cho b.

h quá lớn gây sai số xấp xỉ; quá nhỏ có thể bị sai số số thực do trừ hai số rất gần nhau. Trong ví dụ nhỏ dùng h=1e−5 để đối chiếu, không xem nó là giá trị tốt nhất cho mọi dữ liệu. Sai phân cần nhiều lần chạy hàm; nó hữu ích kiểm tra, không phải cách hiệu quả để huấn luyện mạng nhiều tham số.

## Luồng ứng dụng — Sửa quy tắc đang dự báo thiếu suất ăn

Dùng lại ba ngày train x=[1,2,3], y=[3,5,8] và quy tắc A của bài 01: w=2,b=1. Ở bước này x,y là dữ liệu cố định; ta chỉ cho phép sửa w,b.

**Bước 1 — Forward, tức tính từ đầu vào đến loss.** Dự đoán [3,5,7], error=[0,0,−1], MSE=1/3. Ngày thứ ba đang bị dự báo thiếu một suất.

**Bước 2 — Tính độ nhạy từng tham số từ sai số.**

| Mẫu | x | error | error×x |
| --- | --- | --- | --- |
| 1 | 1 | 0 | 0 |
| 2 | 2 | 0 | 0 |
| 3 | 3 | −1 | −3 |

Grad_weight=2×(0+0−3)/3=−2. Grad_bias=2×(0+0−1)/3=−2/3. Gradient theo w có thêm x vì đổi w tác động mạnh hơn tới mẫu có x lớn. Theo b, mọi mẫu bị dịch cùng lượng nên không có hệ số x đó.

**Bước 3 — Kiểm chứng trước khi dùng để sửa.** Giữ b=1, tính loss tại w=2±0.00001 rồi lấy sai phân trung tâm; kết quả gần −2. Giữ w=2 và làm tương tự cho b sẽ gần −2/3. Nếu đổi cả w,b trong cùng phép kiểm tra, bạn không còn kiểm tra riêng một đạo hàm.

**Bước 4 — Thử một cập nhật nhỏ.** Lấy learning rate=0.1, w_new=2−0.1×(−2)=2.2; b_new=1−0.1×(−2/3)=1.066667. Cả hai dùng gradient của bộ tham số cũ.

**Bước 5 — Forward lại để xem tác động thật.** Dự đoán mới khoảng [3.266667,5.466667,7.666667]. Sai số [0.266667,0.466667,−0.333333], MSE≈0.133333, thấp hơn 0.333333. Hai mẫu đầu không còn khớp hoàn toàn, nhưng lỗi bình phương trung bình của cả tập tốt hơn. Tối ưu đang xét tổng mục tiêu, không bảo đảm từng mẫu tốt lên sau mọi bước.

```bash
python 05-calculus/case_study.py
```

Tự đổi learning rate thành 1, giữ mọi thứ khác: w_new=4, b_new=1.666667, MSE mới≈20.333333. Gradient không đổi ở điểm khởi đầu; kết quả xấu đi do bước quá lớn. Đây là chỗ độ nhạy được chuyển thành thuật toán tối ưu ở bài tiếp theo.

## Dừng lại để tự giải thích

Tại sao không chia cho h=0? Vì sao gradient w có thêm x còn gradient b thì không? Tại sao phải chỉ rõ tham số giữ nguyên? Gradient bằng 0 có đủ để tuyên bố “học xong” không?

## Tự làm trước khi code

Làm bài 06 trong [WORKBOOK.md](../WORKBOOK.md), bắt đầu từ error chứ chưa nhìn công thức cuối:

```bash
python 05-calculus/example.py
python check_exercises.py --module 05
```

Viết `finite_difference` và `linear_gradients` trong `exercises.py`; đối chiếu từng đạo hàm bằng sai phân. Đầu vào sai shape, không hữu hạn hoặc h không dương phải được từ chối theo docstring. **Đáp án code** (mở tab *Thực hành & đáp án* ngay trong bài) · [Tiếp bài 07 — Gradient descent](../06-optimization-and-ml/README.md).
