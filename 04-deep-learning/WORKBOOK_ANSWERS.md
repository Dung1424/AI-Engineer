# Đáp án bài luyện Deep Learning

Đối chiếu sau khi tự làm; thay số trong ví dụ và giải thích lại để kiểm tra hiểu.

## 01.01 Từ Machine Learning sang Deep Learning

**01.01A.** Không. Cách chia, baseline và đánh giá độc lập vẫn cần; mạng lớn còn có thể học thuộc dữ liệu.

**01.01B.** Không. Hợp của hai phép affine vẫn là affine; cần thành phần phi tuyến để mở rộng loại quan hệ biểu diễn theo cách này.

## 01.02 Một neuron: nhân, cộng rồi kích hoạt

**01.02A.** z=1*2+2*(-1)+1=1; ReLU=1.

**01.02B.** 5 trọng số và 1 bias, tổng 6.

## 01.03 Activation: vì sao cần ReLU, sigmoid hoặc tanh

**01.03A.** [0,1,5].

**01.03B.** Loss đã kết hợp sigmoid theo cách ổn định số; đưa probability vào như logit làm sai phép tính mục tiêu.

## 01.04 Ghép lớp và đếm tham số của một mạng

**01.04A.** 4*3+3=15; 3*2+2=8; tổng 23.

**01.04B.** Không. Tham số được chia sẻ giữa các mẫu; bộ nhớ activation và lượng tính thay đổi.

## 01.05 Đầu ra và loss phải khớp bài toán

**01.05A.** Softmax [0.5,0.5]; CE=−ln(0.5)≈0.6931.

**01.05B.** Logits [16,10], target [16] kiểu torch.long với giá trị từ 0 tới 9.

## 02.01 Tensor: đọc shape, dtype và device

**02.01A.** [8,3,64,64].

**02.01B.** torch.long trong giao ước target số nguyên của chặng.

## 02.02 Indexing, reshape và broadcasting

**02.02A.** [2,2]. Muốn lỗi theo cặp phải đưa target/prediction về shape khớp có chủ đích.

**02.02B.** Permute thứ tự trục; reshape đơn thuần không hoán đổi ý nghĩa các giá trị theo kênh.

## 02.03 Nhân ma trận và nn.Linear

**02.03A.** Input [5,3], output [5,2]; weight [2,3].

**02.03B.** Không. Chúng có quy tắc trục và phép tổng khác nhau; cần dùng đúng phép toán.

## 02.04 nn.Module và forward của một mạng

**02.04A.** Vì mỗi lần có tham số mới, không giữ model đã học và không theo bộ optimizer đã quản lý.

**02.04B.** Model nhận features; loss so output với target.

## 02.05 Dataset, DataLoader và mini-batch

**02.05A.** 3 batch/epoch, tổng 6 step.

**02.05B.** Không. Các biến thể của cùng nguồn có thể làm rò rỉ; split theo nguồn gốc trước và chỉ augmentation phía train.

## 03.01 Backpropagation: theo đạo hàm qua từng phép tính

**03.01A.** Dự đoán 1, error −2; dL/dw=−4, dL/db=−4.

**03.01B.** Không. backward tính/tích lũy gradient; optimizer.step mới cập nhật tham số.

## 03.02 Autograd: để PyTorch tính gradient

**03.02A.** −24, vì gradient được tích lũy.

**03.02B.** item trả số Python, không còn graph để autograd đi ngược.

## 03.03 Một training step đúng thứ tự

**03.03A.** 2−0.1*3=1.7.

**03.03B.** Không. Gradient được tính nhưng optimizer chưa dùng nó để đổi tham số.

## 03.04 Ghép batch thành epoch và lịch sử học

**03.04A.** 1.8 theo trọng số số mẫu.

**03.04B.** ceil(1077/64)=17; 17*12=204 step.

## 03.05 Loss, nhãn và ổn định số: những lỗi rất dễ gặp

**03.05A.** Không. Mười lớp được đánh số 0–9.

**03.05B.** Không; cộng/trừ cùng một hằng vào mọi logit giữ phân bố, trong khi trừ max giúp tính ổn định.

## 04.01 train, eval và no_grad là những công tắc khác nhau

**04.01A.** Không. Dùng no_grad/inference_mode khi cần không ghi graph.

**04.01B.** Không. Buffer có thể còn được cập nhật; phải chọn mode thích hợp cho chính sách frozen backbone.

## 04.02 Chọn checkpoint bằng validation, giữ test cho cuối

**04.02A.** Epoch 2 theo quy tắc min validation loss.

**04.02B.** Không. Adam có trạng thái optimizer; còn có thể cần scheduler, epoch và RNG state.

## 04.03 Debug bằng một batch rất nhỏ

**04.03A.** Không. Nó chủ yếu xác nhận đường học có khả năng khớp nhóm nhỏ; vẫn cần đánh giá giữ riêng.

**04.03B.** ln(10)≈2.3026.

## 04.04 Overfit, dropout, weight decay và learning rate

**04.04A.** Không. Quá mạnh có thể làm thiếu khả năng học; cần kiểm chứng trên validation.

**04.04B.** Không. Test sẽ tham gia điều khiển/lựa chọn; dùng train/validation theo thiết kế.

## 04.05 CPU, MPS, bộ nhớ và tái lập kết quả

**04.05A.** Không. Dùng CPU hoặc MPS khi sẵn sàng; CUDA dành cho môi trường hỗ trợ tương ứng.

**04.05B.** Không. Cần ghi cả môi trường, dữ liệu, cách chia và các điều kiện không xác định.

## 05.01 Ảnh trở thành tensor như thế nào

