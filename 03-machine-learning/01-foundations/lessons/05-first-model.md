# Bài 01.05 — Model đầu tiên với scikit-learn: đọc từng dòng

## Từ bài toán tới hai mảng

Dùng ba cặp (1,3),(2,5),(3,7) để thấy API thư viện, không để chứng minh dự báo thực tế tốt. X cần dạng bảng [[1],[2],[3]], shape (3,1); y=[3,5,7], shape (3,). Một cột vẫn cần trục hàng và cột khi đưa vào estimator.

Tạo `LinearRegression()`, gọi fit(X,y), đọc coef_ và intercept_. Chương trình `example.py` của phần này in gần 2 và 1. Không phải thư viện nhớ một bảng tra: nó chọn đường thẳng theo mục tiêu bình phương sai số.

```python
from sklearn.linear_model import LinearRegression

features = [[1], [2], [3]]
target = [3, 5, 7]
model = LinearRegression()
model.fit(features, target)
prediction = model.predict([[4]])
print("Dự đoán:", prediction[0])
```

Hai dòng đầu tạo dữ liệu theo đúng thứ tự các cặp. `LinearRegression()` tạo một đối tượng chưa học hệ số. `fit` nhận cả đầu vào lẫn đáp án và học hệ số. `predict` chỉ nhận đầu vào mới; không cần và không được truyền đáp án tương lai vào đó. Kết quả gần 9.0; sai khác rất nhỏ do tính số thực không làm đổi ý nghĩa bài này.

![Ba điểm dùng để fit, dự đoán mới và một ví dụ đo lỗi](../../figures/regression-and-errors.png)

Nửa trái minh họa ví dụ đang học. Nửa phải là một bộ dự đoán khác để thấy độ lệch từng mẫu; không phải đường bên trái bỗng thay hệ số. Cách tính MAE/RMSE được học ở bài 03.05.

## Chạy dự đoán mới

`predict([[4]])` trả một mảng có một kết quả gần 9. Kết quả mang đơn vị của y, chưa phải một xác suất. Nếu biết y thật của điểm mới là 10, sai số là −1. Nếu chưa có y thật thì chưa thể tính metric cho điểm đó.

Thử đổi y của mẫu cuối từ 7 thành 8 và fit lại: đường sẽ không còn đi qua đúng mọi điểm. So hệ số và các dự đoán để nhận ra việc học đang tìm sự cân bằng theo dữ liệu/mục tiêu.

## Những gì ví dụ chưa kiểm tra

Ba mẫu và một quan hệ tự tạo quá đơn giản để đánh giá tổng quát hóa. Chưa có thiếu dữ liệu, nhiều cột hoặc nhiễu thật. Vì thế các phần tiếp theo học baseline, cách chia dữ liệu, pipeline, đánh giá và lỗi trước khi xây API.

## Thực hành theo thứ tự

Chạy script sau khi chuẩn bị môi trường. Tự ghi shape, dự đoán hệ số và một kết quả mới trước khi nhìn đầu ra. Sau đó thay ba giá trị y, chạy lại và giải thích khác biệt. Mốc ở đây là đọc được luồng fit/predict; chưa phải hoàn thành một dự án ML.

## Tự làm

**01.05A.** Vì sao [[1],[2],[3]] phù hợp X một đặc trưng hơn [1,2,3] trong ví dụ estimator này?

**01.05B.** Nếu train khớp cả ba mẫu, đã đủ đưa dự báo vào sản phẩm chưa? Cần làm gì tiếp?

[Lời giải: tìm mã 01.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chạy và giải thích được model nhỏ từ X,y qua fit tới predict, đồng thời nêu đúng điều ví dụ chưa chứng minh.

[Mục lục phần](../README.md) · [Bài trước](../../01-foundations/lessons/04-fit-predict-and-parameters.md) · [Bài tiếp](../../02-data-and-splitting/lessons/01-task-contract.md)
