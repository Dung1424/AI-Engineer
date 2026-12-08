# Bài 04.05 — Điểm xác suất, hiệu chuẩn và nhiều lớp

## 0.8 có nghĩa gì cần được kiểm tra

Một model trả score 0.8 không tự bảo đảm đúng trong 80% mọi request riêng lẻ. Hiệu chuẩn xét các nhóm dự báo xác suất tương tự: trong nhiều mẫu được dự báo gần 0.8, tỷ lệ dương thực tế có gần 0.8 không, trên dữ liệu phù hợp?

Dữ liệu ít hoặc nhóm hẹp có thể làm ước lượng không ổn định. Model có ranking tốt vẫn có xác suất kém hiệu chuẩn; đổi threshold không tự sửa hiệu chuẩn của score.

## Chấm xác suất bằng loss

Brier score nhị phân lấy trung bình (p−y)². Với y=1, p=0.8 cho 0.04; p=0.6 cho 0.16. Log-loss phạt mạnh dự báo tự tin sai: y=1,p=0.1 cho −ln(0.1)≈2.303, lớn hơn p=0.8 cho khoảng 0.223.

Đây là metric khác với accuracy hoặc F1 sau khi cắt ngưỡng. Một hệ thống cần quyết định theo chi phí/xác suất phải xem cả chất lượng xác suất phù hợp.

## Nếu cần hiệu chuẩn

Các cách như sigmoid hoặc isotonic calibration cần dữ liệu giữ riêng hoặc CV phù hợp. Không fit bộ hiệu chuẩn trên những nhãn test rồi vẫn coi test độc lập. Project hiện chưa hiệu chuẩn; model card nói rõ giới hạn đó để tránh diễn giải quá mức.

## Đa lớp và nhiều nhãn

Với ba lớp, predict_proba thường có ba cột theo classes_. Chọn argmax là một quy tắc đơn giản; metric cần nêu macro/micro/weighted nếu gộp nhiều lớp. Macro cho mỗi lớp trọng số ngang nhau; weighted tính theo support. Một số gộp có thể che lớp hiếm yếu.

Nhiều nhãn là mỗi mẫu có thể thuộc nhiều lớp đồng thời, nên thường cần các điểm/ngưỡng cho từng nhãn và metric khác. Capstone chỉ nhị phân để bạn theo dõi rõ; hiểu ranh giới đó trước khi mở rộng.

## Tự làm

**04.05A.** Model có AUC cao nhưng các score 0.9 chỉ có khoảng 0.6 dương trong nhóm tương ứng. Có thể nói ranking và calibration đều tốt không?

**04.05B.** Một model ba lớp trả ba xác suất. Vì sao phải giữ ánh xạ classes_ khi đưa vào API?

[Lời giải: tìm mã 04.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Không nhầm score với độ chắc chắn được bảo đảm và biết khi nào cần đánh giá/hiệu chuẩn riêng.

[Mục lục phần](../README.md) · [Bài trước](../../04-classification/lessons/04-thresholds-and-ranking.md) · [Bài tiếp](../../05-model-families/lessons/01-decision-trees.md)
