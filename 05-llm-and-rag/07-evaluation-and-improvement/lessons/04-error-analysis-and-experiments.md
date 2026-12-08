# Bài 07.04 — Phân tích lỗi rồi cải thiện có bằng chứng

## Tìm bước đầu tiên sai

Nguồn không có: cần dữ liệu hoặc từ chối. Parser mất thông tin: sửa ingestion. Đoạn đúng ngoài top-k: xem query/retrieval. Đúng hit nhưng không vào context: xem packing. Context đủ mà answer sai: xem prompt/model/validation. Lỗi provider là một nhánh vận hành riêng.

Một bảng lỗi hữu ích giữ query, gold, retrieved IDs/text, context IDs, answer, citation và loại lỗi. Chỉ thay model mà chưa biết lỗi ở đâu có thể tốn chi phí mà không giải quyết nguyên nhân.

## Quan sát từ chính project

Ở chế độ offline, test document Recall@3 và term coverage proxy đều có thể 1.0, nhưng abstention accuracy chỉ 0.7: ba câu gần miền bị đánh dấu answered dù không có giá trị cần tìm. Citation membership 1.0 cũng không xóa thất bại đó.

Những số này minh họa tính độc lập các tầng trên bộ nhỏ; không tune lại test để làm đẹp báo cáo. Một thử nghiệm mới cần dev và test/protocol phù hợp.

![Recall cao vẫn đi cùng lỗi từ chối trong bộ offline](../../figures/offline-evaluation-limits.png)

Các cột có mẫu số/ý nghĩa riêng, không lấy trung bình chúng thành “độ chính xác RAG”. Hình này đo chế độ trích đoạn offline, không là chất lượng sinh của LLM.

## Áp dụng

Thay một yếu tố mỗi lượt, ghi cấu hình/phiên bản, chất lượng và latency. Chấp nhận kết quả không cải thiện. Chỉ thêm rerank/semantic/LLM lớn khi có giả thuyết rằng nó sửa đúng loại lỗi đã quan sát.

## Tự làm

**07.04A.** Recall=1 có thể đi cùng abstention kém không?

**07.04B.** Nếu parser mất điều kiện, nên thử sửa parser hay tăng size generator trước?

[Lời giải theo mã 07.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân loại lỗi theo luồng và thiết kế phép so có kiểm chứng.

[Mục lục phần](../README.md) · [Bài trước](../../07-evaluation-and-improvement/lessons/03-answer-quality-and-metric-limits.md) · [Bài tiếp](../../08-rag-project-and-api/lessons/01-project-layers.md)
