# Bài 05.02 — Các quy tắc đạo hàm cơ bản

## Bắt đầu từ những hàm đã biết

Hằng số c không đổi khi x đổi nên đạo hàm là 0. Với ax+b, tỷ lệ thay đổi luôn là a. Với x², bài trước suy ra 2x. Với x³, khai triển (x+h)³−x³ rồi chia h cho 3x²+3xh+h², nên giới hạn là 3x².

Dạng quen thuộc với số mũ nguyên dương là đạo hàm xⁿ bằng n xⁿ⁻¹. Học quy tắc sau khi đã kiểm tra n=2,3 để thấy lý do số mũ xuất hiện phía trước.

## Tổng và nhân với hằng số

Nếu f=3x²+2x+5, phần thay đổi gồm thay đổi của từng số hạng. Đạo hàm là 6x+2+0. Hệ số 3 vẫn nhân độ nhạy x², còn 5 không đổi nên không góp vào độ dốc.

Tại x=2, đạo hàm bằng 14. Nó dự báo tăng x một lượng δ nhỏ thì f tăng khoảng 14δ. Có thể dùng sai phân để kiểm tra thay vì chỉ thao tác ký hiệu.

## Tích của hai hàm

Nếu f=uv, khi x đổi, cả u và v có thể đổi. Viết (u+Δu)(v+Δv)−uv=uΔv+vΔu+ΔuΔv. Chia theo bước và lấy giới hạn sẽ cho f'=u'v+uv'. Không chỉ nhân u' với v'.

Ví dụ x×x có đạo hàm 1×x+x×1=2x, phù hợp kết quả đã biết. Đây là kiểm tra nhanh để phát hiện quy tắc tích bị nhớ sai.

## Hàm mũ và log dùng về sau

Các quy tắc cần nhận diện gồm đạo hàm exp(x) là exp(x), đạo hàm ln(x) là 1/x với x>0. Bài này sử dụng các kết quả đó để đọc công thức; chứng minh bằng giới hạn có thể đọc sau. Kết hợp chúng với chain rule ở bài kế tiếp sẽ gặp lại khi học loss xác suất.

## Áp dụng

Khi thấy một hàm dài, trước hết xác định nó là tổng, tích hay hàm hợp. Xử lý từng phép ghép theo đúng quy tắc. Không cần luyện hàng loạt biểu thức lượng giác phức tạp để viết vòng học tuyến tính; cần làm chắc các hàm đại số, mũ/log thường gặp và luôn xét miền xác định.

## Tự làm

**05.02A.** Tính đạo hàm f(x)=2x³−3x+4 tại x=2.

**05.02B.** Dùng quy tắc tích để tính đạo hàm x(x+1), rồi kiểm tra bằng khai triển.

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được đạo hàm đa thức nhỏ và giải thích tại sao quy tắc tích có hai số hạng.

[Mục lục phần](../README.md) · [Bài trước](../../05-calculus/lessons/01-rates-and-limits.md) · [Bài tiếp](../../05-calculus/lessons/03-chain-rule.md)
