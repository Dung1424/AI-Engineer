# Tiến độ chặng Machine Learning

Đánh dấu khi tự tính và giải thích được; chạy đáp án không thay thế việc tự làm.


## 01 Machine Learning từ đầu

- [ ] 01.01 Machine Learning học điều gì từ dữ liệu?: Nói được bài toán cần dự đoán gì, cái gì được học và vì sao phải kiểm tra trên dữ liệu chưa dùng để học.
- [ ] 01.02 Mẫu, đặc trưng, nhãn và thời điểm quan sát: Tách đúng đơn vị một mẫu, FEATURES/TARGET/ID và kiểm tra tính sẵn có của từng đầu vào.
- [ ] 01.03 Hồi quy, phân loại và học không giám sát: Chọn được loại bài toán từ đầu ra và không nhầm mã nhãn/cụm với một đại lượng số có nghĩa.
- [ ] 01.04 fit, predict, tham số và siêu tham số: Đọc được những dòng nào học trạng thái, những dòng nào chỉ áp dụng, và phân biệt tham số với siêu tham số.
- [ ] 01.05 Model đầu tiên với scikit-learn: đọc từng dòng: Chạy và giải thích được model nhỏ từ X,y qua fit tới predict, đồng thời nêu đúng điều ví dụ chưa chứng minh.

## 02 Dữ liệu và cách chia

- [ ] 02.01 Định nghĩa bài toán trước khi chọn thuật toán: Viết được hợp đồng bài toán gồm mẫu, thời điểm, đầu vào, nhãn, hành động và tiêu chí đánh giá.
- [ ] 02.02 Khảo sát CSV và kiểm tra giao ước dữ liệu: Đọc được cấu trúc CSV, phân biệt thiếu/sai và xác định những kiểm tra cần làm trước khi fit.
- [ ] 02.03 Điền thiếu, mã hóa nhóm và chuẩn hóa trong pipeline: Giải thích từng bước xử lý của pipeline và chỉ rõ bước nào học thống kê từ dữ liệu.
- [ ] 02.04 Chia train, validation, test và stratify: Tự chia và kiểm tra các tập, giải thích stratify/seed và ghi đúng vai trò của từng tập.
- [ ] 02.05 Rò rỉ dữ liệu, thời gian và nhóm đối tượng: Nhận diện được leakage qua cột, qua fit tiền xử lý và qua cách chia nhóm/thời gian.

## 03 Hồi quy

- [ ] 03.01 Baseline: điểm bắt đầu trước model phức tạp: Xây được baseline hợp lệ và so model trên cùng dữ liệu/metric thay vì chỉ báo một score model.
- [ ] 03.02 Hồi quy tuyến tính: hệ số được tìm như thế nào: Đọc và diễn giải được hệ số, hiểu mục tiêu fit và phân biệt cách giải của thư viện với vòng học tự viết.
- [ ] 03.03 Nhiều đặc trưng, tương tác và phân tích residual: Tính dự đoán nhiều cột và dùng residual để đặt câu hỏi về dữ liệu/cấu trúc model.
- [ ] 03.04 Regularization: hạn chế độ linh hoạt của model: Giải thích được vì sao thêm penalty, chọn độ mạnh bằng dữ liệu phù hợp và xem scale là một phần pipeline.
- [ ] 03.05 MAE, RMSE, R² và đọc kết quả theo đơn vị: Tự tính các metric hồi quy và diễn giải đúng đơn vị, mốc tham chiếu cùng giới hạn.

## 04 Phân loại và quyết định

- [ ] 04.01 Logistic regression: từ điểm số tới lớp: Phân biệt z, xác suất ước lượng và nhãn quyết định; hiểu lớp dương và mục tiêu học của logistic regression.
- [ ] 04.02 Confusion matrix, precision, recall và F1: Tự dựng được confusion matrix, tính metric và chọn câu hỏi phù hợp lỗi sản phẩm quan tâm.
- [ ] 04.03 Mất cân bằng lớp và baseline phân loại: Phát hiện được accuracy gây hiểu nhầm, dựng baseline và đặt việc xử lý lớp hiếm đúng trong train/fold.
- [ ] 04.04 Ngưỡng quyết định khác với chất lượng xếp hạng: Tự đổi threshold, tính metric và phân biệt đánh giá ranking với quyết định ở một ngưỡng.
- [ ] 04.05 Điểm xác suất, hiệu chuẩn và nhiều lớp: Không nhầm score với độ chắc chắn được bảo đảm và biết khi nào cần đánh giá/hiệu chuẩn riêng.

## 05 Các họ model phổ biến

