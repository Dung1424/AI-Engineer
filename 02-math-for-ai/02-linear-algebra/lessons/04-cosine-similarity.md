# Bài 02.04 — Cosine: so hướng sau khi bỏ độ dài

## Cùng tỷ lệ nhưng khác lượng

Truy vấn được biểu diễn q=[1,1,0], tài liệu a=[2,2,0]. Nếu mỗi tọa độ là số lần xuất hiện từ theo một từ điển cố định, a có số đếm gấp đôi nhưng cùng tỷ lệ. Ta muốn một phép so hướng không chỉ thưởng cho việc lặp từ.

Chuẩn mỗi vector về norm=1 rồi lấy dot. Viết gọn:

$$
\operatorname{cosine}(q,a)=\frac{q\cdot a}{\|q\|\|a\|}.
$$

Trong hình học Euclidean, giá trị bằng cos góc giữa hai vector. Chưa cần tính góc bằng độ để dùng phép đo này.

## Tính đủ từng bước

Với q=[1,1,0], a=[2,2,0]: dot=4; norm_q=√2; norm_a=√8. Mẫu số √2×√8=4, nên cosine=1.

Với b=[1,0,0]: dot=1, norm_b=1, cosine=1/√2≈0.707107. Với c=[0,0,3]: dot=0, cả hai norm khác 0, nên cosine=0. Xếp giảm dần được a,b,c.

Trong không gian thực, cosine từ −1 đến 1: 1 cùng hướng, 0 vuông góc, −1 ngược hướng. Ví dụ [1,0] với [−1,0] cho −1. Không nên tự diễn giải cosine như phần trăm xác suất giống nhau.

## Luồng tìm tài liệu

Chọn từ điển `[python,data,cooking]`, đếm cùng cách cho truy vấn và tài liệu, tạo vector, tính điểm, sắp xếp rồi lấy tài liệu đầu. Chương trình `case_study.py` của phần này thực hiện đủ luồng đó.

Nếu truy vấn không chứa từ trong từ điển, vector thành 0. Cosine không xác định, nên phải xử lý “không đủ biểu diễn” thay vì tự trả một điểm 0 rồi chọn tài liệu tùy ý.

## Khi nào đủ và khi nào cần học thêm

Bạn đủ để làm thử tìm kiếm theo vector khi giải thích được cách tạo vector, phép đo và thứ tự xếp hạng. Embedding tạo vector bằng model khác với đếm từ; việc nội dung có thật sự liên quan phải được đánh giá trên dữ liệu phù hợp. Phần chứng minh bằng định lý cosine nằm ở ghi chú đọc thêm, không bắt buộc trước lần áp dụng đầu.

## Tự làm

**02.04A.** Tính cosine([1,0],[1,1]) và giải thích độ dài có được giữ lại không.

**02.04B.** Cosine của [2,4] với [1,2] bằng 1. Khoảng cách hai vector có bằng 0 không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự tính và dùng cosine xếp hạng một tập vector, xử lý vector 0 và nêu được giới hạn của cách so hướng.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/03-length-and-distance.md) · [Bài tiếp](../../02-linear-algebra/lessons/05-matrices-and-batches.md)
