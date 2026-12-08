# Bài 07.03 — PCA: nén theo hướng biến thiên

## Hai cột có thể mang nhiều thông tin trùng

Các điểm [1,1],[2,2],[3,3] nằm trên một đường chéo. Sau khi trừ mean [2,2], các điểm là [−1,−1],[0,0],[1,1]. Hướng đơn vị d=[1,1]/√2 cho tọa độ chiếu lần lượt [−√2,0,√2]. Một số giữ được vị trí dọc đường thay cho hai số.

![Từ hai tọa độ đã center tới một tọa độ trên hướng chéo](../../figures/pca-projection.png)

Màu của mỗi điểm giữ nguyên giữa hai hình. Trong ví dụ thẳng hàng này, tọa độ vuông góc với đường chéo đều bằng 0 nên bỏ chiều đó không làm mất vị trí của ba điểm. Dữ liệu thật không nhất thiết nằm trên một đường, nên giảm chiều thường mất một phần thông tin.

PCA tìm các hướng trực giao theo tiêu chí giữ phương sai. Component đầu giữ nhiều phương sai nhất, các component sau giữ phần còn lại theo ràng buộc. Chưa cần tự phân rã ma trận lớn; cần hiểu phép trừ mean, hướng chiếu và thông tin bị bỏ.

## Phương sai không đồng nghĩa mục tiêu dự đoán

Một chiều biến thiên lớn có thể là nhiễu không giúp nhãn. Giữ 95% variance không có nghĩa giữ 95% độ chính xác hoặc 95% ngữ nghĩa. Phải đánh giá tác động lên nhiệm vụ cuối.

PCA center dữ liệu theo cấu hình estimator, nhưng không tự chuẩn hóa mọi cột về cùng std. Nếu cần scale theo đơn vị, thêm scaler trước PCA trong pipeline. Fit cả hai trên train/fold, không đưa dữ liệu giữ riêng vào việc học hướng.

## Đọc kết quả

explained_variance_ratio_ báo phần phương sai các component giữ theo dữ liệu đã fit. Dấu của một component có thể bị đảo mà biểu diễn hình học tương đương; không đặt nhãn nghiệp vụ chỉ từ dấu trục.

## Áp dụng

Dùng PCA để khảo sát/nén đặc trưng hoặc thử trước model khi hợp mục tiêu. Biểu diễn 2D để vẽ giúp quan sát nhưng có thể bỏ cấu trúc quan trọng ở chiều khác. Chọn số component bằng quy trình đánh giá phù hợp nếu nó ảnh hưởng model cuối.

Bài này nối với vector/dot ở chặng toán; eigen/SVD có thể đọc sâu thêm khi cần hiểu cách tìm các hướng, không bắt buộc chứng minh hết trước lần thực hành đầu.

## Tự làm

**07.03A.** Chiếu điểm đã center [1,1] lên d=[1,1]/√2 được bao nhiêu?

**07.03B.** PCA giữ 90% phương sai có nghĩa classifier chắc giữ 90% accuracy không?

[Lời giải: tìm mã 07.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự chiếu được ví dụ nhỏ và giải thích đúng ý nghĩa explained variance cùng nguy cơ fit PCA sai tập.

[Mục lục phần](../README.md) · [Bài trước](../../07-unsupervised-learning/lessons/02-dbscan.md) · [Bài tiếp](../../07-unsupervised-learning/lessons/04-anomaly-detection.md)
