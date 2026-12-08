# Tiến độ chặng Deep Learning

Chỉ đánh dấu sau khi tự làm và giải thích được; chạy đáp án không tự hoàn thành bài.

- [ ] 01.01 Từ Machine Learning sang Deep Learning: Giải thích được DL thuộc ML, học biểu diễn và vẫn cần quy trình đánh giá.

- [ ] 01.02 Một neuron: nhân, cộng rồi kích hoạt: Tự tính một neuron và phân biệt dữ liệu với tham số.

- [ ] 01.03 Activation: vì sao cần ReLU, sigmoid hoặc tanh: Chọn activation theo vai trò và không nhầm logit với probability.

- [ ] 01.04 Ghép lớp và đếm tham số của một mạng: Theo được shape qua từng lớp và tự đếm weights/bias.

- [ ] 01.05 Đầu ra và loss phải khớp bài toán: Ghép đúng output, target, loss và metric theo loại bài toán.

- [ ] 02.01 Tensor: đọc shape, dtype và device: Đọc được ý nghĩa từng trục, kiểu và thiết bị của tensor.

- [ ] 02.02 Indexing, reshape và broadcasting: Phát hiện được broadcast sai và giữ trục batch khi xử lý một mẫu.

- [ ] 02.03 Nhân ma trận và nn.Linear: Tính được Linear nhỏ và giải thích lỗi chiều nhân ma trận.

- [ ] 02.04 nn.Module và forward của một mạng: Viết được Module nhỏ và truy được tham số nào được optimizer quản lý.

- [ ] 02.05 Dataset, DataLoader và mini-batch: Phân biệt sample/batch/epoch/step và đặt Dataset/DataLoader đúng chỗ.

- [ ] 03.01 Backpropagation: theo đạo hàm qua từng phép tính: Tự tính gradient của một đồ thị nhỏ và tách backward khỏi update.

- [ ] 03.02 Autograd: để PyTorch tính gradient: Đối chiếu autograd với tính tay và nhận ra tích lũy/đứt graph.

- [ ] 03.03 Một training step đúng thứ tự: Viết được một step đúng và phân biệt SGD cơ bản với optimizer có trạng thái.

- [ ] 03.04 Ghép batch thành epoch và lịch sử học: Viết loop theo batch/epoch và tổng hợp loss đúng theo số mẫu.

- [ ] 03.05 Loss, nhãn và ổn định số: những lỗi rất dễ gặp: Kiểm tra đúng shape/dtype/range và hiểu vì sao dùng loss tích hợp ổn định.

- [ ] 04.01 train, eval và no_grad là những công tắc khác nhau: Kết hợp mode và gradient context đúng cho train, validation, inference.

- [ ] 04.02 Chọn checkpoint bằng validation, giữ test cho cuối: Chọn và lưu đúng trạng thái tốt nhất, phân biệt inference với resume.

- [ ] 04.03 Debug bằng một batch rất nhỏ: Tìm lỗi theo một batch và phân biệt kiểm tra đường học với đánh giá chất lượng.

- [ ] 04.04 Overfit, dropout, weight decay và learning rate: Đề xuất một thay đổi có giả thuyết thay vì thêm kỹ thuật tùy ý.

- [ ] 04.05 CPU, MPS, bộ nhớ và tái lập kết quả: Chọn device hợp lệ và ghi đủ điều kiện của một lần chạy.

- [ ] 05.01 Ảnh trở thành tensor như thế nào: Theo được ảnh qua các bước tới tensor và nêu đúng miền đầu vào.

- [ ] 05.02 Convolution: một bộ lọc trượt dùng chung trọng số: Tính được một phép trượt và giải thích chia sẻ trọng số/kênh.

- [ ] 05.03 Padding, stride và pooling đổi shape ra sao: Tự tính shape conv/pool và nối đúng sang Linear.

- [ ] 05.04 Ghép CNN hoàn chỉnh và đọc logits: Đọc và đếm được toàn bộ CNN, tách logits/score/nhãn.

- [ ] 05.05 Augmentation hợp lệ và cách chia dữ liệu ảnh: Đề xuất augmentation có lý do và nhận diện leakage theo nguồn ảnh.

- [ ] 06.01 Pretrained và transfer learning là gì: Phân biệt kiến trúc, nguồn weights và một phép transfer thật.

- [ ] 06.02 Đóng băng backbone, chỉ học head: Freeze được backbone và kiểm chứng chỉ head thay đổi theo chính sách.

- [ ] 06.03 Preprocessing của pretrained cũng là giao ước: Gắn weights với preprocessing cụ thể và không trộn recipe hai model.

- [ ] 06.04 Fine-tuning: mở học thêm các lớp có chủ đích: Mô tả được điều kiện thật sự để một layer được fine-tune.

- [ ] 06.05 Thiết kế một thí nghiệm transfer có thể tin được: Phân biệt kiểm tra cơ chế với kết luận chất lượng của một thí nghiệm transfer.

- [ ] 07.01 Project chữ số: định nghĩa đúng việc model làm: Nêu đúng đầu vào, nhãn, cách chia, baseline và giới hạn project.

- [ ] 07.02 Các module và hai luồng train/inference: Vẽ lại hai luồng và tìm được nơi xử lý mỗi trách nhiệm.

- [ ] 07.03 Chạy train rồi đọc đúng các lần cập nhật: Chạy được train và giải thích được cấu hình, đầu ra, thời điểm dùng mỗi tập.

- [ ] 07.04 Đọc loss, confusion matrix và từng ảnh sai: Truy được score về ảnh và đề xuất cải thiện từ bằng chứng lỗi.

- [ ] 07.05 Checkpoint: giữ weights cùng ý nghĩa đầu vào/đầu ra: Đóng gói đủ hợp đồng inference và kiểm tra lưu/nạp trên cùng ảnh.

- [ ] 08.01 Từ upload ảnh tới kết quả API: Theo được request qua decode, transform, forward, mapping và response.

- [ ] 08.02 Giao ước upload và các lỗi có thể thử: Tự thử và giải thích các mã lỗi, phân biệt validity với chất lượng dự đoán.

- [ ] 08.03 Test để biết các lớp nối đúng với nhau: Chọn được test kiểm chứng luồng và hiểu giới hạn của test pass.

- [ ] 08.04 Tự hoàn thành một vòng Deep Learning: Tự chạy và bảo vệ được một vòng từ dữ liệu tới API trong phạm vi đã nêu.

- [ ] 08.05 Các nhánh DL tiếp theo và đường sang LLM: Xác định đúng ranh giới đã học và nền cần mang sang chặng 5.
