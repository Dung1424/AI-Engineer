> Đọc thêm sau bài chính. Thứ tự học hiện tại xem [mục lục chặng](../README.md).

# Bài 03 — Ma trận là nhiều phép tính có tổ chức

**Câu hỏi của bài:** tại sao nhân ma trận phải “hàng nhân cột”, và quy tắc đó giúp xử lý nhiều mẫu thế nào? Cần hiểu dot product của bài 02.

## Học bài này đến đâu

Cần tính được dot product. Bắt đầu bằng “mỗi hàng là một mẫu”, rồi mới ghép nhiều bộ trọng số thành ma trận. Chỉ đọc phần hợp thành nhiều phép biến đổi sau khi tự tính được một batch.

| Phần cần học | Kết quả phải tự làm được | Dùng khi nào |
| --- | --- | --- |
| Hàng, cột, shape | Ghi ý nghĩa từng trục, biết mỗi mẫu cần mấy hệ số. | Chuẩn bị bảng đặc trưng cho model. |
| Matrix-vector | Tính dự đoán cho từng hàng và kiểm tra đầu ra 1D. | Dự báo nhiều mẫu bằng một bộ trọng số. |
| Matrix-matrix | Tính một ô bằng hàng dot cột, dự đoán shape toàn bộ đầu ra. | Nhiều đầu ra hoặc biến đổi đặc trưng. |
| Broadcasting, chuyển vị | Phân biệt `*`, `@`, `(n,)`, `(n,1)` và biết khi nào cần đổi trục. | Tránh code chạy được nhưng cộng/nhân sai mẫu. |

Nhân ma trận thực hiện quy tắc đã có. Nó không tự quyết định trọng số nào tốt; bước học trọng số ở bài 06–07.

## 1. Từ một mẫu đến nhiều mẫu

Một mẫu x=[1,2] có hai đặc trưng. Model dùng weights=[2,1], bias=1 nên dự đoán là 1×2+2×1+1=5. Với ba mẫu, ta có thể lặp cùng phép tính:

| Mẫu | Đặc trưng 1 | Đặc trưng 2 | Dot với [2,1] | Cộng bias 1 |
| --- | --- | --- | --- | --- |
| 1 | 1 | 2 | 1×2+2×1=4 | 5 |
| 2 | 3 | 4 | 3×2+4×1=10 | 11 |
| 3 | 5 | 6 | 5×2+6×1=16 | 17 |

Xếp ba vector mẫu thành ba hàng tạo ma trận X. **Shape (3,2)** nghĩa là 3 hàng, 2 cột. Theo quy ước bài này, hàng là mẫu, cột là đặc trưng. “Hàng là mẫu” là cách tổ chức dữ liệu đã chọn; một ma trận toán học không mặc định hàng phải là mẫu.

$$
X=\begin{bmatrix}1&2\\3&4\\5&6\end{bmatrix},
\qquad
w=\begin{bmatrix}2\\1\end{bmatrix}.
$$

Mỗi hàng X cần dot với cùng w. Kết quả chính là phép nhân Xw; thêm b cho từng mẫu được [5,11,17]. **Batch** là một nhóm mẫu được tính cùng nhau, không phải một thuật toán dự đoán khác.

## 2. Vì sao hàng phải nhân với cột

Giả sử muốn hai đầu ra cho mỗi mẫu. Đầu ra thứ nhất dùng trọng số [2,1], đầu ra thứ hai dùng [0,3]. Xếp mỗi bộ trọng số thành **một cột**:

$$
W=\begin{bmatrix}2&0\\1&3\end{bmatrix}.
$$

Với mẫu đầu [1,2], đầu ra thứ nhất =1×2+2×1=4, đầu ra thứ hai =1×0+2×3=6. Tương tự các hàng sau:

$$
XW=\begin{bmatrix}4&6\\10&12\\16&18\end{bmatrix}.
$$

