# Đánh giá và giới hạn đã quan sát

Đã chạy model scikit-learn thật qua API, JobManager và subprocess trên hai CSV mô phỏng. Script [evaluate.py](../scripts/evaluate.py) dùng database tạm, seed model 42, sklearn 1.6.1, đuôi train 5%. Bản số liệu lưu tại [evaluation-snapshot.json](evaluation-snapshot.json). Đây là kiểm tra chức năng và ví dụ học, không phải benchmark production.

## Cách đánh giá

Mỗi nguồn 720 dòng, train 432, validation 144, test 142; bỏ dòng 433 và 578. Fit chỉ trên train. Baseline và RF được chọn bằng MAE validation, hòa thì ưu tiên baseline. Giữ nguyên model train sau khi chọn, không refit. Test là đánh giá one-step ahead có quan sát thực tế giờ trước, không phải dự báo nhiều giờ tự hồi quy.

## Kết quả dự đoán

| Nguồn | Model | MAE validation | MAE test | RMSE test | R² test |
| --- | --- | ---: | ---: | ---: | ---: |
| support-load | Baseline trung bình | 13.8200 | 13.3697 | 15.5778 | -0.0046 |
| support-load | Random Forest, được chọn | 4.5686 | 4.8940 | 6.3970 | 0.8306 |
| shifted-load | Baseline trung bình | 13.8200 | 118.6746 | 119.7232 | -56.3358 |
| shifted-load | Random Forest, được chọn | 4.5686 | 115.8260 | 116.1011 | -52.9189 |

Đơn vị MAE/RMSE là yêu cầu hỗ trợ/giờ. Ở nguồn ổn định, RF giảm MAE test khoảng 63.39% so baseline. Ở nguồn thay đổi, RF vẫn hơn baseline khoảng 2.40% nhưng sai tuyệt đối hơn 115 yêu cầu/giờ: vượt baseline không tự động có nghĩa đủ tốt để sử dụng.

Train/validation của hai nguồn giống nhau; giai đoạn sau đổi quan hệ sinh target. Validation tốt không bảo đảm tương lai giữ nguyên cơ chế. App cảnh báo khi test MAE lớn hơn hai lần validation, nhưng phép so này là quy tắc đọc báo cáo, chưa phải bộ phát hiện drift đã hiệu chỉnh thống kê.

## Kết quả phát hiện bất thường

Ngưỡng raw score train = **0.5773186203**, cảnh báo khi điểm lớn hơn ngưỡng. Hai nguồn có cùng bốn chỉ số vận hành nên cùng kết quả:

| Tập | Dòng có nhãn | TP | FP | FN | TN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Validation | 144 | 6 | 1 | 0 | 137 | 85.71% | 100% |
| Test | 142 | 7 | 0 | 4 | 131 | 100% | 63.64% |

Test không có FP trong mẫu này nhưng bỏ sót 4/11 sự cố. Không mô tả kết quả là “chính xác 100%”. Incident là nhãn do generator tạo; thay bằng nhãn người thật và nguồn đại diện có thể cho kết quả rất khác.

Detector không nhận target hoặc previous_tickets; không thấy thay đổi target của shifted-load. Vì vậy cùng 7 cảnh báo test trong khi forecast hỏng. Muốn theo dõi chất lượng dự đoán phải thu target thật sau này và theo dõi sai số, cùng kiểm tra phân phối/cơ chế nghiệp vụ phù hợp.

## Kiểm tra kỹ thuật đã chạy

- 21 test backend: model thật và serialization, dữ liệu sai, chặn leakage từ nhãn/tập test, version/hash trước load, quyền sở hữu, request replay, revision conflict, export/cascade, job lỗi/ngắt và subprocess timeout.
- 12 test frontend: payload API, lọc nhiều tham số, bỏ nhãn chưa biết, retry giữ key/input, ACK xong không gửi lại train, phiên bản được ghim, phản hồi cũ, tiếp tục theo dõi job nền khi đổi phiên bản và bản nháp review.
- Ruff lint/format, pip check, TypeScript và Vite build.
- Script hai nguồn kiểm model dự đoán sau tải artifact khớp scored row, fingerprint đúng run, replay không nhân đôi và export 718 dòng đã score.
- Trình duyệt: nạp mẫu → train hoàn tất → hiện MAE/split/confusion → dự đoán mới được lưu kèm đầu vào/fingerprint; xem bố cục desktop và viewport 390×844.

Không dùng các kiểm tra trên để khẳng định hiệu năng nhiều người, độ chính xác dữ liệu thật hoặc toàn bộ môi trường OS. Artifact hash và thời gian train có thể khác giữa các lần chạy; dataset hash và thông số phải được đối chiếu đúng nguồn.

## Trước khi áp dụng dữ liệu thật

Cần kiểm thời điểm dữ liệu thực sự sẵn có; nguồn label và cách xử lý thiếu/sai; nhiều chu kỳ, mùa vụ, ngày lễ; chi phí cảnh báo nhầm và bỏ sót. Dùng backtest nhiều cửa sổ, baseline theo mùa, một giai đoạn giữ lại cuối và mục tiêu sai số có ý nghĩa nghiệp vụ. Không chọn ngưỡng dựa trên test rồi tái sử dụng chính test làm bằng chứng độc lập.

Chưa có confidence interval dự đoán, forecast nhiều bước, tự retrain, detector drift chuyên dụng hoặc giải thích nhân quả. UI min/max/median và impurity importance là công cụ mô tả có giới hạn.
