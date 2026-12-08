# Bài 08.02 — Chạy train và hiểu chính xác tập nào được dùng

## Chuẩn bị một môi trường riêng

Làm theo [00-setup](../../00-setup/README.md). Từ thư mục chặng, cài requirements có project dạng editable để Python tìm được package `ticket_ml`. Mỗi lần đổi code nguồn trong checkout, không cần chép module sang chỗ khác để chạy.

Chạy `ticket-ml-train`. Có thể dùng tương đương `python -m ticket_ml.training`. Các mặc định đọc data/tickets.csv và ghi outputs/ticket-capstone. Dùng `--data`/`--output` khi muốn một thí nghiệm ở vị trí khác; `--no-plots` bỏ hình nhưng vẫn tạo báo cáo số.

## Các bước lựa chọn theo đúng thứ tự

CSV có 960 mẫu; chia 576 train,192 validation,192 test. So logistic regression với C=[0.1,1,10] và forest với hai mức depth,hai mức min_samples_leaf. Tổng 7 cấu hình, mỗi cấu hình 4 fold, tức 28 fit fold cộng các lần refit cấu hình tốt của mỗi họ.

Chọn họ có mean CV AP tốt hơn. Model tốt của mỗi search đã refit trên toàn train đưa vào search, không trên toàn CSV. Dùng model được chọn dự đoán validation rồi chọn threshold theo F1 và quy tắc hòa đã nêu. Giữ model đó, không refit train+validation sau khi chọn threshold, để điểm/ngưỡng dùng cùng trạng thái model.

## Baseline và lần đánh giá cuối

Dummy prior cũng fit train và chọn ngưỡng riêng trên validation. Tới lúc này mới tính test metric cho model và baseline. Ghi đúng quy trình để không nhầm một score tune trên validation thành score test.

Nếu muốn refit bằng thêm dữ liệu trước triển khai, cần thiết kế lại cách chọn/kiểm chứng ngưỡng và đánh giá. Không tự chèn một dòng fit sau khi đã chốt mà bỏ qua việc trạng thái model thay đổi.

## Áp dụng

Sau chạy, mở report.json đọc sizes,selection_metric,candidates,threshold và test. Model tốt trên dữ liệu giả lập chỉ chứng minh code/luồng có thể kiểm chứng ở bài học, chưa cho thấy ticket thật sẽ đạt cùng metric.

## Tự làm

**08.02A.** Trong project, 7 cấu hình và 4 fold tạo bao nhiêu lượt fit fold, trước các lần refit?

**08.02B.** Sau khi chọn threshold bằng model train, refit model trên train+validation có giữ nguyên phân phối điểm chắc chắn không?

[Lời giải: tìm mã 08.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chạy train và truy được từng quyết định về đúng tập dữ liệu, không thêm fit sau bước chốt một cách vô thức.

[Mục lục phần](../README.md) · [Bài trước](../../08-project-and-api/lessons/01-project-architecture.md) · [Bài tiếp](../../08-project-and-api/lessons/03-reports-and-model-card.md)
