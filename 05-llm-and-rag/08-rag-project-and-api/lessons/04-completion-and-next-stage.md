# Bài 08.04 — Tự hoàn thành chặng và bước sang tools/workflow

## Bài tổng hợp

Tự giải thích token→embedding→attention→logits→token tiếp theo. Chạy attention số nhỏ, thử mask; nếu học nhánh neural thì đọc tiny LM theo loop đã biết. Không cần train LLM khổng lồ để hiểu nền hoặc xây ứng dụng RAG.

Tự index corpus giả lập, hỏi một câu có/không đáp án, đọc hits và citations. Chạy dev/test, chỉ ra ít nhất một thất bại và vì sao một metric cao không chứng minh toàn hệ tốt. Chạy API và kiểm tra lỗi/provider mode rõ ràng.

## Một thay đổi có giả thuyết

Thử chunk hoặc query trên dev và ghi tác động. Nếu thay generator/embedding thật, chấm lại theo đúng model; không dùng số offline làm số chất lượng LLM. Nếu đã đọc lỗi test để phát triển, ghi rõ cần protocol độc lập mới.

Mốc hoàn thành là theo được luồng và giải thích giới hạn, không chỉ chạy solutions pass. Tên file/hàm/keys tiếng Anh; giải thích/kết quả học tiếng Việt theo quy ước chung.

## Chặng 6 sẽ thêm gì

Tool calling/workflow/agent thêm hành động và điều phối nhiều bước. Cần hợp đồng tool, validation, quyền, timeout, retry và điều kiện dừng. RAG hiện chỉ đọc/tìm/trả lời, không tự được quyền gửi email, sửa DB hoặc chạy shell vì model yêu cầu.

## Tự làm

**08.04A.** Chạy đáp án pass có tự chứng minh bạn hiểu cả chặng không?

**08.04B.** Tool JSON do model sinh có tự trao quyền thực thi không?

[Lời giải theo mã 08.04](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tự vận hành/giải thích được phạm vi đã làm và nền cần mang sang chặng 6.

[Mục lục phần](../README.md) · [Bài trước](../../08-rag-project-and-api/lessons/03-connect-a-real-local-model.md)