Vì mỗi hàng chứa một mẫu và mỗi cột chứa một bộ trọng số, ô (i,j) phải lấy hàng mẫu i dot cột trọng số j. Đó là lý do cụ thể của quy tắc hàng nhân cột. Mỗi ô cộng đóng góp của **cùng một tập đặc trưng** vào một đầu ra.

Hai cột ở đây chỉ là hai đầu ra tuyến tính để hiểu phép tính; chưa có lý do coi chúng là xác suất.

## 3. Quy tắc kích thước là hệ quả của việc ghép đặc trưng

$$
A_{m\times k}B_{k\times n}=C_{m\times n},
\qquad C_{ij}=\sum_{r=1}^{k}A_{ir}B_{rj}.
$$

Có m hàng cần tính và n cột đầu ra, nên kết quả có m×n ô. Mỗi ô ghép k cặp thành phần rồi cộng; vì vậy số cột A phải bằng số hàng B.

Ví dụ A có shape (2,3), B có shape (3,2):

$$
A=\begin{bmatrix}1&2&3\\4&5&6\end{bmatrix},
\quad B=\begin{bmatrix}1&0\\0&1\\1&1\end{bmatrix}.
$$

Bốn ô kết quả lần lượt là 1+0+3=4; 0+2+3=5; 4+0+6=10; 0+5+6=11. Do đó AB=[[4,5],[10,11]], shape (2,2).

Chỉ khớp kích thước chưa đủ để phép tính có ý nghĩa dữ liệu. Nếu cột A lần lượt là tuổi, lương, chiều cao thì các hàng B phải là hệ số cho đúng thứ tự đó.

## 4. Nhân từng phần tử khác với tổng đóng góp

Với NumPy, `X * weights` và `X @ weights` làm hai việc khác nhau:

| Biểu thức | Kết quả | Ý nghĩa |
| --- | --- | --- |
| `X * weights` | [[2,2],[6,4],[10,6]] | Giữ riêng từng đóng góp; shape (3,2). |
| `X @ weights` | [4,10,16] | Cộng đóng góp trong từng mẫu; shape (3,). |
| `X @ weights + 1` | [5,11,17] | Thêm cùng bias vào mỗi dự đoán. |

NumPy mở rộng weights=[2,1] cho từng hàng khi nhân `*`; cơ chế đó gọi là broadcasting. Nó tiện nhưng không tự biết “mỗi hàng là một mẫu”. Kiểm tra shape để bảo đảm code đang làm đúng điều mình muốn.

Trong toán w thường vẽ thành cột (2,1). Trong bài code, weights là mảng **1D shape (2,)**; `X @ weights` trả mảng 1D (3,). Nếu weights là mảng 2D (2,1), kết quả thành (3,1). Hai kết quả chứa các số tương ứng nhưng shape khác; phép tính tiếp theo có thể bị broadcasting sai ngoài ý muốn. Vì vậy bài tập yêu cầu thống nhất weights 1D.

## 5. Chuyển vị đổi góc nhìn, không thêm dữ liệu

`X.T` biến các hàng cũ thành cột mới: [[1,3,5],[2,4,6]], shape (2,3). Hàng đầu mới gom đặc trưng thứ nhất của tất cả mẫu. Chuyển vị hai lần trở lại X.

Nếu model nhận x rồi tính h=xA, sau đó y=hB, phép hợp thành có dạng y=x(AB), khi các kích thước phù hợp. Vì thế thứ tự nhân biểu diễn thứ tự các phép biến đổi. Thường AB khác BA, và đôi khi chỉ một trong hai tích có kích thước hợp lệ. Không thể đổi chỗ giống phép nhân hai số thông thường.

Các lớp tuyến tính trong mạng nơ ron dùng chính kiểu phép tính này. Khi thêm hàm phi tuyến giữa các lớp, không thể tùy ý gộp mọi lớp thành một tích ma trận duy nhất.

## Luồng ứng dụng — Dự báo nhiều ngày từ hai đặc trưng

