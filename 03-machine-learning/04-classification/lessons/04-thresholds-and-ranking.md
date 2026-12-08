# Bài 04.04 — Ngưỡng quyết định khác với chất lượng xếp hạng

## Cùng model, nhiều nhãn quyết định

Có scores=[0.9,0.7,0.4,0.2], nhãn thật [1,0,1,0]. Ngưỡng 0.5 cho nhãn [1,1,0,0]: TP=1,FP=1,FN=1,TN=1, F1=0.5. Ngưỡng 0.3 cho [1,1,1,0]: TP=2,FP=1,FN=0,TN=1, precision=2/3, recall=1,F1=0.8.

![Giữ nguyên bốn score, thay ngưỡng để thấy quyết định và F1 đổi](../../figures/threshold-decisions.png)

Vùng nền xanh là vùng chọn lớp 1. Chấm xanh lá là quyết định đúng, chấm đỏ là sai. Hạ ngưỡng từ 0.5 xuống 0.3 giúp chọn thêm mẫu C thật sự dương; xuống 0.1 lại chọn thêm mẫu D âm. Chính các mẫu đi qua ngưỡng làm metric đổi; model chưa học lại lần nào.

Hạ ngưỡng thường làm nhiều mẫu được chọn hơn; trên cùng scores theo quy tắc này recall không giảm, nhưng precision có thể tăng hoặc giảm tùy các mẫu mới thêm. Không kết luận precision luôn giảm một cách toán học chỉ từ việc hạ threshold.

## Chọn bằng dữ liệu nào

Project chọn threshold trên validation, tối đa F1 trong lưới 0.2–0.8. Nếu hòa thì ưu tiên precision rồi ngưỡng cao hơn. Sau đó giữ cố định khi chấm test. Đó là một quy tắc lựa chọn minh họa, không phải ngưỡng tối ưu mọi chi phí.

Nếu có giới hạn xử lý một ngày, có thể chọn top-k hoặc tối ưu chi phí phù hợp thay vì F1. Mục tiêu phải được xác định trước khi xem kết quả cuối.

## ROC-AUC và average precision đọc gì

ROC-AUC xét khả năng xếp một mẫu dương cao hơn một mẫu âm, có quy ước xử lý hòa. Ví dụ trên có 4 cặp dương/âm, dương thắng 3, AUC=0.75. Average precision tổng hợp precision tại các lần tăng recall theo thứ hạng; ví dụ này AP=1×0.5+(2/3)×0.5=5/6≈0.8333.

AP không đồng nhất mọi cách tính diện tích PR bằng nội suy. Cần ghi metric thư viện dùng. AUC/AP đánh giá scores theo nhiều mức ngưỡng; không thay quyết định vận hành tại ngưỡng cụ thể, cũng không chứng minh xác suất đã hiệu chuẩn.

## Tự làm

**04.04A.** Với ví dụ trên, threshold=0.1 cho precision/recall/F1 bao nhiêu?

**04.04B.** Có nên thử 100 threshold trên test rồi báo threshold tốt nhất trên chính test không?

[Lời giải: tìm mã 04.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự đổi threshold, tính metric và phân biệt đánh giá ranking với quyết định ở một ngưỡng.

[Mục lục phần](../README.md) · [Bài trước](../../04-classification/lessons/03-imbalance-and-baselines.md) · [Bài tiếp](../../04-classification/lessons/05-probability-and-calibration.md)
