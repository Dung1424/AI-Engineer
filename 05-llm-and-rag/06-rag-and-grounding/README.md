# Phần 06 — RAG và căn cứ câu trả lời

Theo được luồng indexing/search và giao ước model.

## Các bài theo thứ tự

| Bài | Nội dung |
| --- | --- |
| 06.01 | [RAG có hai luồng cần đọc riêng](lessons/01-offline-and-online-flows.md) |
| 06.02 | [Chọn context và giữ đủ điều kiện](lessons/02-context-packing-and-evidence.md) |
| 06.03 | [Có nguồn, được nguồn hỗ trợ và biết từ chối](lessons/03-citations-and-abstention.md) |
| 06.04 | [Tài liệu là dữ liệu, không là quyền ra lệnh](lessons/04-untrusted-context-and-tool-boundaries.md) |

## Lab và bài tự viết

Sau [setup](../00-setup/README.md), từ thư mục chặng:

```bash
python 06-rag-and-grounding/example.py
python check_exercises.py --module 06
```

Đọc bài, tự dự đoán đầu ra rồi mới chạy lab. Viết hàm trong `exercises.py` theo docstring; `solutions.py` là đáp án riêng để đối chiếu sau khi thử. Checker không chấm thay các câu giải thích.

[Bài luyện](../WORKBOOK.md) · [Đáp án](../WORKBOOK_ANSWERS.md) · [Tiến độ](../PROGRESS.md) · [Mục lục chặng](../README.md)
