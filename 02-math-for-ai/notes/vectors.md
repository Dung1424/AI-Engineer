> Đọc thêm sau bài chính. Thứ tự học hiện tại xem [mục lục chặng](../README.md).

# Bài 02 — Vector: lượng đóng góp, độ dài và hướng

**Câu hỏi của bài:** vì sao model nhân từng cặp số rồi cộng? Và tại sao cùng một cặp vector có thể “gần” theo cách này nhưng “xa” theo cách khác?

## Học bài này đến đâu

Cần biết một mẫu có các đại lượng có thứ tự. Học biểu diễn và cộng/nhân vector ở mục 1–2, tổng đóng góp và độ dài ở mục 3–4, sau đó mới chọn phép đo ở mục 5–6.

| Phần cần học | Kết quả phải tự làm được | Dùng khi nào |
| --- | --- | --- |
| Biểu diễn vector | Xây hai vector theo cùng một thứ tự đặc trưng. | Chuyển một đối tượng thành dữ liệu tính được. |
| Dot product | Chỉ ra đóng góp từng tọa độ và cộng thành một số. | Tính điểm tuyến tính hoặc điểm tương hợp. |
| Norm và khoảng cách | Phân biệt độ dài một vector với khoảng cách hai vector. | Đo độ lớn, độ lệch hoặc chuẩn hóa. |
| Cosine | Chuẩn độ dài rồi so hướng; xử lý vector 0. | Xếp hạng tài liệu hoặc đối tượng theo biểu diễn đã chọn. |

Đếm từ và embedding là hai cách tạo vector khác nhau. Bài này dùng đếm từ để nhìn được từng tọa độ; chưa cần gọi model embedding hay huấn luyện một model tìm kiếm.

## 1. Một số không đủ mô tả một đối tượng

Giả sử mô tả một sản phẩm bằng chiều rộng và chiều cao, theo đúng thứ tự đó. Sản phẩm A=[3,4], B=[1,2]. Hai vị trí là hai **tọa độ** hay hai **đặc trưng**. A có hai chiều vì cần hai con số để mô tả; không phải vì có hai sản phẩm.

Vector là một danh sách có thứ tự được trang bị các phép toán như cộng và nhân với một số. Trong hình học, [3,4] là mũi tên từ gốc (0,0) đến (3,4). Trong dữ liệu, nó là một biểu diễn; ý nghĩa mỗi tọa độ do cách thiết kế dữ liệu quyết định.

Đổi A thành [4,3] là đổi chiều rộng và chiều cao. Ghép dữ liệu mà thứ tự đặc trưng không thống nhất sẽ làm phép tính sai ý nghĩa dù code vẫn chạy.

## 2. Cộng và nhân một số thể hiện điều gì

A+B=[3+1,4+2]=[4,6]. Trên hình, đi theo A rồi dịch chuyển thêm B sẽ đến (4,6). Trong dữ liệu có thể hiểu là cộng các lượng cùng loại theo từng vị trí; chỉ làm nếu ý nghĩa đặc trưng cho phép.

2A=[6,8] kéo dài mũi tên gấp 2, giữ hướng. −A=[−3,−4] đảo hướng. A−B=[2,2] cho sự thay đổi từ B đến A.

Đó là lý do phải cộng theo từng tọa độ: đang gộp những lượng cùng nghĩa, không trộn chiều rộng với chiều cao.

## 3. Dot product bắt đầu từ tổng đóng góp có trọng số

Giả sử điểm của một sản phẩm bằng “chiều rộng nhân hệ số 1, chiều cao nhân hệ số 2”. Với A=[3,4] và weights=[1,2]:

$$
A\cdot weights=3\times1+4\times2=11.
$$

Mỗi tích là đóng góp của một đặc trưng; cộng lại được một điểm. Đây chính là phần nhiều đầu vào của model tuyến tính. Thêm bias 1 thì dự đoán thành 12.

Tổng quát, với hai vector có cùng d tọa độ:

$$
a\cdot b=\sum_{j=1}^{d}a_jb_j.
$$

Hai vector phải cùng chiều vì mỗi tọa độ của a cần hệ số tương ứng ở b. Kết quả là một số, không còn là vector. Với [1,−2,3] và [4,0,−1], dot=4+0−3=1.

