# Bài 03.01 — Mô tả dữ liệu: trung tâm và hình dạng phân bố

## Một con số tóm tắt giữ lại điều gì

Hai dãy [4,4,4] và [0,4,8] đều có trung bình 4, nhưng dãy đầu đồng đều còn dãy sau phân tán. Vì vậy trước khi tính một metric, cần xem các giá trị thô hoặc phân bố của chúng.

Mean là tổng chia số phần tử. Với [2,4,6], tổng 12 chia 3 được 4. Có thể hiểu là chia đều tổng cho các phần tử. Median là số ở giữa dãy đã sắp xếp; cùng dãy có median 4.

Với số phần tử chẵn, một cách chọn median thường dùng là trung bình hai số giữa: [2,4,6,100] có median (4+6)/2=5, trong khi mean=112/4=28. Giá trị 100 kéo mean về phía nó. Chọn mean hay median tùy câu hỏi; không có lý do tự xóa 100 chỉ vì nó lớn.

## Vẽ phân bố bằng đếm nhóm

Histogram chia trục giá trị thành các khoảng rồi đếm số quan sát trong mỗi khoảng. Với [2,4,6,100], khoảng [0,10) chứa 3, [10,100) chứa 0, [100,110) chứa 1. Ký hiệu [0,10) gồm 0 nhưng không gồm 10.

Cách chia khoảng ảnh hưởng điều ta nhìn thấy. Nếu gộp cả 0–110 thành một cột, chỉ còn biết có bốn quan sát và mất cấu trúc. Khi đọc histogram, xem ranh giới khoảng và chiều cao cột biểu diễn số đếm hay mật độ.

## Percentile nói về vị trí

Percentile 80 là một mốc vị trí quanh mức 80% dữ liệu nằm phía dưới hoặc bằng, theo quy ước tính đã chọn. Các thư viện có thể nội suy khác nhau. Ví dụ dùng cách nearest-rank cho [1,2,3,4,100]: vị trí ceil(0.8×5)=4, nên P80=4. Đây là một quy ước minh họa, không mặc định mọi phần mềm cho đúng 4.

## Áp dụng

Với thời gian xử lý request hoặc dữ liệu đầu vào model, kiểm tra số lượng, mean, median và phân bố trước khi chọn một giá trị đại diện. Mean phù hợp khi quan tâm tổng chia quy mô; median ít bị kéo bởi một số giá trị lớn. Đọc cả hai giúp phát hiện phân bố lệch và đặt câu hỏi về nguồn dữ liệu.

## Tự làm

**03.01A.** Tính mean và median của [1,2,3,10]. Vì sao chúng khác nhau?

**03.01B.** Dùng nearest-rank để lấy P80 của [2,3,5,7,20]. Có nên so trực tiếp với một thư viện chưa biết phương pháp percentile không?

[Lời giải để đối chiếu](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn và diễn giải được mean/median, đọc số đếm trong histogram và biết percentile cần một quy ước tính.

[Mục lục phần](../README.md) · [Bài trước](../../02-linear-algebra/lessons/07-linear-transformations.md) · [Bài tiếp](../../03-statistics/lessons/02-variance-and-standard-deviation.md)
