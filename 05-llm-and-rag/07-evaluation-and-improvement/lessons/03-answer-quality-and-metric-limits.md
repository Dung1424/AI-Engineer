# Bài 07.03 — Đo câu trả lời: đúng, đủ và bám nguồn

## Không gộp mọi thứ thành một điểm

Correctness hỏi nội dung có đúng với yêu cầu/đáp án hay không. Faithfulness hỏi claim có được evidence hỗ trợ. Completeness hỏi còn thiếu phần cần trả lời không. Abstention chấm quyết định không trả lời khi thiếu căn cứ. Một câu có thể đúng tình cờ mà không bám nguồn, hoặc bám một đoạn nhưng không đủ đáp án.

Citation membership chỉ kiểm tra ID đã thấy, không chứng minh claim. Proxy expected_terms kiểm một vài từ/cụm xuất hiện trong answer; một câu sai vẫn có thể chứa đúng các từ đó. Report ghi rõ chữ proxy để tránh nhầm.

## BLEU/ROUGE không tự là factuality

Các metric overlap có thể hữu ích ở một số nhiệm vụ và cách tham chiếu, nhưng câu diễn đạt khác mà đúng có thể overlap thấp, câu sai số nhỏ mà overlap cao. Không dùng chúng làm bộ xác minh sự thật duy nhất cho hỏi đáp có nguồn.

LLM-as-judge cũng cần rubric, examples/hiệu chuẩn, theo dõi thiên lệch và đối chiếu người đánh giá. Một judge model không tự là oracle miễn sai.

## Áp dụng

Lấy vài câu sai và phân loại lỗi trước khi chọn metric. Ghi câu hỏi, answer, evidence, rubric và kết luận có lý do. Nếu chưa gọi LLM thật, không gán kết quả offline thành chất lượng generation.

## Tự làm

**07.03A.** Citation ID hợp lệ có chứng minh faithfulness không?

**07.03B.** ROUGE cao có bảo đảm mọi con số đúng không?

[Lời giải theo mã 07.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Dùng metric theo đúng câu hỏi và nhận ra proxy/giới hạn judge.

[Mục lục phần](../README.md) · [Bài trước](../../07-evaluation-and-improvement/lessons/02-retrieval-recall-and-mrr.md) · [Bài tiếp](../../07-evaluation-and-improvement/lessons/04-error-analysis-and-experiments.md)
