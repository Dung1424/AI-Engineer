# Bài 07.03 — Chủ động gây lỗi để kiểm phục hồi

## Không chỉ happy path

Tests inject transient/permanent error, clock quá deadline, crash trước commit và hai advances cùng version. Không cần làm hỏng dịch vụ thật hoặc sleep lâu để có điều kiện đó.

Handler fail hai lần rồi hồi phục kiểm retry/resume. Fake clock kiểm cooperative deadline. Phát lỗi ở save sau insert publication kiểm rollback cả publication/state.

## Bằng chứng nào đang được tạo

Restart sau validate kiểm bước đã commit không bị chạy lại. Malicious planner kiểm tool ngoài quyền bị chặn và loop dừng. Chúng xác minh cơ chế, chưa đo hard timeout mọi thư viện hay chất lượng model thật.

Đổi code cần xác định scenario ảnh hưởng rồi chạy checks phù hợp. Không chỉ sửa assertion cho qua khi ngữ nghĩa retry/commit đã khác.

## Tự thiết kế test

Vẽ điểm lỗi trước/sau effect/commit, nêu state, ledger, event mong đợi. Số test pass có ích khi hiểu chúng kiểm gì, không là chứng chỉ production chung.

## Tự làm

**07.03A.** Có cần sleep60 giây để kiểm deadline trong unit test không?

**07.03B.** Crash sau insert trước commit kiểm gì?

[Lời giải theo mã 07.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Thiết kế fault scenario và nêu đúng giới hạn kiểm chứng.

[Mục lục phần](../README.md) · [Bài trước](../../07-tracing-and-evaluation/lessons/02-golden-data-and-reconciliation.md) · [Bài tiếp](../../07-tracing-and-evaluation/lessons/04-evaluate-an-agent.md)
