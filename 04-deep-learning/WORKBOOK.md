# Bài luyện chặng Deep Learning

Mỗi bài có hai câu; tự tính và giải thích trước khi mở [đáp án](WORKBOOK_ANSWERS.md).

## 01.01 Từ Machine Learning sang Deep Learning

**01.01A.** Deep Learning có bỏ qua bước chia train/test được không?

**01.01B.** Ghép hai lớp tuyến tính liên tiếp không có activation có tự tạo quan hệ phi tuyến không?

## 01.02 Một neuron: nhân, cộng rồi kích hoạt

**01.02A.** Tính z và ReLU với x=[1,2], w=[2,-1], b=1.

**01.02B.** Một neuron nhận 5 đặc trưng và có bias có bao nhiêu tham số?

## 01.03 Activation: vì sao cần ReLU, sigmoid hoặc tanh

**01.03A.** ReLU của [-4,1,5] là gì?

**01.03B.** Vì sao không đặt sigmoid trước BCEWithLogitsLoss?

## 01.04 Ghép lớp và đếm tham số của một mạng

**01.04A.** Đếm tham số mạng Linear(4,3)→ReLU→Linear(3,2), đều có bias.

**01.04B.** Batch 16 thay batch 8 có làm số tham số mạng tăng gấp đôi không?

## 01.05 Đầu ra và loss phải khớp bài toán

**01.05A.** Logits [0,0] có softmax và CE khi nhãn là 1 bằng bao nhiêu?

**01.05B.** Project 10 lớp, batch 16 cần shape logits/target và dtype target thế nào?

## 02.01 Tensor: đọc shape, dtype và device

**02.01A.** Batch 8 ảnh RGB 64×64 theo NCHW có shape gì?

**02.01B.** Target class-index của CrossEntropyLoss nên là float32 hay long?

## 02.02 Indexing, reshape và broadcasting

**02.02A.** [2,1] trừ [2] có shape gì theo broadcasting?

**02.02B.** Ảnh HWC sang CHW cần permute hay chỉ reshape?

## 02.03 Nhân ma trận và nn.Linear

**02.03A.** Linear(3,2) với batch 5 nhận/trả shape nào?

**02.03B.** Nhân từng phần tử và nhân ma trận có luôn cho cùng kết quả không?

## 02.04 nn.Module và forward của một mạng

**02.04A.** Vì sao không tạo nn.Linear mới trong forward mỗi lần gọi?

**02.04B.** Trong luồng cơ bản, target được đưa vào model hay vào loss?

## 02.05 Dataset, DataLoader và mini-batch

**02.05A.** Có 130 mẫu, batch 64, không drop_last: 2 epoch có bao nhiêu optimizer step nếu mỗi batch một step?

**02.05B.** Có nên tạo 5 bản biến thể của ảnh rồi chia ngẫu nhiên tất cả các bản sang train/test không?

## 03.01 Backpropagation: theo đạo hàm qua từng phép tính

**03.01A.** Với x=1,y=3,w=1,b=0 và L=(w*x+b−y)^2, tính gradient w và b.

**03.01B.** loss.backward có tự thực hiện bước trừ learning_rate*gradient không?

## 03.02 Autograd: để PyTorch tính gradient

**03.02A.** Hai backward trên hai forward giống nhau, chưa đổi w và chưa zero grad: −12 cộng −12 thành gì?

**03.02B.** Vì sao không gọi loss.item() rồi dùng số đó để backward?

## 03.03 Một training step đúng thứ tự

**03.03A.** w=2, grad=3, SGD lr=0.1 cho w mới bao nhiêu?

**03.03B.** Quên optimizer.step nhưng vẫn gọi backward thì model có chắc được cập nhật không?

## 03.04 Ghép batch thành epoch và lịch sử học

**03.04A.** Hai batch kích thước 4 và 1, mean loss 1 và 5 có epoch mean loss bao nhiêu?

**03.04B.** 1,077 mẫu, batch 64, 12 epoch có bao nhiêu step nếu step mỗi batch?

## 03.05 Loss, nhãn và ổn định số: những lỗi rất dễ gặp

**03.05A.** Logits [1,10] có target [1] chứa giá trị 10 có hợp lệ không?

**03.05B.** Softmax([1000,1001]) có khác softmax([0,1]) về mặt toán không?

## 04.01 train, eval và no_grad là những công tắc khác nhau

**04.01A.** model.eval có tự tắt gradient không?

**04.01B.** Đóng băng parameter của BatchNorm có chắc running_mean không đổi nếu vẫn train mode không?

## 04.02 Chọn checkpoint bằng validation, giữ test cho cuối

**04.02A.** Validation loss [0.8,0.5,0.6,0.7] chọn epoch nào?

**04.02B.** Chỉ lưu weights có đủ để tiếp tục chính xác trạng thái Adam bị ngắt không?

## 04.03 Debug bằng một batch rất nhỏ

**04.03A.** Overfit được 8 mẫu train có chứng minh model tốt trên dữ liệu mới không?

**04.03B.** Với logits 10 lớp đều bằng nhau, CE của một nhãn đúng xấp xỉ bao nhiêu?

## 04.04 Overfit, dropout, weight decay và learning rate

**04.04A.** Tăng dropout có chắc tăng validation accuracy không?

**04.04B.** Có nên giảm learning rate dựa vào test loss từng epoch không?

## 04.05 CPU, MPS, bộ nhớ và tái lập kết quả

**04.05A.** Trên Mac M1 có nên đặt device=cuda chỉ vì muốn dùng GPU không?

**04.05B.** Cùng seed nhưng khác backend/phiên bản có chắc kết quả giống từng bit không?

## 05.01 Ảnh trở thành tensor như thế nào

