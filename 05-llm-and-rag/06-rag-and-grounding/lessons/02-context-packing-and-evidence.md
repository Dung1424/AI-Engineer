# Bài 06.02 — Chọn context và giữ đủ điều kiện

## Retrieve nhiều hơn phần sẽ gửi

Hits tìm được là ứng viên; context là những đoạn thực sự được đưa cho generator. Score thấp, trùng nội dung hoặc quá budget có thể bị loại. Citation hợp lệ phải trỏ về context đã gửi, không chỉ một hit bất kỳ từng thấy.

Ví dụ budget 600 ký tự quy ước, ba đoạn có chi phí 400,300,150 theo thứ tự. Bộ greedy giữ 400, bỏ 300, nhận 150: tổng 550. Đây là budget ký tự gồm overhead app quy ước, không số token chính xác của provider.

## Không cắt mất điều kiện

Một câu “được gia hạn 7 ngày” thiếu “nếu chưa có người đặt trước” có thể dẫn đáp án sai. Gửi nguyên đơn vị evidence hợp lý giúp giữ nghĩa; nếu cần cắt lại phải giữ liên kết tới nguồn/offset.

Project đặt max_context_chars=1800, top_k mặc định 3 và không cắt giữa một chunk để vừa budget. Giới hạn này không chứng minh toàn prompt vừa token context; model/tokenizer thật cần đếm riêng và dành chỗ đầu ra.

## Áp dụng

Ghi cả retrieved IDs và context/citation IDs để biết đoạn bị bỏ ở đâu. Nếu đoạn đúng tìm được nhưng không được gửi, cải thiện packing/ordering/budget trước khi trách generator không đọc nguồn.

## Tự làm

**06.02A.** Greedy budget600 với chi phí [400,300,150] giữ tổng bao nhiêu theo ví dụ?

**06.02B.** ID có trong retrieval nhưng không gửi trong context có được model dẫn tùy ý không?

[Lời giải theo mã 06.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Phân biệt hits/context và quản lý budget theo đơn vị rõ.

[Mục lục phần](../README.md) · [Bài trước](../../06-rag-and-grounding/lessons/01-offline-and-online-flows.md) · [Bài tiếp](../../06-rag-and-grounding/lessons/03-citations-and-abstention.md)