**05.01A.** (0.25−0.5)/0.5=−0.5.

**05.01B.** Không. Nội suy tạo biểu diễn lớn hơn, không bổ sung thông tin đã chưa được quan sát.

## 05.02 Convolution: một bộ lọc trượt dùng chung trọng số

**05.02A.** 2−6=−4.

**05.02B.** 8*(3*3*3+1)=224.

## 05.03 Padding, stride và pooling đổi shape ra sao

**05.03A.** floor((7−3)/2)+1=3.

**05.03B.** [N,1024].

## 05.04 Ghép CNN hoàn chỉnh và đọc logits

**05.04A.** Tensor [7,10], gồm 10 logits cho mỗi ảnh.

**05.04B.** Không. Model vẫn có thể rất tự tin trên ảnh ngoài miền; cần đánh giá và cơ chế phù hợp.

## 05.05 Augmentation hợp lệ và cách chia dữ liệu ảnh

**05.05A.** Không. Phải kiểm tra phép biến đổi có giữ ý nghĩa nhãn trong bài toán cụ thể.

**05.05B.** Không. Thường cần quản lý nhóm/video hoặc thời gian theo mục tiêu đánh giá.

## 06.01 Pretrained và transfer learning là gì

**06.01A.** Không. Chỉ có kiến trúc và khởi tạo mới.

**06.01B.** Có. Head mới có tham số mới cần học theo nhãn mới.

## 06.02 Đóng băng backbone, chỉ học head

**06.02A.** 5,130.

**06.02B.** Không. Cần kiểm soát mode và kiểm tra các buffer như BatchNorm running statistics.

## 06.03 Preprocessing của pretrained cũng là giao ước

**06.03A.** Không; chỉ thích nghi số kênh đầu vào.

**06.03B.** 0.

## 06.04 Fine-tuning: mở học thêm các lớp có chủ đích

**06.04A.** Không, trừ khi bổ sung tham số vào optimizer theo thiết kế.

**06.04B.** Không. Dùng validation/CV phù hợp, giữ test để đánh giá sau lựa chọn.

## 06.05 Thiết kế một thí nghiệm transfer có thể tin được

**06.05A.** Không. Cần dữ liệu, lựa chọn và đánh giá phù hợp; step nhỏ chủ yếu kiểm tra cơ chế.

**06.05B.** Nguồn/enum weights, preprocessing, split, cấu hình train, lớp nào mở học, mode, seed, môi trường và metric.

## 07.01 Project chữ số: định nghĩa đúng việc model làm

**07.01A.** Không. Nó phân loại một ảnh đã cắt một chữ số; detection/OCR nhiều ký tự là thiết kế khác.

**07.01B.** Không. Cần đánh giá đúng miền và câu hỏi sử dụng mới.

## 07.02 Các module và hai luồng train/inference

**07.02A.** Luồng train; API suy luận không cập nhật model.

**07.02B.** Giảm nguy cơ train/serve biến cùng ảnh thành hai tensor khác nhau, và có thể kiểm tra tính nhất quán.

## 07.03 Chạy train rồi đọc đúng các lần cập nhật

**07.03A.** Không. Train là chương trình riêng, không phụ thuộc server.

**07.03B.** Không. Báo cáo phải gắn với trạng thái model và giao thức đánh giá thực tế.

## 07.04 Đọc loss, confusion matrix và từng ảnh sai

**07.04A.** Ảnh thật nhãn 8, model dự đoán 3.

**07.04B.** Không. Cần điều kiện dữ liệu, độ bất định, mục tiêu và chi phí; chênh nhỏ trên một split không tạo kết luận chung.

## 07.05 Checkpoint: giữ weights cùng ý nghĩa đầu vào/đầu ra

**07.05A.** Không. Có thể đúng shape nhưng sai biến đổi đầu vào hoặc ánh xạ nhãn.

**07.05B.** Không. Vẫn chỉ nạp file có nguồn kiểm soát; cơ chế này không phải bảo đảm an toàn tuyệt đối.

## 08.01 Từ upload ảnh tới kết quả API

**08.01A.** Không. Nó dùng weights/transform đã lưu để suy luận.

**08.01B.** Không. Softmax phân phối score trên các lớp đã định, chưa xác minh ảnh thuộc miền đó.

## 08.02 Giao ước upload và các lỗi có thể thử

**08.02A.** Không; định dạng được kiểm tra theo nội dung giải mã.

**08.02B.** Không. Nó chỉ xác nhận yêu cầu đã được xử lý thành công theo giao ước.

## 08.03 Test để biết các lớp nối đúng với nhau

**08.03A.** Có thể trả nhãn/score khác offline, sai mapping hoặc preprocessing mà vẫn 200.

**08.03B.** Không. Test hành vi nên nhỏ và xác định; chất lượng model theo dõi bằng báo cáo thí nghiệm phù hợp.

## 08.04 Tự hoàn thành một vòng Deep Learning

**08.04A.** Không. Cần xem mục tiêu và bằng chứng trên dữ liệu phát triển, có thể model đang khớp train hơn.

**08.04B.** Ví dụ: contract/split, loss và shape, checkpoint selection, preprocessing API, lỗi/giới hạn; cần giải thích bằng ví dụ cụ thể.

## 08.05 Các nhánh DL tiếp theo và đường sang LLM

**08.05A.** Nhãn/mask theo vị trí pixel hoặc vùng tùy thiết kế, không chỉ một nhãn chung cho ảnh.

**08.05B.** Tensor/shape, tham số, logits/loss, gradient/optimizer, train/eval, checkpoint, dữ liệu và đánh giá; LLM thêm cấu trúc/nhiệm vụ riêng.
