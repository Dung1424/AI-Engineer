# Bài 02.05 — Ma trận: tính nhiều mẫu cùng một quy tắc

## Xếp các vector thành một bảng

Ba ngày có đặc trưng [1,0], [2,0], [3,1]. Xếp thành X=[[1,0],[2,0],[3,1]]. Shape (3,2) nói có ba hàng và hai cột; quy ước ở đây là hàng=mẫu, cột=đặc trưng.

Một ma trận không tự biết ý nghĩa hàng/cột. Phải ghi tên hai cột theo thứ tự số bàn, số đơn giao. Nhãn số suất thật được để ở y=[3,5,8], không trộn vào X.

## Một bộ trọng số cho cả batch

Dùng weights=[2,1], bias=1. Hàng đầu cho 1×2+0×1+1=3; hàng hai cho 5; hàng ba cho 8. `X @ weights + bias` làm đúng ba phép tính này và trả mảng shape (3,).

`X * weights` mới chỉ cho đóng góp từng vị trí [[2,0],[4,0],[6,1]], shape (3,2). Cần cộng theo hàng để có một điểm mỗi mẫu. Broadcasting giúp NumPy lặp weights theo hàng, nhưng không kiểm tra hộ ý nghĩa dữ liệu.

## Nhiều đầu ra và quy tắc hàng nhân cột

Nếu muốn hai đầu ra, xếp hai bộ trọng số thành hai cột của W. X shape (m,d), W shape (d,k) thì kết quả shape (m,k). Ô hàng i, cột j lấy hàng mẫu i dot cột trọng số j. Chiều trong d phải khớp vì đang ghép cùng d đặc trưng.

Ví dụ A=[[1,2,3],[4,5,6]], B=[[1,0],[0,1],[1,1]]. Hàng đầu dot hai cột cho 4 và 5; hàng sau cho 10 và 11. Kết quả [[4,5],[10,11]].

## Kiểm tra shape trước khi chạy

Trong code, vector weights 1D có shape (2,), khác ma trận cột (2,1). Hai cách có thể tạo đầu ra (3,) hoặc (3,1). Khi cộng/trừ với y, shape khác có thể broadcasting thành bảng ngoài ý muốn. Bài tập thống nhất weights 1D để mọi mẫu có một dự đoán trong mảng 1D.

`X.T` đổi hàng thành cột, shape (3,2) thành (2,3). Nó đổi cách tổ chức cùng dữ liệu, không thêm mẫu. Trước mỗi phép tính, viết shape đầu vào và đầu ra dự kiến ra giấy.

## Tự làm

**02.05A.** X có 10 mẫu, 4 đặc trưng. W cần shape nào cho 3 đầu ra? Kết quả shape nào?

**02.05B.** Với X=[[2,1],[0,3]], weights=[2,1], bias=1, tính từng đóng góp và dự đoán.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đọc được shape, tự tính một ô tích ma trận và phân biệt nhân từng phần tử với dự đoán cả batch.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/04-cosine-similarity.md) · [Bài tiếp](../../02-linear-algebra/lessons/06-systems-of-equations.md)
