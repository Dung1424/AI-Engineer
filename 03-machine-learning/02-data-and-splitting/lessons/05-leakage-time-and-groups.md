# Bài 02.05 — Rò rỉ dữ liệu, thời gian và nhóm đối tượng

## Score cao do nhìn đáp án trước

Leakage xảy ra khi quá trình học/lựa chọn dùng thông tin không được phép có trong tình huống đánh giá. Đưa nhãn vào X là trường hợp rõ. Dùng thống kê toàn bộ dữ liệu trước CV là trường hợp dễ bỏ qua hơn.

Pipeline giúp giữ các bước fit theo fold, nhưng không xóa được một cột vốn chứa tương lai. Bạn phải kiểm tra ý nghĩa và thời điểm tạo đặc trưng trước khi đưa vào pipeline.

## Khi cần chia theo nhóm

Nếu một khách có nhiều ticket, chia ngẫu nhiên theo hàng có thể cho cùng khách vào train và test. Nếu mục tiêu là phục vụ khách mới, score có thể phản ánh việc biết trước khách cũ. Dùng group split/CV phù hợp để cùng một đối tượng không rơi vào hai phía.

ID khác nhau chưa chứng minh mẫu độc lập. Các ảnh gần trùng, các đoạn cắt từ cùng cuộc gọi hoặc các bản ghi cùng phiên có thể mang thông tin liên quan. Đơn vị nhóm cần dựa trên cách thu dữ liệu.

## Khi cần chia theo thời gian

Muốn dự báo tương lai, train nên dựa quá khứ và đánh giá trên thời gian sau theo thiết kế. Shuffle có thể đưa các mẫu tương lai vào việc fit. Cần xét thêm độ trễ nhãn, đặc trưng rolling và khoảng cách giữa các tập để không chia chồng thông tin.

Project dùng dữ liệu được sinh IID, mỗi ticket độc lập trong bộ sinh, nên random stratified split là giả định dạy học đã ghi rõ. Không copy cách chia đó sang chuỗi thời gian hoặc dữ liệu nhóm mà bỏ qua mục tiêu.

## Áp dụng

Trước khi tin một metric, kiểm tra ba câu: có đáp án/tương lai trong đặc trưng không; các mẫu giữa tập có thật sự tách theo đối tượng không; preprocessing/model được fit trên những hàng nào? Nếu thấy leakage, sửa thiết kế và đánh giá lại; chỉ đổi seed không chữa nguyên nhân.

## Tự làm

**02.05A.** Cắt 10 đoạn từ cùng cuộc gọi rồi chia ngẫu nhiên vào train/test có phù hợp để đánh giá cuộc gọi mới không?

**02.05B.** Một Pipeline đã có StandardScaler có tự ngăn cột doanh thu sau ngày dự báo bị đưa vào X không?

[Lời giải: tìm mã 02.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Nhận diện được leakage qua cột, qua fit tiền xử lý và qua cách chia nhóm/thời gian.

[Mục lục phần](../README.md) · [Bài trước](../../02-data-and-splitting/lessons/04-train-validation-test.md) · [Bài tiếp](../../03-regression/lessons/01-baselines.md)
