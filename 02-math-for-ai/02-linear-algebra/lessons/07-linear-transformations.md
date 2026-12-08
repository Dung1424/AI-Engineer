# Bài 02.07 — Phép biến đổi tuyến tính và thứ tự xử lý

## Ma trận có thể là một quy tắc biến đổi

Nhìn vector cột x=[1,2]. Ma trận A=[[2,0],[0,1]] biến nó thành [2,2]: tọa độ đầu gấp đôi, tọa độ sau giữ nguyên. Thử với [1,0] và [0,1] để thấy A tác động lên hai hướng cơ sở thế nào.

Một phép biến đổi tuyến tính giữ quan hệ cộng và nhân một số: T(u+v)=T(u)+T(v), T(cu)=cT(u). Nó đưa vector 0 về 0. Cộng thêm một bias khác 0 thành phép biến đổi affine; trong ML thường vẫn gọi lớp có dạng Wx+b là lớp tuyến tính theo cách nói thông dụng.

## Thứ tự có thể làm đổi kết quả

Chọn B=[[1,1],[0,1]], quy tắc cộng tọa độ thứ hai vào tọa độ thứ nhất. Với x=[1,2], làm A trước được [2,2], làm B sau được [4,2]. Làm B trước được [3,2], làm A sau được [6,2]. Không thể tùy ý đổi thứ tự.

Với quy ước vector cột, làm A rồi B là B(Ax)=(BA)x. Trong bảng mẫu dạng hàng thường gặp ở NumPy, cách viết là xA rồi nhân B thành x(AB). Trước khi áp quy tắc, kiểm tra đang dùng vector hàng hay cột, không học một thứ tự chữ mà quên quy ước.

## Nối với mạng nơ ron

Một lớp nhận vector, dùng ma trận tạo vector mới rồi có thể cộng bias và qua hàm phi tuyến. Nhiều lớp là nhiều bước biến đổi nối nhau. Nếu chỉ có các phép tuyến tính, ta có thể gộp thành một tích ma trận; chèn phi tuyến như ReLU làm việc gộp tùy ý đó không còn đúng.

Đây là mức trực giác đủ để đọc công thức một lớp đơn giản. Eigenvalue, eigenvector và SVD sẽ hữu ích khi gặp PCA hoặc các chủ đề sâu hơn; chưa cần tính các phép phân rã đó để làm xong phần này.

## Tự làm

**02.07A.** Với A=[[3,0],[0,1]], tính A nhân vector cột [2,4].

**02.07B.** T(x)=2x+1 trên số thực có tuyến tính theo định nghĩa T(0)=0 không? Vì sao ML vẫn hay dùng cách nói lớp tuyến tính có bias?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải thích ma trận như phép biến đổi và nêu được vì sao thứ tự các bước có ảnh hưởng.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/06-systems-of-equations.md) · [Bài tiếp](../../03-statistics/lessons/01-center-and-distribution.md)
