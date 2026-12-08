# Bài 07.03 — Chạy train rồi đọc đúng các lần cập nhật

## Lệnh từ thư mục chặng

Sau khi cài môi trường, chạy `digit-dl-train`. Tương đương `python -m digit_dl.training`. Mặc định là CPU, 12 epoch, batch 64, Adam lr 0.001, seed 42. Không cần mở API hoặc cổng mạng để train.

1,077 mẫu train tạo 17 batch/epoch và 204 optimizer step trong 12 epoch. Validation chạy sau từng epoch để lựa chọn checkpoint. Test không tham gia gradient hoặc quyết định epoch tốt nhất.

## File đầu ra nằm ở đâu

Mặc định outputs/digit-capstone có model.pt, report.json, history.json, errors.csv, split_manifest.csv, model_card.md và hai hình báo cáo. Lệnh chạy lại ghi đè cùng thư mục; dùng `--output outputs/run-02` nếu muốn giữ lần cũ để so.

`--epochs` đổi ngân sách train; `--device mps` yêu cầu MPS sẵn sàng, `--device cpu` là lựa chọn đối chiếu. Khi đổi cấu hình sau khi đã xem test, hãy coi đó là một vòng phát triển mới và không quảng bá cùng test như chưa từng được dùng.

## Điều cần quan sát

Đọc lịch sử train/validation loss, epoch được chọn và số lỗi. Nếu lệnh chạy xong, mới xác nhận đường thực thi hoạt động; muốn biết model hữu ích phải so baseline và xem dữ liệu/lỗi.

Không refit thêm trên train+validation sau khi đã chọn rồi vẫn giữ báo cáo cũ cho model mới. Artifact đang lưu là đúng trạng thái đã khôi phục và chấm test theo quy trình này.

## Tự làm

**07.03A.** Lệnh train có cần API đang chạy không?

**07.03B.** Đổi model sau khi xem test rồi giữ nguyên báo cáo cũ có đúng không?

[Lời giải theo mã 07.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chạy được train và giải thích được cấu hình, đầu ra, thời điểm dùng mỗi tập.

[Mục lục phần](../README.md) · [Bài trước](../../07-image-project/lessons/02-project-layers.md) · [Bài tiếp](../../07-image-project/lessons/04-read-reports-and-errors.md)