Dot product còn có ý nghĩa hình học về hướng, nhưng bản thân nó bị ảnh hưởng bởi độ dài: A·B=11, trong khi (2A)·B=22. Chỉ nhìn dot lớn hơn chưa kết luận hai hướng gần nhau hơn.

## 4. Vì sao độ dài là căn tổng bình phương

Từ (0,0) đến (3,4), đi ngang 3 và dọc 4 tạo một tam giác vuông. Theo định lý Pythagoras, độ dài đường thẳng nối hai đầu có bình phương bằng 3²+4²=25, nên dài 5.

$$
\|a\|_2=\sqrt{\sum_{j=1}^{d}a_j^2}.
$$

Dấu hai gạch đọc là norm; chỉ số 2 chỉ loại độ dài Euclidean đang dùng. Trong nhiều chiều, mở rộng cùng quy tắc cộng bình phương các thành phần. [−3,−4] cũng dài 5; độ dài không giữ dấu hay hướng. Vector toàn 0 có norm=0.

Khoảng cách hai điểm là norm của hiệu: giữa A=[3,4] và B=[1,2] là norm([2,2])=√8≈2.828. Độ dài A và khoảng cách A đến B là hai câu hỏi khác nhau.

Nếu một tọa độ đo bằng đồng, tọa độ khác đo bằng tuổi, đổi đồng sang triệu đồng sẽ làm độ dài thay đổi mạnh. Ý nghĩa hình học phụ thuộc thang đo đặc trưng; chuẩn hóa dữ liệu ở bài thống kê sẽ xử lý một phần vấn đề này.

## 5. Cosine bỏ độ dài bằng cách nào

Chia một vector khác 0 cho norm của nó tạo một **vector đơn vị**, dài 1. Với A=[3,4], A/5=[0.6,0.8]. Kiểm tra: √(0.6²+0.8²)=1. B=[1,2] trở thành [1/√5,2/√5].

Dot của hai vector đã chuẩn về độ dài 1 là:

$$
\left(\frac{a}{\|a\|}\right)\cdot
\left(\frac{b}{\|b\|}\right)
=\frac{a\cdot b}{\|a\|\|b\|}.
$$

Đây là cosine similarity. Trong hình học Euclidean, biểu thức này bằng cos của góc θ giữa hai vector. Có thể thấy mối liên hệ bằng hai cách tính cùng một khoảng cách:

$$
\|a-b\|^2=\|a\|^2+\|b\|^2-2(a\cdot b)
$$

khi khai triển từng tọa độ; còn định lý cosine của tam giác cho cùng vế trái bằng $\|a\|^2+\|b\|^2-2\|a\|\|b\|\cos\theta$. So hai vế suy ra dot=norm_a×norm_b×cosθ. Chưa cần thuộc định lý cosine để dùng phép chuẩn hóa ở trên.

![Độ dài và hướng của hai vector](../figures/vectors.png)

Với A,B, cosine=11/(5√5)≈0.983870. Giá trị gần 1 cho biết góc giữa hai vector nhỏ. Nó không có nghĩa “xác suất giống nhau là 98.387%”.

| Vector so với A=[3,4] | Dot với A | Cosine | Ý nghĩa hình học |
| --- | --- | --- | --- |
| [6,8] | 50 | 1 | Cùng hướng, dài gấp đôi. |
| [4,−3] | 0 | 0 | Vuông góc. |
| [−3,−4] | −25 | −1 | Ngược hướng. |

Cosine với vector 0 không xác định vì chia cho 0. Không được tự gán 0 rồi hiểu là vuông góc.

## 6. Chọn phép đo là chọn thông tin cần giữ

A=[3,4] và C=[6,8] có cosine 1 nhưng cách nhau 5 đơn vị. Nếu quan tâm tỷ lệ hai thuộc tính, cùng hướng có thể hữu ích. Nếu quan tâm kích thước vật thể, khác biệt gấp đôi rất quan trọng.

Trong tìm kiếm embedding, cosine thường được dùng để so hướng biểu diễn. Chất lượng ngữ nghĩa còn tùy model và dữ liệu. Cosine cao không tự bảo đảm hai câu cùng đúng hay hai ảnh hoàn toàn giống nhau. Dot cũng được dùng trong một số hệ thống khi độ lớn biểu diễn mang thông tin cần giữ.

