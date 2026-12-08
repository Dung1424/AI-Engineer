# Phần 05 — Idempotency và transaction

Hiểu retry/crash; ôn SQLite khi cần.

## Các bài theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 05.01 | [Idempotency key: gửi lại không tạo tác vụ mới](lessons/01-request-keys.md) |
| 05.02 | [Ledger và transaction của publication cục bộ](lessons/02-local-effect-ledger.md) |
| 05.03 | [Effect ngoài và khoảng trống khi crash](lessons/03-external-effects-and-outbox.md) |
| 05.04 | [Hai request cùng version: xử lý cạnh tranh](lessons/04-concurrency-and-versions.md) |

## Lab và bài tự viết

Sau [setup](../00-setup/README.md), từ thư mục chặng:

```bash
python 05-idempotency-and-transactions/example.py
python check_exercises.py --module 05
```

Đọc bài, tự dự đoán đầu ra rồi mới chạy lab. Viết hàm trong `exercises.py` theo docstring; `solutions.py` là đáp án riêng để đối chiếu sau khi thử. Checker không chấm thay các câu giải thích.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
