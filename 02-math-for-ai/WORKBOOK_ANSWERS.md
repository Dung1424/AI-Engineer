# Lời giải bài luyện

Đối chiếu sau khi đã tự làm. Một đáp án cần cả phép tính và ý nghĩa; xem [đề bài](WORKBOOK.md).


## 01.01 — Số, đơn vị và tỷ lệ

**01.01A.** 12/300=0.04=4%; số tốt=300−12=288.

**01.01B.** Thay đổi=90−120=−30; tỷ lệ=−30/120=−0.25=−25%.


## 01.02 — Biến và biểu thức: đọc công thức thành thao tác

**01.02A.** 2x+6+x=3x+6; tại x=4 bằng 18.

**01.02B.** Đổi x_hours=x_minutes/60; y=(5/60)*x_minutes+2. Hệ số mới 1/12, phần nền 2 giữ nguyên.


## 01.03 — Phương trình: tìm đầu vào chưa biết

**01.03A.** Cộng 4 hai vế: 3x=15; chia 3: x=5; kiểm tra 3×5−4=11.

**01.03B.** Trường hợp đầu vô số nghiệm, trường hợp sau vô nghiệm. Cả hai không có một nghiệm số duy nhất để trả về.


## 01.04 — Hàm số và đồ thị: cùng một quy tắc ở hai cách nhìn

**01.04A.** Kết quả 4,2,−1. Độ dốc −1 nghĩa là x tăng 1 thì đầu ra giảm 1; có dùng đầu ra âm hay không tùy miền ứng dụng.

**01.04B.** g(f(1))=g(3)=9; f(g(1))=f(3)=5. Thứ tự nối hàm làm đổi kết quả.


## 01.05 — Lũy thừa, căn và log: phép tính thuận và phép tính ngược

**01.05A.** Lần lượt 9,9,0.01,4,2.

**01.05B.** √36=6; phương trình có x=6 hoặc −6. Log thực của −1 không xác định.


## 01.06 — Chỉ số và tổng: mở công thức thành từng dòng

**01.06A.** Tổng bình phương=1+9=10; bình phương tổng=(1+3)²=16.

**01.06B.** 2×3+(−1)×4=2. Chỉ số ghép vị trí đầu với đầu, vị trí sau với sau trước khi cộng.


## 02.01 — Vector: tọa độ và tổ hợp tuyến tính

**02.01A.** [2,4]−[3,1]=[−1,3]. Nhân rồi trừ theo từng vị trí.

**02.01B.** Không, vector sau bằng 2 lần vector trước; tổ hợp của chúng vẫn trên cùng một đường.


## 02.02 — Dot product: cộng các đóng góp có trọng số

**02.02A.** 2×(−1)+3×4=−2+12=10.

**02.02B.** 0×2+3×1+1=4. Đổi thứ tự mà giữ nguyên weights sẽ ghép sai hệ số, nên không giữ ý nghĩa.


## 02.03 — Độ dài và khoảng cách: đo hai câu hỏi khác nhau

**02.03A.** Norm=√(25+144)=13; hiệu [0,12] có norm 12.

**02.03B.** [0,4]/4=[0,1]. Vector 0 không thể chia norm vì mẫu số bằng 0.


## 02.04 — Cosine: so hướng sau khi bỏ độ dài

**02.04A.** Dot=1, norm=1 và √2, cosine=1/√2. Phép đo loại độ lớn tổng thể để so hướng.

**02.04B.** Không. Hiệu [1,2] có norm √5. Cùng hướng không có nghĩa cùng tọa độ.


## 02.05 — Ma trận: tính nhiều mẫu cùng một quy tắc

**02.05A.** W shape (4,3); kết quả (10,3). Mỗi cột W có bốn hệ số cho một đầu ra.

**02.05B.** Đóng góp [[4,1],[0,3]], tổng [5,3], cộng bias thành [6,4].


