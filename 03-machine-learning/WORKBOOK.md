# Bài luyện Machine Learning

Mỗi bài nhỏ có hai câu. Ghi cách tính/lý do trước khi mở [đáp án](WORKBOOK_ANSWERS.md). Mã 04.02 là bài 02 của phần 04.


## 01.01 — Machine Learning học điều gì từ dữ liệu?

[Bài đọc](01-foundations/lessons/01-what-learning-means.md)

**01.01A.** Phân biệt model y_hat=2x+1 và thuật toán tìm ra số 2,1.

**01.01B.** Một chương trình dự đoán gọi 100 lần có nhất thiết làm model học thêm không?


## 01.02 — Mẫu, đặc trưng, nhãn và thời điểm quan sát

[Bài đọc](01-foundations/lessons/02-samples-features-and-targets.md)

**01.02A.** Có 120 ticket, mỗi ticket 4 đặc trưng. X và y cho một mục tiêu nhị phân có shape nào?

**01.02B.** Cột số lần khách đã được gọi lại sau khi đóng ticket có nên dùng để dự đoán ngay lúc tạo ticket không?


## 01.03 — Hồi quy, phân loại và học không giám sát

[Bài đọc](01-foundations/lessons/03-types-of-learning.md)

**01.03A.** Dự đoán số phút chờ và dự đoán nhãn chờ lâu/không lâu là cùng loại bài toán không?

**01.03B.** KMeans cho cụm 2 có nghĩa là nhãn thật “khách quan trọng” không?


## 01.04 — fit, predict, tham số và siêu tham số

[Bài đọc](01-foundations/lessons/04-fit-predict-and-parameters.md)

**01.04A.** coef_ của hồi quy và max_depth của cây thuộc hai nhóm nào?

**01.04B.** StandardScaler.transform trên test có được tính lại mean từ test không?


## 01.05 — Model đầu tiên với scikit-learn: đọc từng dòng

[Bài đọc](01-foundations/lessons/05-first-model.md)

**01.05A.** Vì sao [[1],[2],[3]] phù hợp X một đặc trưng hơn [1,2,3] trong ví dụ estimator này?

**01.05B.** Nếu train khớp cả ba mẫu, đã đủ đưa dự báo vào sản phẩm chưa? Cần làm gì tiếp?


## 02.01 — Định nghĩa bài toán trước khi chọn thuật toán

[Bài đọc](02-data-and-splitting/lessons/01-task-contract.md)

**02.01A.** Nếu nhãn thay từ cần follow-up trong một ngày sang trong một tháng, có còn cùng bài toán như cũ không?

**02.01B.** Vì sao cần ghi lớp dương 1 có nghĩa gì trước khi nói recall?


## 02.02 — Khảo sát CSV và kiểm tra giao ước dữ liệu

[Bài đọc](02-data-and-splitting/lessons/02-exploring-and-validating.md)

**02.02A.** Có nên điền nhãn thiếu bằng lớp phổ biến để giữ mọi hàng train không?

**02.02B.** Hai dòng cùng ticket_id nhưng thời điểm khác nhau có nhất thiết là duplicate phải xóa không?


## 02.03 — Điền thiếu, mã hóa nhóm và chuẩn hóa trong pipeline

[Bài đọc](02-data-and-splitting/lessons/03-missing-values-and-encoding.md)

**02.03A.** Train [1,3,thiếu,9] có median nào để điền? Vì sao không tính lại median từ một request mới?

**02.03B.** Vì sao mã nhóm [0,1,2] có thể không phù hợp KNN cho email/chat/phone?


## 02.04 — Chia train, validation, test và stratify

[Bài đọc](02-data-and-splitting/lessons/04-train-validation-test.md)

**02.04A.** Có 1,000 hàng, tách 20% test rồi 25% phần còn lại làm validation. Kích thước ba tập là bao nhiêu?

**02.04B.** Dùng validation để chọn threshold rồi báo score trên validation như một đánh giá độc lập cuối có đúng không?


## 02.05 — Rò rỉ dữ liệu, thời gian và nhóm đối tượng

[Bài đọc](02-data-and-splitting/lessons/05-leakage-time-and-groups.md)

**02.05A.** Cắt 10 đoạn từ cùng cuộc gọi rồi chia ngẫu nhiên vào train/test có phù hợp để đánh giá cuộc gọi mới không?

