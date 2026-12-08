# Đáp án lập luận Machine Learning

Đối chiếu sau khi thử. Cách giải khác được chấp nhận nếu có phép tính/giả định đúng. [Đề bài](WORKBOOK.md).


## 01.01 — Machine Learning học điều gì từ dữ liệu?

**01.01A.** Model là quy tắc và tham số cụ thể; thuật toán học là cách sử dụng dữ liệu để chọn tham số.

**01.01B.** Không. Inference thường giữ tham số cố định; chỉ cập nhật khi có bước fit/update được thiết kế.


## 01.02 — Mẫu, đặc trưng, nhãn và thời điểm quan sát

**01.02A.** X shape (120,4), y shape (120,). ID có thể lưu riêng để truy vết.

**01.02B.** Không với thời điểm đã nêu; thông tin đó chưa có lúc dự đoán và có thể chứa kết quả mục tiêu.


## 01.03 — Hồi quy, phân loại và học không giám sát

**01.03A.** Không. Số phút là hồi quy; nhãn theo định nghĩa/ngưỡng là phân loại. Chúng có mục tiêu và metric khác.

**01.03B.** Không. Chỉ là mã cụm; cần kiểm tra đặc trưng, ý nghĩa và tiêu chí ứng dụng.


## 01.04 — fit, predict, tham số và siêu tham số

**01.04A.** coef_ là tham số học được; max_depth là siêu tham số giới hạn cách cây học.

**01.04B.** Không. Transform dùng mean/std đã fit trước đó, thông thường từ train.


## 01.05 — Model đầu tiên với scikit-learn: đọc từng dòng

**01.05A.** Nó thể hiện rõ ba hàng, một cột theo giao ước đầu vào 2D của estimator.

**01.05B.** Chưa. Cần dữ liệu/cách đánh giá phù hợp, baseline, dữ liệu giữ riêng và phân tích giới hạn.


## 02.01 — Định nghĩa bài toán trước khi chọn thuật toán

**02.01A.** Không hoàn toàn. Định nghĩa mục tiêu thay đổi; cần xem lại nhãn, dữ liệu và đánh giá.

**02.01B.** Recall đo phần lớp dương thật được tìm thấy; đổi lớp quan tâm sẽ đổi ý nghĩa của metric.


## 02.02 — Khảo sát CSV và kiểm tra giao ước dữ liệu

**02.02A.** Không như một cách tạo nhãn thật. Cần điều tra nguồn/gắn nhãn hoặc loại khỏi tập có giám sát theo thiết kế rõ ràng.

**02.02B.** Không nhất thiết. Cần xác định đơn vị mẫu và tránh cùng đối tượng rơi vào nhiều tập đánh giá sai mục tiêu.


## 02.03 — Điền thiếu, mã hóa nhóm và chuẩn hóa trong pipeline

**02.03A.** Median các giá trị 1,3,9 là 3. Cần giữ biểu diễn đã học từ train; request đơn không tạo lại thống kê train.

**02.03B.** Nó tạo khoảng cách và thứ tự số không có cơ sở từ ý nghĩa kênh. One-hot hoặc cách biểu diễn phù hợp cần được xem xét.


## 02.04 — Chia train, validation, test và stratify

**02.04A.** Train 600, validation 200, test 200.

**02.04B.** Không. Threshold đã phụ thuộc validation; cần tập giữ riêng phù hợp cho đánh giá cuối.


## 02.05 — Rò rỉ dữ liệu, thời gian và nhóm đối tượng

**02.05A.** Thường không theo mục tiêu nêu; nên giữ các đoạn cùng cuộc gọi trong cùng nhóm và chia theo cuộc gọi.

**02.05B.** Không. Pipeline quản lý thứ tự fit, không biết ý nghĩa thời gian hay việc cột chứa thông tin tương lai.


## 03.01 — Baseline: điểm bắt đầu trước model phức tạp

**03.01A.** Mean=15/3=5; median=4.

**03.01B.** Không theo luồng dự báo chưa biết nhãn. Hằng số baseline cần được học từ train hoặc quy tắc có sẵn phù hợp.


## 03.02 — Hồi quy tuyến tính: hệ số được tìm như thế nào

**03.02A.** Tăng 2 đơn vị đầu ra; dự đoán từ 11 lên 13.

**03.02B.** Không khi bình phương. Nhưng dấu khi diễn giải dự báo cao/thấp thì ngược nhau, phải ghi quy ước.


## 03.03 — Nhiều đặc trưng, tương tác và phân tích residual

**03.03A.** Dự đoán=6+8+1=15; residual=17−15=2, đang dự báo thấp 2.

