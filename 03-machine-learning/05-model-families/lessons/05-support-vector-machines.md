# Bài 05.05 — SVM: ranh giới và khoảng cách biên

## Không chỉ phân đúng điểm cũ

Trong không gian hai đặc trưng, có thể có nhiều đường tách hai lớp. SVM tuyến tính tìm một ranh giới với ý tưởng giữ biên rộng, đồng thời cho phép một mức vi phạm theo cấu hình. Các điểm ảnh hưởng trực tiếp gần biên được gọi là support vectors.

Nếu một vài điểm nhiễu nằm sát hoặc phía sai, cố ép phân đúng tất cả có thể làm ranh giới không bền. Tham số C điều khiển mức đánh đổi với các vi phạm theo mục tiêu của estimator. C lớn không tự đồng nghĩa model tốt hơn.

## Ví dụ một chiều để nhìn thấy biên

Lớp 0 có x=[0,1], lớp 1 có x=[4,5]. Đặt ranh giới tại x=1.5 hoặc x=2.5 đều phân đúng bốn điểm. Nhưng tại 1.5, điểm gần nhất cách ranh giới chỉ 0.5; tại 2.5, hai điểm gần nhất x=1 và x=4 đều cách 1.5. Trong ví dụ tách được hoàn toàn này, ranh giới ở giữa tạo khoảng trống cân đối rộng hơn; x=1 và x=4 là hai điểm đỡ biên.

Nếu thêm một mẫu lớp 0 ở x=4.2, hai lớp không còn tách sạch bằng một ngưỡng theo thứ tự đó. Soft margin cho phép đánh đổi lỗi/vi phạm và độ rộng biên; C quyết định mức phạt trong mục tiêu tối ưu. Không hiểu C như một ngưỡng xác suất hoặc một số lượng lỗi được cho phép cố định.

## Scale và kernel

Khoảng cách/biên phụ thuộc thang đo. Vì vậy SVM thường đi cùng scaler trong pipeline. Kernel như RBF cho ranh giới phi tuyến; gamma kiểm soát mức địa phương của tác động trong cấu hình đó. Gamma quá lớn có thể làm model bẻ sát từng điểm.

Chưa cần tự giải bài toán đối ngẫu hoặc chứng minh kernel để áp dụng một SVM cơ bản. Cần biết ranh giới đang linh hoạt ra sao, siêu tham số nào phải chọn và thời gian/bộ nhớ có phù hợp dữ liệu không.

## Điểm quyết định không phải xác suất

`decision_function` có thể trả điểm có dấu/độ lớn để quyết định phía ranh giới. Không tự diễn giải 2.0 là xác suất 200%. Một số estimator có tùy chọn probability với quy trình bổ sung; phải xem tài liệu và đánh giá calibration, không giả định mọi SVM đều có predict_proba mặc định.

## Áp dụng

Thử SVM khi có dữ liệu và quy mô phù hợp, dùng pipeline scale và CV. Lab dùng cùng dataset để so score ranking qua decision_function khi phù hợp. Nếu cần API trả xác suất, cần chọn/kiểm tra cách tạo xác suất thay vì đổi tên score thành probability.

## Tự làm

**05.05A.** SVM trả decision score=−2. Có nên trả trực tiếp nó trong trường predicted_probability không?

**05.05B.** Vì sao cần đặt scaler bên trong pipeline khi CV SVM?

[Lời giải: tìm mã 05.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Hiểu trực giác biên/C/kernel và không nhầm decision score với xác suất.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/04-nearest-neighbors.md) · [Bài tiếp](../../05-model-families/lessons/06-naive-bayes.md)
