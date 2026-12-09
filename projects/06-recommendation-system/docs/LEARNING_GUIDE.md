# Hiểu hệ thống gợi ý từ đầu

## 1. Câu hỏi của repo này

Ở repo 05, bạn nhập câu tìm và hệ thống tìm nội dung liên quan tới câu đó. Ở repo 06, đầu vào chính là **lịch sử tương tác và bối cảnh**, ví dụ bạn đã xem Python, thích CNN, đang lọc chủ đề Computer Vision. Câu hỏi là: **nên đưa tài nguyên nào ra tiếp theo?**

Một lượt xem là bằng chứng yếu: có thể bạn bấm nhầm hoặc đọc rồi thấy không hợp. Một lượt thích rõ ý hơn, nhưng vẫn không phải cam kết sẽ thích mọi thứ liên quan. Vì vậy repo lưu loại tín hiệu, không gộp mọi lượt bấm thành nhãn “thích”.

## 2. Bốn phần cần hình dung

| Thành phần | Ví dụ ở ứng dụng |
| --- | --- |
| Item / tài nguyên | Bài đọc về CNN, vector, API |
| Metadata | Chủ đề, tiêu đề, mô tả, nhãn |
| Hồ sơ hiện hành | Số lượt xem đã chặn trần, trạng thái thích và ẩn của từng item |
| Cộng đồng mẫu | Nhiều hồ sơ mô phỏng từng tương tác item nào trước mốc build |

Lịch sử sự kiện dùng để đối chiếu. Trạng thái hiện hành dùng để tính gợi ý. Ví dụ đã thích rồi bỏ thích thì không được tiếp tục dùng sự kiện thích cũ như một sở thích đang bật.

## 3. Theo nội dung: gần với những gì bạn quan tâm

Model biến tiêu đề, mô tả, chủ đề và nhãn thành vector **TF-IDF**. Từ xuất hiện trong nhiều tài nguyên thường mang ít thông tin phân biệt hơn; từ/nhãn đặc trưng giúp nhận ra nội dung gần nhau. Vector được chuẩn hóa L2 rồi tính cosine giữa từng cặp item.

Đây là baseline dựa trên từ/ngữ và metadata, không phải model neural hiểu mọi cách diễn đạt. Repo không dùng body mẫu vì phần đó có đoạn hướng dẫn chung lặp lại ở nhiều item; dùng nó có thể gây nhiễu.

`Fit` ở đây học vocabulary/IDF từ catalog và dựng các thống kê tương tác từ train. Không có vòng lặp gradient như mạng nơ ron; kết quả vẫn phụ thuộc dữ liệu và phải được lưu đúng phiên bản để serving dùng lại.

Giả sử bạn thích bài CNN và đã xem bài chất lượng ảnh. Một mục về transfer learning có thể gần cả hai. Repo lấy trung bình tương đồng theo trọng số của các nguồn đang có tín hiệu dương:

$$s_{content}(i)=\frac{\sum_j w_j\,\operatorname{cosine}(i,j)}{\sum_j w_j}$$

Với mỗi nguồn, `w = min(views, 3) + 4 × liked`. Nếu nguồn đang ẩn, `w = 0`. Ví dụ tương đồng với CNN là 0,8, với ảnh chất lượng là 0,3; CNN có trọng số 4 và ảnh chất lượng có trọng số 1 thì điểm là `(4 × 0,8 + 1 × 0,3) / 5 = 0,70`.

Tổng hợp trên tất cả nguồn, không chỉ chọn một nguồn thuận lợi để tính điểm. Phần giải thích chỉ nêu nguồn **đóng góp lớn nhất** cho từng kênh, không khẳng định đó là toàn bộ nguyên nhân.

## 4. Theo cộng đồng: các item được cùng tương tác

Tạo một bảng có hàng là hồ sơ mẫu, cột là tài nguyên. Ô bằng 0 khi chưa có tương tác, 1 khi xem, 4 khi thích. Nếu một hồ sơ tương tác lặp với cùng item, recipe cộng đồng lấy **max**, không cộng vô hạn.

Hai cột có các hồ sơ quan tâm giống nhau sẽ có cosine cao. Đây là **item-based collaborative filtering**. Khi bạn thích CNN, hệ thống tìm những item có mẫu tương tác cộng đồng gần CNN; không cần bạn giống hoàn toàn một người cụ thể.

Recipe hiện tại giảm sự tự tin của cặp ít dữ liệu:

$$s_{CF}(i,j)=\operatorname{cosine}(i,j)\frac{c_{ij}}{c_{ij}+3}$$

