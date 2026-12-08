# Bài 05.06 — Naive Bayes: xác suất và giả định độc lập có điều kiện

## Ghép bằng chứng theo nhãn

Với phân loại văn bản, muốn so P(spam|các từ) và P(thường|các từ). Bayes liên hệ posterior với prior của lớp và khả năng quan sát bằng chứng trong lớp đó. Naive Bayes giả định các đặc trưng độc lập có điều kiện khi đã biết lớp, để tách xác suất chung thành tích dễ ước lượng.

Ví dụ hai dấu hiệu A,B: prior spam=0.2, P(A|spam)=0.8,P(B|spam)=0.5. Điểm chưa chuẩn hóa cho spam là 0.2×0.8×0.5=0.08. Lớp thường có prior=0.8,P(A|thường)=0.1,P(B|thường)=0.2, điểm=0.016. Chuẩn hóa hai điểm cho posterior spam=0.08/0.096=5/6.

Các tích này chỉ hợp lệ theo giả định nêu. Các từ trong thực tế có thể liên quan mạnh, nên kết quả xác suất cần đánh giá chứ không coi giả định là sự thật.

## Chọn biến thể theo dữ liệu

MultinomialNB phù hợp các đặc trưng đếm/không âm theo mô hình của nó; GaussianNB mô hình hóa cột số bằng phân phối Gaussian trong từng lớp. Không dùng cùng một bộ giả định cho mọi kiểu dữ liệu mà không kiểm tra.

Nếu một từ chưa xuất hiện trong một lớp, ước lượng tần suất thô có thể bằng 0 và làm cả tích bằng 0. Smoothing thêm một mức hiệu chỉnh để tránh hiện tượng đó; mức smoothing là một cấu hình cần hiểu.

## Áp dụng

Naive Bayes thường là baseline nhanh, đặc biệt với biểu diễn từ phù hợp. Lab dùng ví dụ đếm từ riêng, không ép các vector StandardScaler có số âm vào MultinomialNB. Khi nhiều xác suất nhỏ được nhân, triển khai thường tính trong log-space để ổn định hơn.

Bạn cần hiểu chuỗi giả định, không phải thuộc tên một thư viện. So baseline này với model khác bằng cùng dữ liệu/cách đánh giá trước khi quyết định.

## Tự làm

**05.06A.** Với các điểm chưa chuẩn hóa 0.08 và 0.016, xác suất lớp đầu sau chuẩn hóa là bao nhiêu?

**05.06B.** Có nên đưa đặc trưng đếm từ đã StandardScaler thành âm vào MultinomialNB không?

[Lời giải: tìm mã 05.06](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được một ví dụ Bayes có điều kiện và nói rõ giả định/kiểu đặc trưng của biến thể dùng.

[Mục lục phần](../README.md) · [Bài trước](../../05-model-families/lessons/05-support-vector-machines.md) · [Bài tiếp](../../06-validation-and-tuning/lessons/01-underfit-and-overfit.md)