**05.01A.** Với normalize mean=0.5,std=0.5, pixel ToTensor=0.25 thành bao nhiêu?

**05.01B.** Resize 8×8 lên 32×32 có tạo thêm chi tiết quan sát thật không?

## 05.02 Convolution: một bộ lọc trượt dùng chung trọng số

**05.02A.** Vùng [[2,3],[5,6]] nhân kernel [[1,0],[0,−1]] rồi cộng cho giá trị nào?

**05.02B.** Conv2d(3,8,3) có bias có bao nhiêu tham số?

## 05.03 Padding, stride và pooling đổi shape ra sao

**05.03A.** Input 7, kernel 3, stride 2, padding 0, dilation 1 có output bao nhiêu?

**05.03B.** Sau pooling project có [N,16,8,8]; Flatten từ trục 1 tạo shape gì?

## 05.04 Ghép CNN hoàn chỉnh và đọc logits

**05.04A.** Mạng trên có bao nhiêu logits cho batch 7?

**05.04B.** Softmax score lớn nhất 0.99 có bảo đảm ảnh ngoài miền là một chữ số đúng không?

## 05.05 Augmentation hợp lệ và cách chia dữ liệu ảnh

**05.05A.** Horizontal flip có luôn là augmentation hợp lệ cho ảnh chữ số không?

**05.05B.** Nhiều frame của cùng video có thể chia ngẫu nhiên sang cả train/test mà vẫn bảo đảm độc lập không?

## 06.01 Pretrained và transfer learning là gì

**06.01A.** Gọi resnet18(weights=None) có nghĩa đã dùng kiến thức pretrained không?

**06.01B.** Thay head 1,000 lớp thành 10 lớp có cần học head mới không?

## 06.02 Đóng băng backbone, chỉ học head

**06.02A.** Head Linear(512,10) có bias có bao nhiêu tham số?

**06.02B.** Chỉ tắt requires_grad backbone có đủ để chắc mọi buffer của nó không đổi không?

## 06.03 Preprocessing của pretrained cũng là giao ước

**06.03A.** Chuyển ảnh xám sang RGB bằng lặp kênh có bổ sung thông tin màu thật không?

**06.03B.** Pixel kênh đỏ sau ToTensor=0.485, normalize mean=0.485,std=0.229 cho bao nhiêu?

## 06.04 Fine-tuning: mở học thêm các lớp có chủ đích

**06.04A.** Bật requires_grad cho layer4 nhưng optimizer chỉ chứa fc thì layer4 có được optimizer cập nhật không?

**06.04B.** Có nên tune head-only/fine-tune bằng cách chấm test mỗi lượt rồi chọn số cao nhất không?

## 06.05 Thiết kế một thí nghiệm transfer có thể tin được

**06.05A.** Một bước train head trên 4 ảnh có đủ công bố chất lượng transfer learning không?

**06.05B.** Cần ghi những gì để phân biệt hai lần thử dùng cùng tên ResNet18?

## 07.01 Project chữ số: định nghĩa đúng việc model làm

**07.01A.** Project này có tự tìm nhiều chữ số trong một tờ giấy không?

**07.01B.** Dataset này là ảnh thật nhưng nhỏ; có thể coi test score là bảo đảm cho mọi ảnh chụp điện thoại không?

## 07.02 Các module và hai luồng train/inference

**07.02A.** optimizer.step thuộc luồng API hay train?

**07.02B.** Vì sao dùng cùng preprocessing module cho dataset và service?

## 07.03 Chạy train rồi đọc đúng các lần cập nhật

**07.03A.** Lệnh train có cần API đang chạy không?

**07.03B.** Đổi model sau khi xem test rồi giữ nguyên báo cáo cũ có đúng không?

## 07.04 Đọc loss, confusion matrix và từng ảnh sai

**07.04A.** Ô confusion matrix hàng 8 cột 3 có ý nghĩa gì?

**07.04B.** CNN đúng thêm một ảnh test có đủ kết luận mọi CNN đều tốt hơn logistic không?

## 07.05 Checkpoint: giữ weights cùng ý nghĩa đầu vào/đầu ra

**07.05A.** Có state_dict nhưng mất classes và preprocessing có đủ bảo đảm kết quả API mang đúng nghĩa không?

**07.05B.** weights_only=True có nghĩa được phép nạp mọi file checkpoint không rõ nguồn không?

## 08.01 Từ upload ảnh tới kết quả API

**08.01A.** Service có cần train lại khi nhận mỗi ảnh mới không?

**08.01B.** Tổng 10 softmax gần 1 có chứng minh ảnh chắc thuộc một chữ số không?

## 08.02 Giao ước upload và các lỗi có thể thử

**08.02A.** File text đổi tên .png có được coi là PNG hợp lệ không?

**08.02B.** HTTP 200 có xác nhận dự đoán đúng nhãn thật không?

## 08.03 Test để biết các lớp nối đúng với nhau

**08.03A.** Vì sao so API chỉ bằng status 200 chưa đủ?

**08.03B.** Có nên bắt mọi test train 12 epoch và đạt đúng accuracy của một lần chạy không?

## 08.04 Tự hoàn thành một vòng Deep Learning

**08.04A.** Một thay đổi làm train loss thấp hơn nhưng validation xấu hơn có đủ lý do giữ không?

**08.04B.** Nêu ba điều bạn phải giải thích được ngoài việc chạy lệnh train thành công.

## 08.05 Các nhánh DL tiếp theo và đường sang LLM

**08.05A.** Segmentation cần nhãn dạng nào khác classification ảnh một nhãn?

**08.05B.** Những khái niệm nào của chặng này còn xuất hiện khi học LLM?
