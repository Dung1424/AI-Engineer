# Học repo 09 từ đầu

Mục tiêu là trả lời được: model học từ gì, được kiểm như thế nào, dự đoán đang dùng phiên bản nào và khi nào kết quả không đáng tin. Chưa cần học hết toán trước khi chạy; hãy đọc ý nghĩa, tính một ví dụ nhỏ rồi nối với code.

## Buổi 1 — Biến một câu hỏi thành dữ liệu

Giả sử vừa kết thúc giờ 10–11. Bạn biết số người đang hoạt động, lưu lượng, tỷ lệ lỗi, độ trễ và số yêu cầu hỗ trợ trong giờ vừa qua. Bạn muốn dự đoán số yêu cầu trong giờ 11–12 để chuẩn bị nhân lực. Đây là **hồi quy**, vì kết quả là một con số.

Một dòng dữ liệu có hai phần:

| Phần | Ví dụ | Khi nào biết? |
| --- | --- | --- |
| Feature `previous_tickets` | 105 yêu cầu giờ vừa qua | Tại lúc dự đoán |
| Feature `error_rate` | 0.015, tức 1.5% | Tại lúc dự đoán |
| Target `next_hour_tickets` | 92 yêu cầu giờ kế tiếp | Sau khi giờ kế tiếp kết thúc |
| Nhãn kiểm tra `incident` | 1: người tạo dữ liệu đánh dấu có sự cố | Dùng đối chiếu bài toán cảnh báo |

Nếu gửi target vào đầu vào, model đã nhìn đáp án: đó là leakage. Nếu lấy trung bình/chuẩn hóa bằng cả dữ liệu tương lai trước khi chia tập, cũng có thể làm rò rỉ thông tin. Repo dùng whitelist bảy feature; không gửi target hoặc incident khi suy luận.

Thực hành: mở tab Dữ liệu, chọn hai dòng liên tiếp. Kiểm `previous_tickets` dòng sau bằng `next_hour_tickets` dòng trước. Viết ra một ví dụ đầu vào chỉ gồm thông tin đã biết. Bạn đạt yêu cầu buổi này khi giải thích được tại sao không thể có MAE thực tế ngay sau một dự đoán mới chưa có kết quả thật.

## Buổi 2 — Hiểu cách model được học và kiểm

Baseline luôn đoán trung bình target của train. Nếu train có target 80, 100, 120, baseline luôn dự đoán 100. Đây là mốc đơn giản để kiểm xem model phức tạp có hữu ích không.

Random Forest gồm nhiều cây quyết định. Mỗi cây chia dữ liệu theo điều kiện, chẳng hạn lưu lượng lớn hơn một mức nào đó, rồi dự đoán từ các mẫu ở lá. Kết quả là trung bình dự đoán các cây. Repo dùng 80 cây, độ sâu tối đa 6, ít nhất 3 mẫu ở lá, seed 42. Cây học các ranh giới từ train; không có công thức nghiệp vụ viết sẵn để trả đúng target.

Không shuffle chuỗi này: muốn mô phỏng học quá khứ để dùng trong tương lai. Với 720 dòng:

| Phần | Bản ghi, đếm từ 1 | Công việc |
| --- | --- | --- |
| Train | 1–432 | Fit baseline, Random Forest, Isolation Forest và thống kê đầu vào |
| Bỏ cách | 433 | Không fit hoặc tính metrics |
| Validation | 434–577 | Chọn ứng viên có MAE thấp nhất |
| Bỏ cách | 578 | Không fit hoặc tính metrics |
| Test | 579–720 | Báo cáo khả năng khái quát của model đã chọn |

Vì target của dòng t là giờ kế tiếp, bỏ cách một dòng ngăn target ở cuối phần trước chạm thời điểm quan sát đầu phần sau. Cách chia cần được thiết kế lại nếu thay horizon hoặc cách tạo feature. Repo giữ model đã fit trên train, không fit lại train+validation sau khi chọn.

Với n dòng, code lấy `floor(0.6*n)` dòng train, `floor(0.2*n)` validation, bỏ hai dòng, phần còn lại test. Đây là một lần holdout theo thời gian, chưa phải cross-validation nhiều cửa sổ.

### Đọc sai số bằng một ví dụ

Thực tế là [80, 100, 120], dự đoán [90, 90, 120]. Lỗi có dấu [10, -10, 0], lỗi tuyệt đối [10, 10, 0].

- MAE = (10 + 10 + 0) / 3 = **6.67 yêu cầu**. Cùng đơn vị target, dễ giải thích.
- RMSE = căn((100 + 100 + 0) / 3) = **8.16 yêu cầu**. Lỗi lớn bị phạt mạnh hơn do bình phương.
- R² so phần lỗi bình phương với mức biến thiên của target quanh trung bình. Có thể âm khi model kém hơn mốc trung bình của tập đang đánh giá. Repo trả null khi target không có phương sai.