**02.05B.** Một Pipeline đã có StandardScaler có tự ngăn cột doanh thu sau ngày dự báo bị đưa vào X không?


## 03.01 — Baseline: điểm bắt đầu trước model phức tạp

[Bài đọc](03-regression/lessons/01-baselines.md)

**03.01A.** Train y=[2,4,9], tính dự đoán baseline mean và median.

**03.01B.** Có nên dùng mean y_test làm baseline test không?


## 03.02 — Hồi quy tuyến tính: hệ số được tìm như thế nào

[Bài đọc](03-regression/lessons/02-linear-regression.md)

**03.02A.** Với w=2,b=5, x tăng từ 3 lên 4 làm dự đoán thay đổi bao nhiêu?

**03.02B.** Residual thật−dự đoán và error dự đoán−thật có cho MSE khác nhau không?


## 03.03 — Nhiều đặc trưng, tương tác và phân tích residual

[Bài đọc](03-regression/lessons/03-multiple-features-and-residuals.md)

**03.03A.** Với X=[3,2], weights=[2,4],bias=1, dự đoán và residual khi y=17 bằng bao nhiêu?

**03.03B.** Model thêm một cột giảm lỗi train nhưng tăng lỗi validation. Có đủ cơ sở giữ cột vì train tốt hơn không?


## 03.04 — Regularization: hạn chế độ linh hoạt của model

[Bài đọc](03-regression/lessons/04-regularization.md)

**03.04A.** Với hai phương án ở trên nhưng alpha=0, phương án nào có mục tiêu thấp hơn?

**03.04B.** Nếu scale một cột từ mét sang cm mà giữ nguyên penalty, có nên mặc định bài toán regularization không đổi không?


## 03.05 — MAE, RMSE, R² và đọc kết quả theo đơn vị

[Bài đọc](03-regression/lessons/05-regression-metrics.md)

**03.05A.** Với thật [2,4], dự đoán [2,6], tính MAE, MSE, RMSE.

**03.05B.** R² âm có nhất thiết là lỗi code không?


## 04.01 — Logistic regression: từ điểm số tới lớp

[Bài đọc](04-classification/lessons/01-logistic-regression.md)

**04.01A.** Tính sigmoid khi z=0. Nếu ngưỡng repo dùng p≥0.5, nhãn là gì?

**04.01B.** Vì sao nên đọc classes_ trước khi lấy một cột predict_proba?


## 04.02 — Confusion matrix, precision, recall và F1

[Bài đọc](04-classification/lessons/02-confusion-matrix.md)

**04.02A.** TP=8,FP=2,FN=4,TN=6. Tính precision, recall và accuracy.

**04.02B.** Matrix [[6,2],[4,8]] theo giao ước hàng thật/cột đoán, thứ tự [0,1], có FN ở đâu?


## 04.03 — Mất cân bằng lớp và baseline phân loại

[Bài đọc](04-classification/lessons/03-imbalance-and-baselines.md)

**04.03A.** Có 1,000 mẫu, 20 dương. Luôn đoán âm có accuracy và recall dương bao nhiêu?

**04.03B.** Vì sao nhân bản lớp hiếm trước khi chia train/test có thể làm score lạc quan?


## 04.04 — Ngưỡng quyết định khác với chất lượng xếp hạng

[Bài đọc](04-classification/lessons/04-thresholds-and-ranking.md)

**04.04A.** Với ví dụ trên, threshold=0.1 cho precision/recall/F1 bao nhiêu?

**04.04B.** Có nên thử 100 threshold trên test rồi báo threshold tốt nhất trên chính test không?


## 04.05 — Điểm xác suất, hiệu chuẩn và nhiều lớp

[Bài đọc](04-classification/lessons/05-probability-and-calibration.md)

**04.05A.** Model có AUC cao nhưng các score 0.9 chỉ có khoảng 0.6 dương trong nhóm tương ứng. Có thể nói ranking và calibration đều tốt không?

**04.05B.** Một model ba lớp trả ba xác suất. Vì sao phải giữ ánh xạ classes_ khi đưa vào API?


## 05.01 — Cây quyết định: chia dữ liệu bằng những câu hỏi

