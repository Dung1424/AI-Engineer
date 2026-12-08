# Bài 05.02 — Random Forest: nhiều cây và giảm phụ thuộc một lần học

## Vì sao một cây không ổn định

Thay một vài mẫu có thể làm cây chọn split đầu khác rồi kéo theo cấu trúc khác. Random Forest huấn luyện nhiều cây với ngẫu nhiên trong mẫu và lựa chọn đặc trưng, sau đó tổng hợp dự đoán để giảm phụ thuộc vào một cây.

Bootstrap lấy mẫu có hoàn lại từ train, nên một hàng có thể được lấy nhiều lần trong mẫu của một cây. Điều này không tạo thêm quan sát độc lập mới; nó tạo những bộ huấn luyện khác nhau từ dữ liệu đã có.

## Cách tổng hợp

Với classifier, một cách triển khai như scikit-learn trung bình các xác suất lớp từ cây rồi tạo nhãn. Ví dụ ba cây cho p=[0.2,0.6,0.8], trung bình≈0.5333. Nó khác việc chỉ đếm hai trong ba cây vượt 0.5; cần biết estimator đang tổng hợp gì.

Cây càng tương quan nhau thì việc gộp càng ít lợi ích. Ngẫu nhiên đặc trưng ở split giúp tăng đa dạng. Số cây, độ sâu và kích thước lá ảnh hưởng chi phí, độ linh hoạt và score.

## Không tự chữa dữ liệu sai

Forest không ngăn leakage, nhãn sai hoặc phân bố tương lai đổi. Thêm nhiều cây làm tính toán/mô hình lớn hơn và thường giảm độ ngẫu nhiên của trung bình, không bảo đảm sửa bias do đặc trưng thiếu.

## Áp dụng

Capstone so một lưới forest nhỏ với logistic regression bằng cùng CV train và AP. Giữ n_jobs=1 để dễ chạy trên máy cá nhân. Đọc cả score, thời gian/kích thước và lỗi, không chốt forest chỉ vì nó có nhiều cây.

Feature importance dựa vào impurity có thể thiên lệch theo loại đặc trưng; ở phần đánh giá sẽ xem permutation importance trên dữ liệu giữ riêng và giới hạn diễn giải của nó.

## Tự làm

**05.02A.** Ba cây cho xác suất 0.1,0.4,0.7. Điểm trung bình và nhãn theo ngưỡng repo 0.5 là gì?

**05.02B.** Có 100 cây thì dữ liệu train có tự tăng thành 100 lần số quan sát độc lập không?

[Lời giải: tìm mã 05.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải thích bootstrap/đa dạng và phép tổng hợp, biết forest cần cùng kỷ luật đánh giá như model khác.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/01-decision-trees.md) · [Bài tiếp](../../05-model-families/lessons/03-gradient-boosting.md)