## Luồng ứng dụng — Từ truy vấn đến danh sách tài liệu

**Việc cần làm:** người dùng gõ một truy vấn, hệ thống sắp tài liệu gần truy vấn lên trước. Ở bài này dùng từ điển cố định `[python, data, cooking]`; mỗi tọa độ là số lần xuất hiện từ tương ứng, sau khi chuyển chữ thường và tách bằng khoảng trắng.

**Bước 1 — Tạo cùng một biểu diễn cho cả hai phía.** Truy vấn `python data` thành q=[1,1,0]. Tài liệu `python data python data` thành [2,2,0]. Tài liệu `python` thành [1,0,0]. Tài liệu `cooking cooking cooking` thành [0,0,3]. Tiêu đề chỉ để hiển thị, phần văn bản mẫu mới được đếm.

**Bước 2 — Tính điểm từng cặp truy vấn/tài liệu.**

| Tài liệu | Dot với q | Norm tài liệu | Cosine |
| --- | --- | --- | --- |
| Python và dữ liệu | 4 | √8 | 4/(√2×√8)=1 |
| Cú pháp Python | 1 | 1 | 1/√2≈0.707107 |
| Nấu ăn | 0 | 3 | 0 |

Tài liệu đầu có số từ gấp đôi truy vấn nhưng cùng tỷ lệ, nên cosine vẫn 1. Dot giữ ảnh hưởng số lần lặp từ; cosine bỏ độ lớn tổng thể để nhìn hướng trong cách biểu diễn này.

**Bước 3 — Sắp theo điểm và lấy kết quả.** Sắp giảm dần được tài liệu Python và dữ liệu, cú pháp Python, rồi nấu ăn. Ví dụ chỉ đưa kết quả đầu lên giao diện. Một ứng dụng có thể lấy top-k, nhưng số k và quy tắc không có kết quả phải được chọn theo nhu cầu.

**Bước 4 — Xử lý đầu vào không đủ thông tin.** Truy vấn `hello` thành vector 0 vì từ này không nằm trong từ điển. Không tính cosine và không trả tùy tiện một tài liệu “gần nhất”; luồng ví dụ báo cần xử lý truy vấn này riêng.

**Bước 5 — Hiểu giới hạn của kết quả.** Cách đếm này không hiểu đồng nghĩa, thứ tự câu hay phủ định. Ví dụ các cách nói khác nhau về cùng chủ đề có thể không trùng từ. Khi dùng embedding, thay bước tạo vector bằng model phù hợp; phần tính điểm/xếp hạng vẫn cần kiểm tra chất lượng trên truy vấn thật. Cosine cao không chứng minh nội dung đúng.

```bash
python 02-linear-algebra/case_study.py
```

Kết quả cần đối chiếu là [1,0.707107,0] theo thứ tự trên. Tự đổi truy vấn trong lời gọi `run_case()` thành `cooking`, rồi `hello`: dự đoán tài liệu đứng đầu hoặc nhánh lỗi trước khi chạy. Nếu chỉ đổi thứ tự từ điển ở một phía, bạn đang ghép những tọa độ khác nghĩa.

## Dừng lại để tự giải thích

Tại sao dot ra một số? Vì sao nhân A với số dương làm dot thay đổi nhưng cosine không đổi? Vì sao hai vector vuông góc có thể đều khác 0? Có thông tin nào mất đi khi chỉ giữ hướng?

## Tự làm trước khi code

Làm bài 02 trong [WORKBOOK.md](../WORKBOOK.md). Tự tính [1,0] với [1,1]: dot=1, hai norm là 1 và √2, cosine=1/√2. Viết các bước trước khi đối chiếu:

```bash
python 02-linear-algebra/example.py
python check_exercises.py --module 02
```

Tự viết `dot_product`, `vector_norm`, `cosine_similarity` trong `exercises.py`. Dùng vòng lặp/sum và `math.sqrt`, không gọi hàm dot/norm có sẵn để làm hộ. Từ chối list rỗng, sai chiều và cosine với norm=0 theo docstring. Xem **solutions.py** (mở tab *Thực hành & đáp án* ngay trong bài) sau khi thử.

[Tiếp bài 03 — Ma trận](../02-linear-algebra/README.md).
