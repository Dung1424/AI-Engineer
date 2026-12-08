# Từ vựng và ký hiệu cần tra

| Thuật ngữ | Hiểu trong chặng này |
| --- | --- |
| Tensor / shape | Mảng nhiều chiều / kích thước từng trục; phải gắn trục với ý nghĩa dữ liệu. |
| N,C,H,W | Batch, kênh, cao, rộng trong tensor ảnh NCHW. |
| dtype / device | Kiểu số / nơi thực hiện phép tính (CPU, MPS, CUDA phù hợp). |
| Neuron | Phép tổng có trọng số và bias, thường kèm activation. |
| Parameter / buffer | Trạng thái model: tham số có thể học / trạng thái được đăng ký như BatchNorm running statistics. |
| Activation | Hàm biến đổi giữa các lớp, ví dụ ReLU; có thể không chứa tham số. |
| Logit | Điểm chưa qua sigmoid/softmax; không yêu cầu nằm trong [0,1]. |
| Softmax | Biến vector logits thành phân bố score theo trục lớp. |
| Loss / metric | Mục tiêu dùng để tối ưu / phép đo kết quả theo câu hỏi đánh giá. |
| Gradient / backprop | Đạo hàm của loss theo tham số / cách lan truyền đạo hàm qua graph. |
| Optimizer | Quy tắc cập nhật tham số từ gradient và trạng thái, ví dụ SGD/Adam. |
| Learning rate | Mức bước cập nhật; không phải số epoch hoặc tỷ lệ chính xác. |
| Sample / batch / epoch / step | Một mẫu / lô mẫu / một lượt qua train / một lần optimizer cập nhật theo loop đã định. |
| train / eval | Chế độ hành vi layer; eval không tự tắt autograd. |
| no_grad / inference_mode | Phạm vi không ghi gradient phù hợp đánh giá/suy luận; không tự đặt eval. |
| Checkpoint / state_dict | Artifact trạng thái / dict chứa parameter và buffer; còn cần kiến trúc/giao ước để dùng. |
| Kernel / stride / padding | Bộ lọc / bước trượt / quy tắc thêm biên trong phép conv. |
| Pooling | Gom vùng theo quy tắc như max; không đồng nghĩa học một bộ filter mới. |
| Backbone / head | Phần tạo biểu diễn / phần tạo đầu ra cho nhiệm vụ. |
| Pretrained / fine-tune | Trọng số đã học trước / tiếp tục học một phần hoặc toàn bộ tham số cho nhiệm vụ mới. |
| Frozen | Chính sách giữ trạng thái đã chọn; phải xét cả requires_grad và layer mode/buffer. |
| Calibration / ngoài miền | Mức score khớp tần suất quan sát / đầu vào khác miền đã đánh giá. |

Với L=(w*x+b−y)^2: error=prediction−target; gradient theo w là 2*error*x, theo b là 2*error. Các công thức trong bài nhỏ không có hệ số 1/2; thay định nghĩa loss/reduction có thể đổi hệ số.
