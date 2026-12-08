# Bài 07.02 — DBSCAN: nhóm theo mật độ và điểm nhiễu

## Nhóm không nhất thiết quanh một tâm tròn

DBSCAN dùng lân cận theo khoảng cách eps và số điểm tối thiểu min_samples để nhận vùng mật độ. Theo cách đếm của sklearn, điểm đang xét cũng được tính trong lân cận min_samples.

Với [0,0.1,0.2,5], eps=0.15,min_samples=2, ba điểm đầu kết nối thành một nhóm, điểm 5 không có đủ hàng xóm và được đánh dấu noise. Trong sklearn, nhãn noise thường là −1; nó không có nghĩa nhãn nghiệp vụ “xấu”.

## Các vai trò điểm

Core point có đủ điểm trong lân cận. Border point có thể gần core nhưng không tự đủ mật độ. Noise không gắn vào cụm theo cấu hình đang chọn. Những khái niệm này giải thích cách nhóm có thể theo hình dạng khác tâm KMeans.

## Đổi cấu hình và thang đo

eps quá nhỏ tạo nhiều noise/cụm vụn, quá lớn có thể gộp vùng khác nhau. min_samples cũng ảnh hưởng yêu cầu mật độ. Scale và metric khoảng cách vẫn quan trọng; đổi đơn vị một cột có thể đổi toàn bộ lân cận.

Không cần chỉ định số cụm trước không đồng nghĩa không cần lựa chọn siêu tham số. Dữ liệu có mật độ rất khác nhau có thể khó với một cấu hình DBSCAN duy nhất.

## Áp dụng và giới hạn API

DBSCAN trong sklearn không có một predict chung giống KMeans để gán tùy ý các mẫu mới sau fit. Nếu sản phẩm cần phục vụ online, phải thiết kế cách gán/cập nhật phù hợp hoặc chọn công cụ khác, không mặc định mọi estimator có cùng API.

Lab minh họa nhóm/noise trên dữ liệu nhỏ. Kiểm tra các điểm noise bằng ngữ cảnh trước khi xóa: điểm hiếm có thể có giá trị hoặc là trường hợp thật cần phục vụ.

## Tự làm

**07.02A.** Với eps=0.15,min_samples=2, điểm 5 ở ví dụ có thành core không?

**07.02B.** Noise có tự chứng minh dữ liệu nhập sai không?

[Lời giải: tìm mã 07.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Giải thích core/border/noise, tác động eps và giới hạn khi muốn dùng kết quả cho mẫu mới.

[Mục lục phần](../README.md) · [Bài trước](../../07-unsupervised-learning/lessons/01-kmeans.md) · [Bài tiếp](../../07-unsupervised-learning/lessons/03-pca.md)