**03.03B.** Không. Cần xem tổng quát hóa, ổn định và nguy cơ overfit/leakage; train không là tiêu chí duy nhất.


## 03.04 — Regularization: hạn chế độ linh hoạt của model

**03.04A.** A có 1, B có 2; không phạt thì A thấp hơn theo MSE đã cho.

**03.04B.** Không. Hệ số theo đơn vị mới đổi, nên mức phạt tương ứng có thể đổi; cần xử lý thang đo phù hợp.


## 03.05 — MAE, RMSE, R² và đọc kết quả theo đơn vị

**03.05A.** Errors [0,2]; MAE=1, MSE=2, RMSE=√2.

**03.05B.** Không. Nó có thể nói SSE lớn hơn SST trên bộ đang chấm; cần kiểm tra định nghĩa, dữ liệu và model.


## 04.01 — Logistic regression: từ điểm số tới lớp

**04.01A.** p=0.5, theo đúng quy tắc đã nêu thì nhãn 1.

**04.01B.** Các cột đi theo thứ tự nhãn trong classes_; lớp dương cần được xác định rõ thay vì giả định chỉ số.


## 04.02 — Confusion matrix, precision, recall và F1

**04.02A.** Precision=8/10=0.8; recall=8/12=2/3; accuracy=14/20=0.7.

**04.02B.** Hàng thật 1, cột đoán 0: ô có giá trị 4.


## 04.03 — Mất cân bằng lớp và baseline phân loại

**04.03A.** Accuracy=980/1000=98%, recall dương=0/20=0.

**04.03B.** Bản sao hoặc mẫu rất gần nhau có thể nằm ở cả hai phía, khiến đánh giá không còn phản ánh mẫu mới độc lập.


## 04.04 — Ngưỡng quyết định khác với chất lượng xếp hạng

**04.04A.** Tất cả dương: TP=2,FP=2,FN=0; precision=0.5,recall=1,F1=2/3.

**04.04B.** Không như một đánh giá cuối độc lập. Dùng validation hoặc thiết kế CV phù hợp để chọn, giữ test cho phương án đã chốt.


## 04.05 — Điểm xác suất, hiệu chuẩn và nhiều lớp

**04.05A.** Không. Ranking có thể tốt trong khi điểm xác suất lệch; cần đánh giá calibration riêng trên dữ liệu phù hợp.

**04.05B.** Để mỗi cột score được gắn đúng tên lớp; đổi thứ tự hoặc quên ánh xạ làm API diễn giải sai.


## 05.01 — Cây quyết định: chia dữ liệu bằng những câu hỏi

**05.01A.** 1−(3/4)²−(1/4)²=0.375.

**05.01B.** Cây có thể khớp nhiễu và overfit; cần xem hiệu quả/độ ổn định trên validation/CV.


## 05.02 — Random Forest: nhiều cây và giảm phụ thuộc một lần học

**05.02A.** Trung bình=0.4, nhãn 0 theo ngưỡng 0.5.

**05.02B.** Không. Các cây dùng lại thông tin từ cùng dữ liệu gốc; ngẫu nhiên không tạo nhãn/quan sát mới độc lập.


## 05.03 — Boosting: các model sau sửa phần model trước còn thiếu

**05.03A.** Dự đoán [3,7], MSE=0 trên đúng hai mẫu minh họa.

**05.03B.** Vì mô hình tối ưu theo loss và không gian điểm của nó; cập nhật thường theo gradient/score phù hợp, không tùy ý cộng vào xác suất.


## 05.04 — KNN: dự đoán từ các hàng gần nhất

**05.04A.** Các điểm 2,1,8 gần nhất có nhãn 0,0,1; dự đoán 0.

**05.04B.** Không. Mỗi hàng train có thể tự là hàng gần nhất; cần dữ liệu giữ riêng phù hợp.


## 05.05 — SVM: ranh giới và khoảng cách biên

**05.05A.** Không. Điểm quyết định không tự là xác suất trong [0,1].

**05.05B.** Để từng fold fit thang đo từ phần train của fold và dùng cùng biến đổi khi chấm phần giữ riêng.


## 05.06 — Naive Bayes: xác suất và giả định độc lập có điều kiện

**05.06A.** 0.08/(0.08+0.016)=5/6≈0.833333.

**05.06B.** Không theo giao ước đầu vào không âm của estimator đó; cần chọn biến đổi và biến thể phù hợp.


## 06.01 — Underfit, overfit và khoảng cách train/validation

**06.01A.** Depth=4 với validation F1=0.72.