## 02.06 — Hệ phương trình: nhiều ràng buộc cho nhiều ẩn

**02.06A.** Trừ phương trình được x=3; y=2; cả hai vế thỏa.

**02.06B.** Không, vô số nghiệm khi vế phải là 4. Đổi thành 5 thì mâu thuẫn, vô nghiệm.


## 02.07 — Phép biến đổi tuyến tính và thứ tự xử lý

**02.07A.** [6,4]. Tọa độ đầu được nhân 3.

**02.07B.** Không, T(0)=1. Chính xác là affine; cách gọi lớp tuyến tính trong ML thường bao gồm bias theo quy ước sử dụng.


## 03.01 — Mô tả dữ liệu: trung tâm và hình dạng phân bố

**03.01A.** Mean=16/4=4, median=(2+3)/2=2.5. Giá trị 10 kéo mean lên.

**03.01B.** Vị trí ceil(0.8×5)=4, giá trị 7. Cần biết quy ước/nội suy của thư viện trước khi so.


## 03.02 — Phương sai và độ lệch chuẩn: mức phân tán

**03.02A.** Mean=3, độ lệch [−2,0,2], tổng bình phương 8; variance=8/3, std=√(8/3).

**03.02B.** Cộng 100 không đổi phương sai. Nhân −2 làm phương sai gấp 4, std gấp 2; dấu không làm std âm.


## 03.03 — Tổng thể, mẫu và vì sao có chia n−1

**03.03A.** Mean=3, tổng bình phương=2. Chia n=2 được 1; chia n−1=1 được 2.

**03.03B.** Không. Mẫu có thể bỏ lỡ giá trị 2; hiệu chỉnh n−1 không tạo ra thông tin chưa quan sát.


## 03.04 — Tương quan: đo xu hướng tuyến tính, không chứng minh nguyên nhân

**03.04A.** r=1 vì vector độ lệch cùng hướng; đổi thang y bằng số dương không đổi r.

**03.04B.** Độ lệch x đều 0 nên mẫu số 0, r không xác định. nan không có nghĩa tương quan bằng 0.


## 03.05 — Chuẩn hóa: fit trên train, áp dụng lại lúc dự đoán

**03.05A.** z=(14−10)/2=2, cao hơn mean train hai độ lệch chuẩn.

**03.05B.** Biểu diễn đã dùng thông tin của tập giữ riêng; cách đánh giá không còn tách độc lập như thiết kế ban đầu.


## 04.01 — Xác suất bắt đầu bằng nhóm kết quả

**04.01A.** 2/6=1/3; biến cố bù có xác suất 2/3.

**04.01B.** 20+15−5=30 ảnh. Năm ảnh thuộc giao chỉ được tính một lần.


## 04.02 — Xác suất có điều kiện: đổi nhóm ở mẫu số

**04.02A.** 15/20=0.75. Chưa đủ để tính chiều ngược vì thiếu tổng số spam thật.

**04.02B.** Nhóm {4,5,6} có hai số chẵn {4,6}, nên 2/3.


## 04.03 — Bayes: đảo điều kiện bằng các dữ kiện đủ

**04.03A.** Tử=0.45, mẫu=0.45+0.05=0.5; posterior=0.9.

**04.03B.** 10 dương thật tạo 9 báo đúng; 990 âm thật tạo 99 báo nhầm. Posterior=9/108=1/12≈0.083333.


## 04.04 — Độc lập khác với loại trừ nhau

**04.04A.** Bù của cả hai sấp: 1−(1/2)²=3/4.

**04.04B.** Loại trừ nhau vì giao rỗng; không độc lập vì P(giao)=0 khác (1/6)×(1/6).


## 04.05 — Biến ngẫu nhiên và phân phối: xác suất rải trên các giá trị

**04.05A.** C(3,2)×0.2²×0.8=3×0.04×0.8=0.096.