[Bài đọc](05-model-families/lessons/01-decision-trees.md)

**05.01A.** Tính Gini của nút có 3 dương,1 âm.

**05.01B.** Vì sao tăng max_depth làm train score tốt hơn chưa đủ để chọn cây sâu nhất?


## 05.02 — Random Forest: nhiều cây và giảm phụ thuộc một lần học

[Bài đọc](05-model-families/lessons/02-random-forests.md)

**05.02A.** Ba cây cho xác suất 0.1,0.4,0.7. Điểm trung bình và nhãn theo ngưỡng repo 0.5 là gì?

**05.02B.** Có 100 cây thì dữ liệu train có tự tăng thành 100 lần số quan sát độc lập không?


## 05.03 — Boosting: các model sau sửa phần model trước còn thiếu

[Bài đọc](05-model-families/lessons/03-gradient-boosting.md)

**05.03A.** Trong ví dụ residual trên, learning_rate=1 cho dự đoán và MSE bao nhiêu nếu cây học đúng residual?

**05.03B.** Vì sao không nói mọi bước boosting classification chỉ cộng trực tiếp residual vào probability?


## 05.04 — KNN: dự đoán từ các hàng gần nhất

[Bài đọc](05-model-families/lessons/04-nearest-neighbors.md)

**05.04A.** Với dữ liệu trên, query=3,k=3, ba nhãn gần nhất là gì và lớp dự đoán nào?

**05.04B.** KNN k=1 đạt 100% trên train có chứng minh tốt trên khách hàng mới không?


## 05.05 — SVM: ranh giới và khoảng cách biên

[Bài đọc](05-model-families/lessons/05-support-vector-machines.md)

**05.05A.** SVM trả decision score=−2. Có nên trả trực tiếp nó trong trường predicted_probability không?

**05.05B.** Vì sao cần đặt scaler bên trong pipeline khi CV SVM?


## 05.06 — Naive Bayes: xác suất và giả định độc lập có điều kiện

[Bài đọc](05-model-families/lessons/06-naive-bayes.md)

**05.06A.** Với các điểm chưa chuẩn hóa 0.08 và 0.016, xác suất lớp đầu sau chuẩn hóa là bao nhiêu?

**05.06B.** Có nên đưa đặc trưng đếm từ đã StandardScaler thành âm vào MultinomialNB không?


## 06.01 — Underfit, overfit và khoảng cách train/validation

[Bài đọc](06-validation-and-tuning/lessons/01-underfit-and-overfit.md)

**06.01A.** Trong bảng trên, cây nào được chọn nếu chỉ tối đa validation F1 trong ba phương án?

**06.01B.** Train và validation cùng yếu có đủ để kết luận chắc chắn thiếu dữ liệu không?


## 06.02 — Cross-validation và pipeline trong từng fold

[Bài đọc](06-validation-and-tuning/lessons/02-cross-validation.md)

**06.02A.** Có 20 mẫu và 5-fold cơ bản. Mỗi lượt fit/chấm bao nhiêu mẫu?

**06.02B.** Fit StandardScaler trên toàn bộ train pool rồi CV classifier có giữ hoàn toàn fold chấm riêng không?


## 06.03 — Grid search, metric lựa chọn và đọc kết quả

[Bài đọc](06-validation-and-tuning/lessons/03-hyperparameter-search.md)

**06.03A.** Một grid có 3 giá trị C, 2 lựa chọn class_weight và 4 fold. Có bao nhiêu fit fold trước refit?

**06.03B.** Hai score neg_MAE là −3 và −8, chọn số nào khi muốn MAE thấp hơn?


## 06.04 — Feature engineering và permutation importance

[Bài đọc](06-validation-and-tuning/lessons/04-feature-inspection.md)

**06.04A.** Nếu hai cột gần trùng thông tin, trộn một cột cho score giảm ít có chứng minh cột đó không chứa tín hiệu không?

**06.04B.** Có nên chọn bỏ feature bằng permutation importance trên test rồi báo lại cùng test như chưa dùng tới không?


## 06.05 — Phân tích lỗi, lát cắt và cách cải thiện có bằng chứng

[Bài đọc](06-validation-and-tuning/lessons/05-error-analysis.md)