MAE là mức lỗi trung bình quá khứ, không phải “mỗi dự đoán chắc chắn sai dưới 6.67”, cũng không phải khoảng tin cậy. Thực hành: tự tính MAE ba cặp khác, rồi so model và baseline trên cả validation/test. Không đổi model liên tục theo test rồi vẫn gọi đó là test độc lập.

## Buổi 3 — Phân biệt bất thường và sai dự đoán

Isolation Forest chỉ nhìn bốn chỉ số vận hành: người dùng, lưu lượng, tỷ lệ lỗi, độ trễ. Model tạo những phép chia ngẫu nhiên; điểm dễ bị tách riêng thường được xem là khác thường hơn. Repo fit 100 cây trên train, không đưa nhãn incident vào fit.

Repo đổi chiều score thành `raw_score = -score_samples(X)` để điểm cao hơn nghĩa là khác thường hơn. Lấy quantile 95% của điểm train nếu chọn đuôi 5%. Chỉ cảnh báo khi `raw_score > threshold`; điểm bằng ngưỡng không cảnh báo. Không dùng trực tiếp `predict()` hay ngưỡng mặc định của thư viện.

Đuôi 5% là cách đặt ngưỡng, **không phải xác suất 5% có sự cố**, không bảo đảm đúng 5% dữ liệu tương lai bị cảnh báo. Điểm lặp tại ngưỡng cũng có thể làm tỷ lệ train không đúng chính xác 5%.

| Kết quả | Cảnh báo | Incident thật | Ý nghĩa |
| --- | --- | --- | --- |
| TP | Có | 1 | Bắt được sự cố |
| FP | Có | 0 | Cảnh báo nhầm |
| FN | Không | 1 | Bỏ sót sự cố |
| TN | Không | 0 | Đúng khi không cảnh báo |

Precision = TP/(TP+FP): trong các cảnh báo có nhãn, bao nhiêu đúng? Recall = TP/(TP+FN): trong các sự cố có nhãn, bắt được bao nhiêu? Mẫu test có TP=7, FP=0, FN=4: precision 100% nhưng recall chỉ 63.64%. Mẫu ít, hư cấu; không suy ra chất lượng thật. Nhãn trống không được tự tính là 0. Mẫu số bằng 0 thì chỉ số tương ứng là null.

Một đợt tải cao hợp lệ có thể khác thường mà không phải sự cố. Một sự cố nhẹ có thể nằm trong vùng model xem là bình thường. Một model dự đoán sai cũng chưa chắc chỉ số vận hành khác thường. Mẫu shifted-load cố tình minh họa trường hợp cuối.

Thực hành: lọc FP/FN trên validation và test; mở từng dòng. Chỉ thay ngưỡng dựa trên mục tiêu vận hành và tập phát triển phù hợp. Nếu đã dùng test để thử ngưỡng, cần một giai đoạn giữ lại mới để đánh giá cuối.

## Buổi 4 — Dùng model có dấu vết

Một lần chạy giữ dữ liệu nguồn, hash, thứ tự feature, phiên bản thư viện, cấu hình, metrics, threshold và artifact. Khi suy luận, backend tải đúng artifact đã lưu, kiểm hash/phiên bản, tạo kết quả rồi lưu đầu vào và fingerprint. Không tự lấy model “mới nhất” giữa chừng.

Màn hình chênh lệch median/min–max giúp bạn đọc đầu vào khác train ở đâu. Nó không phải giải thích nhân quả hay attribution của Isolation Forest. Feature importance hiển thị là impurity importance của ứng viên Random Forest; không chứng minh một feature gây ra yêu cầu hỗ trợ.

Thử dự đoán một dòng test đã có điểm: kết quả phải khớp với dự đoán lưu của cùng run. Thay form sau khi suy luận: kết quả cũ vẫn thuộc đầu vào đã lưu. Mở lại lịch sử, kiểm hash và giá trị đầu vào. Đánh giá thủ công không sửa nhãn gốc hay metrics; muốn retrain cần một quy trình tạo dữ liệu huấn luyện mới có kiểm soát.

## Học đến mức nào là đủ cho repo này?

Bạn cần tự mô tả được feature/target/horizon; tính MAE và đọc confusion matrix; giải thích được baseline, split theo thời gian và leakage; chạy train, tải lại artifact và chỉ ra một ca thất bại. Chưa cần tự chứng minh toàn bộ thuật toán cây hoặc triển khai Isolation Forest từ đầu.

Bài nâng cao hợp lý: backtest nhiều cửa sổ; so baseline theo mùa và dự đoán bằng giá trị giờ trước; học feature lịch bằng sin/cos; thử giám sát sai số sau khi target thật đến. Mỗi thay đổi phải chỉ rõ lúc feature có sẵn và giữ một giai đoạn đánh giá cuối chưa bị dùng để chỉnh model.