**04.05B.** Không. Chiều cao là mật độ, xác suất khoảng cần diện tích. Với mô hình liên tục này một điểm chính xác có xác suất 0.


## 04.06 — Kỳ vọng: trung bình theo xác suất

**04.06A.** E[X]=1, giá trị thường gặp nhất là 0. Hai khái niệm khác nhau.

**04.06B.** Mean=2; variance=0.5×(1−2)²+0.5×(3−2)²=1; std=1.


## 05.01 — Đạo hàm bắt đầu từ tốc độ thay đổi

**05.01A.** Đạo hàm=4; mức tăng xấp xỉ 0.04; thật (2.01²−4)=0.0401.

**05.01B.** Không. 9 là giá trị đầu ra tại 3; 6 là tỷ lệ thay đổi cục bộ theo x.


## 05.02 — Các quy tắc đạo hàm cơ bản

**05.02A.** f'(x)=6x²−3, tại 2 bằng 21.

**05.02B.** 1×(x+1)+x×1=2x+1. Khai triển x²+x cho cùng đạo hàm.


## 05.03 — Chain rule: truyền độ nhạy qua các bước

**05.03A.** Hàm trong tại 0 bằng 2, độ nhạy trong 3, ngoài 2×2=4; kết quả 12.

**05.03B.** 2 exp(2x); hàm trong 2x có độ nhạy 2, phải nhân thêm tác động đó.


## 05.04 — Đạo hàm riêng và gradient: đang thay đổi cái gì

**05.04A.** Prediction=2, error=−2, loss=4; grad_weight=−4, grad_bias=−4.

**05.04B.** Chúng tạo một vector độ nhạy tại một điểm. Đổi w trước khi tính grad_bias sẽ đo thành phần sau ở điểm khác và tạo cách cập nhật khác.


## 05.05 — Kiểm tra gradient bằng một phép tính khác

**05.05A.** (2.001,1),(1.999,1) cho w; (2,1.001),(2,0.999) cho b.

**05.05B.** Chưa. Kiểm tra h/độ chính xác số, cùng định nghĩa loss, shape, dữ liệu và các tham số giữ nguyên.


## 06.01 — Loss: chọn cách đo sai sau khi đã hiểu hàm số

**06.01A.** Sai số [−1,3]; MAE=(1+3)/2=2; MSE=(1+9)/2=5.

**06.01B.** p=0.8 cho khoảng 0.223144, p=0.2 cho khoảng 1.609438; giá trị 0.8 có loss thấp hơn.


## 06.02 — Một bước học: vì sao trừ gradient

**06.02A.** Gradient=−6, w_new=0.6, loss=(0.6−3)²=5.76.

**06.02B.** Δw=−0.05×(−8)=+0.4. Gradient 0 chưa chứng minh cực tiểu; ví dụ −w² tại 0 có cực đại.


## 06.03 — Ghép các bước thành vòng huấn luyện

**06.03A.** 21 giá trị, từ bước 0 đến bước 20.

**06.03B.** (2,1) và (1,3) đều cho 5 tại x=2; tại x=3 lần lượt 7 và 6, khác nhau.


## 06.04 — Fit, đánh giá và inference là ba công việc

**06.04A.** Dự đoán≈10.333333; chưa có y thì chưa tính được loss cho mẫu này.

**06.04B.** Không. Tham số đã phụ thuộc nhãn test; cần cách đánh giá khác phù hợp thay vì báo như tập độc lập ban đầu.


## 06.05 — Bài tổng hợp và mốc đủ để đi tiếp

**06.05A.** Ví dụ: tự tính và đối chiếu bước đầu; tự đổi learning rate và giải thích loss; kiểm tra fit không dùng nhãn test; các cách khác có lập luận cũng được.

**06.05B.** Chưa. Cần truy vấn/tài liệu đánh giá và tiêu chí liên quan, phân tích kết quả sai, kiểm tra biểu diễn và chất lượng xếp hạng.
