# Dữ liệu chữ số dùng trong chặng

Project gọi `sklearn.datasets.load_digits()`; không tải dataset qua mạng khi train. Đây là **digits đi kèm scikit-learn**, không phải MNIST 28×28. Có 1,797 ảnh xám 8×8, mỗi ảnh một nhãn 0–9, pixel từ 0 tới 16.

Nguồn gốc và mô tả: [load_digits 1.6](https://scikit-learn.org/1.6/modules/generated/sklearn.datasets.load_digits.html), [UCI Optical Recognition of Handwritten Digits](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits).

| Thành phần | Dạng | Vai trò |
| --- | --- | --- |
| images | [1797,8,8] số pixel | Đầu vào gốc để dựng ảnh và tensor. |
| target | [1797] int từ 0–9 | Nhãn dùng để học/chấm, không đưa vào model như đặc trưng. |
| sample_id | Chỉ số hàng 0–1796 | Truy ảnh/lỗi và split; không là input của CNN. |
| train/validation/test IDs | 1077/360/360 hàng với seed 42 | Train cập nhật, validation chọn checkpoint, test chấm sau chốt. |

Preprocessing xác định: làm tròn pixel*255/16 về uint8, ảnh L, resize 32×32 bilinear, ToTensor [0,1], normalize mean/std 0.5. Không fit thống kê lên test. Việc resize không tăng thông tin quan sát gốc.

Split stratified ngẫu nhiên theo ảnh chưa bảo đảm độc lập theo người viết. Kết quả chỉ đánh giá trong nguồn này; không đại diện ảnh điện thoại, trang nhiều chữ số hoặc ảnh ngoài miền. Chữ sáng/nền tối là miền cần ghi rõ.

Không chép toàn bộ ảnh vào repo. `digit-dl-export` xuất một PNG mẫu test vào thư mục output để thử API. `split_manifest.csv` ghi ID và vai trò; `dataset_sha256` trong report băm mảng ảnh/nhãn theo kiểu số cố định để phát hiện nguồn đã đổi.