`c` là số hồ sơ đã tương tác cả hai item. Cặp dưới 2 hồ sơ bị đặt điểm 0; đường chéo cũng bằng 0. Sau đó tổng hợp các tương đồng này bằng cùng trọng số hồ sơ của bạn.

Ví dụ hai người cùng mở hai bài chỉ là quan sát đồng xuất hiện, chưa chứng minh bài thứ nhất làm họ thích bài thứ hai. Trong sản phẩm thật, vị trí hiển thị và độ phổ biến có thể tạo thiên lệch.

## 5. Phổ biến và kết hợp

**Phổ biến:** đếm số hồ sơ cộng đồng mẫu duy nhất đã tương tác từng item, chia cho giá trị lớn nhất. Dùng cùng một bảng điểm cho mọi người, nhưng vẫn áp dụng bộ lọc riêng của họ. Sở thích không tham gia tính điểm ở mode này.

**Kết hợp:** công thức ban đầu là:

$$s(i)=0{,}55s_{content}(i)+0{,}35s_{CF}(i)+0{,}10s_{popular}(i)$$

Nếu một kênh không có điểm dương cho bất kỳ ứng viên hợp lệ nào, repo bỏ kênh đó rồi chuẩn hóa lại tổng trọng số về 1. Ví dụ còn nội dung và phổ biến: trọng số tương ứng là `0,55/0,65` và `0,10/0,65`.

Các trọng số này là quyết định của người xây baseline, không phải tham số được huấn luyện tự tìm ra. Ngay cả khi mọi điểm cùng nằm trong khoảng 0–1, phân bố của chúng vẫn có thể khác nhau. Phổ biến có thể lấn át item mới; đó là một lý do phải đo thay vì mặc định hybrid tốt nhất.

## 6. Cold-start có hai loại

**Người mới:** chưa có nguồn tín hiệu dương. Repo chuyển sang phổ biến và ghi rõ trên UI. Nếu lọc vào toàn item chưa có người tương tác, có thể không có gợi ý có điểm dương; hệ thống không bịa điểm để lấp đủ top-k.

**Item mới:** chưa có tương tác cộng đồng, nên kênh collaborative/popular chưa giúp được. Nếu có metadata gần các nguồn bạn quan tâm, content-based vẫn có thể tìm ra nó. Bộ mẫu cố tình có 6 item như vậy.

Khám phá tất cả cho phép người dùng chủ động xem item chưa được gợi ý. Một hệ thống production còn cần chính sách exploration và exposure, nhưng repo chưa triển khai các bước đó.

## 7. Từ điểm đến danh sách

Trước khi lấy top-k, hệ thống loại **item đang thích, đang ẩn**, item đã xem nếu bật bộ lọc đó, và item ngoài chủ đề đang chọn. Các nguồn đã thích vẫn dùng để tạo hồ sơ dù chính chúng bị loại khỏi ứng viên.

Sau khi tính điểm, chỉ giữ item có điểm dương, sắp giảm dần và lấy top-k; hòa điểm được xử lý ổn định theo ID. Top-k = 6 có nghĩa tối đa 6 mục, không bảo đảm đủ 6 khi thiếu ứng viên.

Bỏ thích không xóa lượt xem đã có. Hiện lại một item khôi phục khả năng dùng các tín hiệu cũ của nó; nếu vẫn đang thích thì nó vẫn bị loại khỏi gợi ý. Mở “Sở thích & hoạt động” để xem trạng thái này thay vì đoán từ một sự kiện cũ.

## 8. Học tới đâu là đủ để áp dụng?

Tự thực hiện và giải thích được một vòng sau:

1. Từ tương tác, dựng đúng trạng thái hiện hành và trọng số.
2. Tạo content similarity và item–item collaborative từ dữ liệu trước mốc.
3. Lọc ứng viên đúng chính sách; xử lý người/item mới rõ ràng.
4. Tính một điểm hybrid bằng tay từ bảng thành phần trên UI.
5. Chứng minh tương tác tương lai không đi vào model đánh giá.
6. So với phổ biến bằng Recall@k, MRR@k và coverage, không chỉ xem một màn hình thấy hợp mắt.

Bài tập: viết thêm một chủ đề với item gần nghĩa, một item lệch chủ đề và một item chưa có tương tác. Giữ nguyên công thức, dự đoán trước trường hợp từng phương pháp làm tốt hoặc kém, rồi chạy đánh giá. Không đổi trọng số theo tập test đã nhìn; tạo tập phát triển riêng khi bắt đầu tinh chỉnh.