Bài 01 chỉ nhìn số bàn. Nay hệ thống đã biết thêm số đơn giao tại thời điểm dự báo. Ta dùng thứ tự cột `[table_count, delivery_order_count]`, nhãn vẫn là `meal_count`.

**Bước 1 — Tách bảng thành X và y.** Ba dòng train tạo X=[[1,0],[2,0],[3,1]], shape (3,2), và y=[3,5,8], shape (3,). Mã ngày và nhãn thật không đưa vào hai cột X.

**Bước 2 — Áp quy tắc đã chọn.** Dùng weights=[2,1], bias=1: mỗi bàn đóng góp 2 suất, mỗi đơn giao đóng góp 1 suất, cộng mức nền 1. Đây là hệ số được chọn cho dữ liệu minh họa, chưa phải kết quả fit trên thực tế.

| Hàng X | Đóng góp theo từng cột | Tổng đóng góp | Cộng bias |
| --- | --- | --- | --- |
| [1,0] | [2,0] | 2 | 3 |
| [2,0] | [4,0] | 4 | 5 |
| [3,1] | [6,1] | 7 | 8 |

**Bước 3 — So hai phép toán trong code.** `X * weights` cho bảng [[2,0],[4,0],[6,1]], còn `X @ weights` cộng theo từng hàng thành [2,4,7]. Cộng bias mới được [3,5,8]. Nếu giữ bảng đóng góp rồi đem so với y, bạn chưa có một dự đoán cho mỗi ngày.

**Bước 4 — Đưa một batch mới qua cùng quy tắc.** Hai ngày mới có X_new=[[4,1],[1,3]]. Dự báo lần lượt 4×2+1×1+1=10 và 1×2+3×1+1=6. Đầu ra shape (2,) giữ đúng thứ tự đầu vào, để gắn từng số với ngày tương ứng khi hiển thị hoặc lưu.

**Bước 5 — Kiểm tra giao ước dữ liệu.** Nếu một phía đổi thứ tự thành `[delivery_order_count, table_count]`, phép nhân vẫn chạy nhưng kết quả mang nghĩa khác. Nếu chuyển đầu vào thành dữ liệu đã chuẩn hóa, cũng không được dùng nguyên bộ trọng số dành cho số đếm thô. Đơn vị, thứ tự cột và cách xử lý phải đi cùng model.

```bash
python 02-linear-algebra/matrix_case_study.py
```

Đối chiếu dự đoán train [3,5,8] và hai ngày mới [10,6]. Sau đó thêm một hàng [0,2] và tính kết quả 3 trước khi chạy. Dữ liệu này được tự tạo theo đúng quy tắc đã chọn nên train loss bằng 0; điều đó không cho phép kết luận mô hình hai đặc trưng sẽ luôn tốt ngoài thực tế.

## Dừng lại để tự giải thích

Vì sao X (100,4) cần 4 trọng số cho một đầu ra? Nếu muốn 3 đầu ra, W có shape gì? Vì sao `X * weights` chưa phải dự đoán cuối? Tại sao cùng các con số mà shape (3,) và (3,1) có thể làm code sau đó khác nhau?

## Tự làm trước khi code

Làm bài 03 trong [WORKBOOK.md](../WORKBOOK.md). Nhìn shape để dự đoán đầu ra trước, rồi tự tính ít nhất hai ô:

```bash
python 02-linear-algebra/matrix_example.py
python check_exercises.py --module 02
```

Trong `exercises.py`, viết `matrix_product` và `batch_predict`, kiểm tra shape rồi dùng `@`. Bias là một số, weights là vector 1D, ma trận không rỗng và không sửa đầu vào. Hợp đồng đang xét đầu vào số hữu hạn; sai shape phải báo `ValueError`.

**Đáp án code** (mở tab *Thực hành & đáp án* ngay trong bài) · [Tiếp bài 04 — Thống kê](../03-statistics/README.md).
