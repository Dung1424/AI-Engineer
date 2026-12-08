# Bài 01.03 — Hồi quy, phân loại và học không giám sát

## Đầu ra quyết định loại bài toán

Dự báo 35.7 suất ăn là hồi quy: đầu ra là một lượng số. Dự đoán ticket cần theo dõi hay không là phân loại nhị phân: đầu ra thuộc hai lớp đã định nghĩa. Nhận diện ba loại hoa là phân loại đa lớp, mỗi mẫu chọn một trong ba nhãn.

Nhãn có thể được mã hóa 0,1,2 nhưng các mã đó không biến bài toán thành hồi quy. Khoảng cách giữa hai mã không tự mang nghĩa số học. Nếu một ảnh có thể đồng thời chứa mèo và xe, đó là nhiều nhãn cho một mẫu, khác chọn đúng một trong nhiều lớp.

## Khi không có nhãn sẵn

Phân cụm tìm nhóm theo các đặc trưng mà không nhận nhãn đúng từng mẫu. Với khách hàng, thuật toán có thể gom các kiểu hành vi gần nhau; các số cụm 0,1,2 không phải ba loại khách đã được xác nhận trước.

PCA tạo một biểu diễn ít chiều giữ nhiều phương sai theo quy tắc toán học của nó. Phát hiện bất thường chấm mức khác biệt theo một mô hình dữ liệu. Các công cụ này không tự hiểu “có giá trị kinh doanh” hay “lỗi thật”. Cần cách diễn giải/đánh giá riêng.

## Phân biệt model với chức năng sản phẩm

Một chức năng có thể kết hợp nhiều bài toán: lấy nhóm ticket, phân loại mức cần theo dõi, rồi xếp hàng xử lý. Không nên chọn thuật toán trước rồi cố ép mọi yêu cầu vào nó.

Bắt đầu bằng câu: đầu vào là gì, đầu ra cần dạng nào, có nhãn hay không và đo kết quả tốt ra sao? Với câu hỏi đó mới chọn được metric và cách chia dữ liệu phù hợp.

## Phạm vi chặng này

Học chắc hồi quy và phân loại dữ liệu bảng, sau đó làm quen phân cụm, PCA và bất thường. Reinforcement Learning, mạng nơ ron sâu và mô hình ngôn ngữ có bài toán/cách học khác; không cần học hết chúng để hoàn thành project bảng của chặng này.

## Tự làm

**01.03A.** Dự đoán số phút chờ và dự đoán nhãn chờ lâu/không lâu là cùng loại bài toán không?

**01.03B.** KMeans cho cụm 2 có nghĩa là nhãn thật “khách quan trọng” không?

[Lời giải: tìm mã 01.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn được loại bài toán từ đầu ra và không nhầm mã nhãn/cụm với một đại lượng số có nghĩa.

[Mục lục phần](../README.md) · [Bài trước](../../01-foundations/lessons/02-samples-features-and-targets.md) · [Bài tiếp](../../01-foundations/lessons/04-fit-predict-and-parameters.md)
