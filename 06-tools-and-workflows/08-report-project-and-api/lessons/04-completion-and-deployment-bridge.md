# Bài 08.04 — Hoàn thành chặng và nối triển khai

## Một vòng tự làm

Định nghĩa tool có schema/output/effect, thử input đúng/sai. Vẽ happy/error/stop và state cần lưu. Chạy core, đọc draft, review đúng hash, đối chiếu publication91.45 USD của fixture.

Thử request lặp, version cũ, dữ liệu sai, retry và restart. Theo trace để nói bước nào chạy lại, bước nào đã commit. Chạy agent demo và tách scripted/model thật, facts/model text, allowlist/budget.

## Mốc hiểu cần giữ

Schema không thay quyền; checkpoint không tự exactly-once effect ngoài; cooperative deadline không kill code bất kỳ; model_finished không thay task success. Chưa cần thuộc mọi framework để hiểu các ranh giới này.

Solutions pass chỉ hỗ trợ bài code. Tự thay ví dụ và giải thích là phần vẫn cần làm; không tự đánh dấu tiến độ chỉ vì đáp án chạy đúng.

## Chặng cuối

Tiếp theo là môi trường/cấu hình, kiểm thử hệ thống, quyền/tài nguyên, observability, phát hành/rollback/backup và portfolio. Core hiện dạy cơ chế local có phạm vi rõ, chưa thay mọi phần vận hành đó.

## Tự làm

**08.04A.** Checkpoint có tự exactly-once mọi effect ngoài không?

**08.04B.** Sang triển khai còn nhóm việc gì?

[Lời giải theo mã 08.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự vận hành/giải thích được core và nền sang chặng7.

[Mục lục phần](../README.md) · [Bài trước](../../08-report-project-and-api/lessons/03-api-and-recovery.md)
