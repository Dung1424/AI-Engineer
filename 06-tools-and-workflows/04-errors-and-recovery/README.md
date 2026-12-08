# Phần 04 — Lỗi và phục hồi

Theo được state/graph/checkpoint.

## Các bài theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 04.01 | [Lỗi nào sửa dữ liệu, lỗi nào thử lại](lessons/01-classify-failures.md) |
| 04.02 | [Retry có giới hạn và chỉ ở ranh giới an toàn](lessons/02-retry-budget-and-backoff.md) |
| 04.03 | [Deadline, timeout và cancel không phải phép xóa thời gian](lessons/03-timeouts-and-cancellation.md) |
| 04.04 | [Resume, terminal state và điều kiện dừng](lessons/04-resume-and-stop-conditions.md) |

## Lab và bài tự viết

Sau [setup](../00-setup/README.md), từ thư mục chặng:

```bash
python 04-errors-and-recovery/example.py
python check_exercises.py --module 04
```

Đọc bài, tự dự đoán đầu ra rồi mới chạy lab. Viết hàm trong `exercises.py` theo docstring; `solutions.py` là đáp án riêng để đối chiếu sau khi thử. Checker không chấm thay các câu giải thích.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