**06.01B.** Không. Có thể do đặc trưng yếu, sai mục tiêu/nhãn, cấu hình hoặc model chưa phù hợp; cần điều tra.


## 06.02 — Cross-validation và pipeline trong từng fold

**06.02A.** Fit 16, chấm 4 trong mỗi lượt.

**06.02B.** Không. Scaler đã thấy fold chấm. Đặt scaler cùng estimator trong Pipeline đưa vào CV.


## 06.03 — Grid search, metric lựa chọn và đọc kết quả

**06.03A.** 3×2×4=24 fit fold.

**06.03B.** −3, tương ứng MAE=3 thay vì 8.


## 06.04 — Feature engineering và permutation importance

**06.04A.** Không. Model có thể dùng cột kia thay thế; importance phụ thuộc dữ liệu/model và tương quan.

**06.04B.** Không. Bước lựa chọn đã phụ thuộc test; cần dùng dữ liệu phát triển phù hợp.


## 06.05 — Phân tích lỗi, lát cắt và cách cải thiện có bằng chứng

**06.05A.** Không. Kích thước, độ bất định và dữ liệu khác nhau cần được xét; 3 mẫu rất ít bằng chứng.

**06.05B.** Việc test trước đã ảnh hưởng phát triển, thay đổi nào được làm và thiết kế đánh giá tiếp theo; không coi test cũ như chưa được xem.


## 07.01 — KMeans: gán cụm rồi cập nhật tâm

**07.01A.** Mean từng nhóm là 3 và 11.

**07.01B.** Không. Cần xét mục tiêu, ổn định, ý nghĩa nhóm và độ phức tạp; tiêu chí có xu hướng giảm theo k.


## 07.02 — DBSCAN: nhóm theo mật độ và điểm nhiễu

**07.02A.** Không. Chỉ có chính nó trong lân cận, không đủ min_samples=2.

**07.02B.** Không. Nó chỉ khác theo thước đo/cấu hình; cần kiểm tra nguồn và ý nghĩa trước khi kết luận.


## 07.03 — PCA: nén theo hướng biến thiên

**07.03A.** Dot=2/√2=√2.

**07.03B.** Không. Phương sai là tiêu chí của biểu diễn, không phải metric nhãn; cần đánh giá nhiệm vụ cuối.


## 07.04 — Bất thường: khác biệt theo model, chưa chắc là lỗi

**07.04A.** Không. Đó là quy ước bất thường của estimator, khác ý nghĩa và mã nhãn của bài phân loại.

**07.04B.** Không. Đây là giả định/cấu hình ảnh hưởng ngưỡng cảnh báo, không là nhãn thật được xác minh.


## 08.01 — Project tổng hợp: mỗi lớp chịu trách nhiệm gì

**08.01A.** Không. Route gọi service dùng pipeline đã fit; median/model phải nhất quán với artifact.

**08.01B.** Vì chưa có trách nhiệm lưu/truy vấn database. Tách lớp theo công việc thật, không thêm lớp rỗng chỉ theo tên.


## 08.02 — Chạy train và hiểu chính xác tập nào được dùng

**08.02A.** 28 lượt fit fold.

**08.02B.** Không. Model thay đổi có thể làm điểm thay đổi; cần một thiết kế chọn/nghiệm thu threshold phù hợp.


## 08.03 — Đọc report, lỗi và model card như một người kiểm chứng

**08.03A.** split_manifest.csv cùng các kiểm tra ID; cần kiểm tra giao và tổng số lượng.

**08.03B.** Không. Đây là dữ liệu tự tạo và điều kiện đã nêu; dữ liệu thật cần thiết kế/đánh giá riêng.


## 08.04 — Lưu pipeline, ngưỡng và phiên bản cùng nhau

**08.04A.** Vì nhãn quyết định thay đổi theo threshold dù probability model giữ nguyên.

**08.04B.** Không trong thiết kế này. Load joblib có thể thực thi code; chỉ dùng artifact tin cậy đã quản lý.


## 08.05 — API: từ JSON tới điểm số và nhãn

**08.05A.** Không. 200 xác nhận xử lý/giao ước; cần nhãn thật để chấm đúng sai dự đoán.

**08.05B.** Từ imputer/scaler trong pipeline đã fit trên train; không tính lại từ request.


## 08.06 — Hoàn thành chặng: tự làm một vòng và giải thích được

**08.06A.** Ví dụ: split manifest, baseline/CV report, bảng lỗi test, pipeline lưu/nạp nhất quán, test API khớp offline; cần giải thích tương ứng.

**08.06B.** Không. Kỷ luật lựa chọn và đánh giá vẫn giữ; model phức tạp không thay vai trò các tập.
