# Bài 04.05 — Biến ngẫu nhiên và phân phối: xác suất rải trên các giá trị

## Gắn kết quả với một con số

Một lần tung xu có hai kết quả. Đặt X=1 khi ngửa, X=0 khi sấp. X là biến ngẫu nhiên: kết quả được ánh xạ thành số. Phân phối cho biết mỗi giá trị có xác suất bao nhiêu.

Bernoulli có P(X=1)=p, P(X=0)=1−p. p không bắt buộc bằng 0.5; nó tùy quá trình đang mô hình hóa. Tổng hai xác suất bằng 1.

## Đếm thành công qua nhiều lần

Tung ba lần độc lập, cùng p=0.5. Đúng hai lần ngửa có ba thứ tự NNS, NSN, SNN. Mỗi thứ tự có xác suất 0.5³=0.125, nên cộng được 0.375.

Với n phép thử và k thành công, số cách chọn vị trí là C(n,k)=n!/[k!(n−k)!]. Dấu ! là giai thừa: 3!=6, 0!=1. Công thức Binomial là C(n,k)pᵏ(1−p)ⁿ⁻ᵏ. Cần số lần cố định, các lần độc lập và cùng p; đổi các giả định thì phải xem lại mô hình.

Trong Python có `math.comb(n,k)`. Hãy liệt kê được ví dụ n=3 trước khi dùng hàm để hiểu hệ số tổ hợp đang đếm gì.

## Biến liên tục và phân phối chuẩn

Thời gian đo thường được mô hình hóa bằng biến liên tục. Một họ phân phối quen thuộc là Normal, hình chuông, có mean μ và std σ>0. μ dịch vị trí trung tâm; σ làm mức trải rộng thay đổi.

Đường vẽ là mật độ. Với biến liên tục, xác suất của một khoảng là diện tích dưới đường mật độ trên khoảng đó; chiều cao tại một điểm không phải xác suất của riêng điểm đó. Trong mô hình liên tục thông thường, một điểm chính xác có xác suất 0 dù các khoảng quanh nó có xác suất dương.

## Áp dụng vừa đủ

Bạn cần nhận ra đang mô hình hóa thành công/thất bại, số thành công hay một đại lượng liên tục. Không mặc định mọi dữ liệu đều chuẩn. Tích phân ở đây chỉ cần hiểu như diện tích để đọc xác suất khoảng; chưa cần luyện các kỹ thuật tính tích phân dài để dùng xong bài này.

## Tự làm

**04.05A.** Ba phép thử độc lập p=0.2: tính xác suất đúng hai thành công.

**04.05B.** Một đồ thị mật độ có chiều cao 0.4 tại x=2. Có thể kết luận P(X=2)=40% không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn đúng cách diễn giải cho Bernoulli/Binomial/Normal và phân biệt mật độ với xác suất.

[Mục lục phần](../README.md) · [Bài trước](../../04-probability/lessons/04-independence.md) · [Bài tiếp](../../04-probability/lessons/06-expectation-and-variance.md)