- [ ] 05.01 Cây quyết định: chia dữ liệu bằng những câu hỏi: Tự tính một tiêu chí chia nhỏ và theo được một mẫu qua các nhánh đến lá.
- [ ] 05.02 Random Forest: nhiều cây và giảm phụ thuộc một lần học: Giải thích bootstrap/đa dạng và phép tổng hợp, biết forest cần cùng kỷ luật đánh giá như model khác.
- [ ] 05.03 Boosting: các model sau sửa phần model trước còn thiếu: Theo được một bước sửa residual ở hồi quy và phân biệt chuỗi boosting với tập cây forest.
- [ ] 05.04 KNN: dự đoán từ các hàng gần nhất: Tự tìm láng giềng trong ví dụ nhỏ và giải thích tác động của k, scale và chi phí inference.
- [ ] 05.05 SVM: ranh giới và khoảng cách biên: Hiểu trực giác biên/C/kernel và không nhầm decision score với xác suất.
- [ ] 05.06 Naive Bayes: xác suất và giả định độc lập có điều kiện: Tính được một ví dụ Bayes có điều kiện và nói rõ giả định/kiểu đặc trưng của biến thể dùng.

## 06 Đánh giá, lựa chọn và phân tích lỗi

- [ ] 06.01 Underfit, overfit và khoảng cách train/validation: Đọc được train/validation để đặt giả thuyết về underfit/overfit mà không xem đó là kết luận tự động.
- [ ] 06.02 Cross-validation và pipeline trong từng fold: Mô tả được một lượt CV và đặt mọi bước học dữ liệu vào đúng phía của từng fold.
- [ ] 06.03 Grid search, metric lựa chọn và đọc kết quả: Tính được chi phí một grid, chọn đúng hướng scorer và đọc được bảng kết quả trước khi chốt.
- [ ] 06.04 Feature engineering và permutation importance: Dùng importance như công cụ đặt câu hỏi, hiểu giới hạn và không biến phân tích test thành vòng tune ẩn.
- [ ] 06.05 Phân tích lỗi, lát cắt và cách cải thiện có bằng chứng: Tạo được bảng lỗi/lát cắt và đề xuất bước cải thiện có giả thuyết, không chỉ đổi model theo cảm giác.

## 07 Học không giám sát

- [ ] 07.01 KMeans: gán cụm rồi cập nhật tâm: Tính được một lượt gán/cập nhật và hiểu cụm là kết quả thuật toán theo biểu diễn/giả định đã chọn.
- [ ] 07.02 DBSCAN: nhóm theo mật độ và điểm nhiễu: Giải thích core/border/noise, tác động eps và giới hạn khi muốn dùng kết quả cho mẫu mới.
- [ ] 07.03 PCA: nén theo hướng biến thiên: Tự chiếu được ví dụ nhỏ và giải thích đúng ý nghĩa explained variance cùng nguy cơ fit PCA sai tập.
- [ ] 07.04 Bất thường: khác biệt theo model, chưa chắc là lỗi: Phân biệt cảnh báo bất thường với lỗi được xác nhận và nêu được cách kiểm tra kết quả phù hợp.

## 08 Project từ CSV tới API

- [ ] 08.01 Project tổng hợp: mỗi lớp chịu trách nhiệm gì: Theo được trách nhiệm từng module và vẽ được hai luồng train/inference tách nhau.
- [ ] 08.02 Chạy train và hiểu chính xác tập nào được dùng: Chạy train và truy được từng quyết định về đúng tập dữ liệu, không thêm fit sau bước chốt một cách vô thức.
- [ ] 08.03 Đọc report, lỗi và model card như một người kiểm chứng: Dùng báo cáo để truy lại dataset, lựa chọn, metric và lỗi, không chỉ đọc score cuối.
- [ ] 08.04 Lưu pipeline, ngưỡng và phiên bản cùng nhau: Đóng gói được model cùng preprocessing/ngưỡng/giao ước và hiểu điều kiện để nạp, chạy lại an toàn.
- [ ] 08.05 API: từ JSON tới điểm số và nhãn: Theo được request qua schema, service, pipeline và response, phân biệt lỗi HTTP với lỗi dự đoán.
- [ ] 08.06 Hoàn thành chặng: tự làm một vòng và giải thích được: Tự chạy và giải thích một quy trình ML đầy đủ trong phạm vi chặng, biết giới hạn và bước tiếp theo.

## Bài đang học

Điền mã bài, ngày và một ví dụ đã tự tính.

## Một lỗi hoặc giả thuyết cần kiểm tra

Ghi điều quan sát được, điều mới chỉ suy đoán và phép kiểm tra tiếp theo.