**06.05A.** Một nhóm 3 mẫu có accuracy=100%. Có đủ cơ sở nói nhóm này chắc chắn tốt hơn nhóm 300 mẫu accuracy=90% không?

**06.05B.** Sau khi đọc lỗi test và sửa feature, điều gì cần được ghi rõ khi báo kết quả vòng tiếp?


## 07.01 — KMeans: gán cụm rồi cập nhật tâm

[Bài đọc](07-unsupervised-learning/lessons/01-kmeans.md)

**07.01A.** Với nhóm [2,4] và [10,12], tâm cập nhật là gì?

**07.01B.** Inertia giảm khi tăng k từ 2 lên 10 có đủ để kết luận k=10 tốt hơn cho sản phẩm không?


## 07.02 — DBSCAN: nhóm theo mật độ và điểm nhiễu

[Bài đọc](07-unsupervised-learning/lessons/02-dbscan.md)

**07.02A.** Với eps=0.15,min_samples=2, điểm 5 ở ví dụ có thành core không?

**07.02B.** Noise có tự chứng minh dữ liệu nhập sai không?


## 07.03 — PCA: nén theo hướng biến thiên

[Bài đọc](07-unsupervised-learning/lessons/03-pca.md)

**07.03A.** Chiếu điểm đã center [1,1] lên d=[1,1]/√2 được bao nhiêu?

**07.03B.** PCA giữ 90% phương sai có nghĩa classifier chắc giữ 90% accuracy không?


## 07.04 — Bất thường: khác biệt theo model, chưa chắc là lỗi

[Bài đọc](07-unsupervised-learning/lessons/04-anomaly-detection.md)

**07.04A.** Một điểm bị gắn −1 bởi IsolationForest có phải nhãn needs_follow_up=0 của project không?

**07.04B.** contamination=0.05 có chứng minh chính xác 5% dữ liệu thật là lỗi không?


## 08.01 — Project tổng hợp: mỗi lớp chịu trách nhiệm gì

[Bài đọc](08-project-and-api/lessons/01-project-architecture.md)

**08.01A.** Route /predict có nên tự điền median bằng thống kê request và fit lại classifier không?

**08.01B.** Vì sao project CSV này chưa có repository/database vẫn hợp lý?


## 08.02 — Chạy train và hiểu chính xác tập nào được dùng

[Bài đọc](08-project-and-api/lessons/02-training-command.md)

**08.02A.** Trong project, 7 cấu hình và 4 fold tạo bao nhiêu lượt fit fold, trước các lần refit?

**08.02B.** Sau khi chọn threshold bằng model train, refit model trên train+validation có giữ nguyên phân phối điểm chắc chắn không?


## 08.03 — Đọc report, lỗi và model card như một người kiểm chứng

[Bài đọc](08-project-and-api/lessons/03-reports-and-model-card.md)

**08.03A.** File nào giúp kiểm tra một ticket có nằm trong hai tập cùng lúc không?

**08.03B.** AP≈0.834 trong bài có phải cam kết hệ thống trên ticket thật đạt tương tự không?


## 08.04 — Lưu pipeline, ngưỡng và phiên bản cùng nhau

[Bài đọc](08-project-and-api/lessons/04-artifacts-and-reproducibility.md)

**08.04A.** Vì sao giữ nguyên pipeline nhưng đổi threshold từ bundle thành 0.5 vẫn có thể làm metric API khác report?

**08.04B.** Có nên cung cấp endpoint cho client gửi một file joblib bất kỳ rồi server load trực tiếp không?


## 08.05 — API: từ JSON tới điểm số và nhãn

[Bài đọc](08-project-and-api/lessons/05-api-request-flow.md)

**08.05A.** HTTP 200 và predicted label=1 có đủ chứng minh ticket thật cần follow-up không?

**08.05B.** Một request chỉ có channel=email được chấp nhận trong project. Những trường thiếu lấy thống kê từ đâu?


## 08.06 — Hoàn thành chặng: tự làm một vòng và giải thích được

[Bài đọc](08-project-and-api/lessons/06-completion-and-next-steps.md)

**08.06A.** Nêu ba bằng chứng ngoài train score để chứng minh project có thể kiểm chứng.

**08.06B.** Khi chuyển sang mạng nơ ron, có được dùng test để thử learning rate nhiều lần rồi báo score tốt nhất như độc lập không?
