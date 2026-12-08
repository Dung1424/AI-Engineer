# Bài 04.01 — Xác suất bắt đầu bằng nhóm kết quả

## Kết quả và biến cố

Một xúc xắc cân bằng có sáu kết quả 1–6. Biến cố A “ra số chẵn” là tập {2,4,6}. Vì các mặt đồng khả năng, P(A)=3/6=1/2. Nếu xúc xắc bị lệch, không thể chỉ đếm ba mặt rồi mặc định xác suất 1/2.

Xác suất nhận giá trị từ 0 đến 1. Nhân 100 để viết theo phần trăm. Trong bảng dữ liệu, nếu lấy ngẫu nhiên đều một hàng, tỷ lệ hàng thuộc A là xác suất A trong chính bảng đó. Muốn dùng cho tương lai còn cần giả định về cách lấy mẫu và điều kiện vận hành.

## Giao, bù và hợp là các cách ghép nhóm

B là “lớn hơn 3”, gồm {4,5,6}. A giao B, ký hiệu A∩B, là cùng chẵn và lớn hơn 3, gồm {4,6}. P(A∩B)=2/6=1/3.

Không A là {1,3,5}, nên P(không A)=1−P(A)=1/2. A hợp B là “thuộc A hoặc B hoặc cả hai”, gồm {2,4,5,6}. Khi cộng riêng 3/6+3/6, hai kết quả 4,6 bị đếm hai lần. Trừ phần giao để được P(A∪B)=3/6+3/6−2/6=4/6.

Nếu hai nhóm không giao nhau, không cần trừ phần đếm trùng. Đó là lý do phải biết câu “hoặc” có bao gồm trường hợp đồng thời hay không.

## Áp dụng

Khi tổng hợp cảnh báo, một bản ghi có thể thuộc nhiều loại lỗi. Cộng số lỗi từng loại không nhất thiết bằng số bản ghi lỗi vì có phần giao. Vẽ nhóm hoặc liệt kê các mã bản ghi giúp tránh đếm trùng.

Bài này cần tự chỉ ra các kết quả trước khi dùng ký hiệu. Nếu công thức khó đọc, quay lại câu hỏi “đang đếm nhóm nào trong toàn bộ những gì?”. Xác suất có điều kiện ở bài sau sẽ thay nhóm toàn bộ bằng một nhóm đã biết trước.

## Tự làm

**04.01A.** Xúc xắc cân bằng: tính P(ra số ≤2) và xác suất biến cố bù.

**04.01B.** Có 100 ảnh, 20 mờ, 15 tối, 5 vừa mờ vừa tối. Bao nhiêu ảnh mờ hoặc tối?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tạo được các nhóm giao/bù/hợp và đếm đúng khi các kết quả đồng khả năng hoặc đang xét tỷ lệ trong bảng.

[Mục lục phần](../README.md) · [Bài trước](../../03-statistics/lessons/05-standardization.md) · [Bài tiếp](../../04-probability/lessons/02-conditional-probability.md)
