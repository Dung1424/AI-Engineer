# Đặt các kiến trúc Deep Learning vào đúng bài toán

Không có một mạng chuẩn cho mọi dữ liệu. Tách **loại nhiệm vụ** (classification/detection/segmentation/...) khỏi **họ kiến trúc** (CNN/RNN/Transformer/...): một kiến trúc có thể tham gia nhiều nhiệm vụ khi dữ liệu, head, loss và đánh giá được thiết kế phù hợp.

| Họ/cơ chế | Cách xử lý cần hình dung | Ứng dụng minh họa | Mức học ở chặng này |
| --- | --- | --- | --- |
| MLP / fully connected | Mỗi lớp trộn đặc trưng qua Linear và activation. | Dữ liệu vector/bảng, head phân loại. | Tính neuron, đếm tham số, forward/backward và loop. |
| CNN | Kernel dùng chung quét vùng lân cận, tạo feature map. | Ảnh, và các tín hiệu có cấu trúc lân cận phù hợp. | Tính kernel/shape, TinyCNN, train và API ảnh. |
| ResNet | Khối có nhánh residual cộng thông tin đầu vào/biến đổi phù hợp shape. | Backbone ảnh, thí nghiệm transfer. | Dùng ResNet18, hiểu weights/freeze/head; chưa chứng minh mọi biến thể. |
| RNN | Trạng thái được cập nhật dọc các bước chuỗi. | Chuỗi tín hiệu/từ theo thiết kế. | Biết vai trò để chọn phần học sâu sau; chưa có project chuỗi hoàn chỉnh. |
| LSTM / GRU | Cơ chế cổng điều tiết cập nhật/giữ thông tin trong recurrent model. | Một số bài chuỗi/thời gian. | Phân biệt họ, không coi cổng là bảo đảm nhớ mọi phụ thuộc dài. |
| Attention / Transformer | Kết hợp biểu diễn các vị trí theo quan hệ; Transformer còn có feed-forward, norm và biểu diễn vị trí. | Văn bản, ảnh, âm thanh theo kiến trúc cụ thể. | Cầu nối sang chặng 5 để đi token/embedding/attention/LLM. |
| Autoencoder / mô hình sinh | Học biểu diễn/tái tạo hoặc phân bố theo mục tiêu và kiến trúc cụ thể. | Nén, tái tạo, sinh dữ liệu trong phạm vi đã học. | Nhánh mở rộng; không đánh đồng mọi model sinh với classifier hiện tại. |

Ví dụ segmentation cần mask và metric theo vùng/pixel; detection cần annotation vị trí cùng metric thích hợp. Không biến project chữ số thành detector bằng cách chỉ đổi tên class. RNN/Transformer cũng không bắt buộc thay mọi CNN hoặc model bảng đang có ích.

Sau chặng này, chọn nhánh theo mục tiêu thực tế. Lộ trình hiện tại đi tiếp [LLM và RAG](../05-llm-and-rag/README.md); nền tensor, loss, gradient và checkpoint sẽ tiếp tục được dùng.
