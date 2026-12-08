# Đáp án bài luyện LLM và RAG

Đối chiếu sau khi tự tính; đổi số/điều kiện để kiểm tra khả năng giải thích.

## 01.01 Language model học gì, khác ứng dụng chat thế nào

**01.01A.** Không; cần kiểm tra nguồn và kết quả theo nhiệm vụ.

**01.01B.** Không; còn prompt, lịch sử, retrieval/tools, giao diện và các bước kiểm tra.

## 01.02 Token, ký tự, byte và token ID

**01.02A.** Không; ký tự, byte và token khác đơn vị.

**01.02B.** Không; đó là chỉ số trong vocabulary.

## 01.03 Embedding, vị trí và context

**01.03A.** 800.

**01.03B.** Không; cần một bước training riêng để cập nhật tham số.

## 01.04 Pretraining, fine-tuning và RAG

**01.04A.** Không; index và weights là hai trạng thái riêng.

**01.04B.** Nguồn, chunking, query và retrieval trước khi thay generator.

## 02.01 Attention: tự tính Q, K, V

**02.01A.** [0.5,0.5].

**02.01B.** Không; đó là kết quả phép tính trong model.

## 02.02 Causal mask và Transformer block

**02.02A.** Vị trí 1 và 2, không vị trí 3.

**02.02B.** 8.

## 02.03 Huấn luyện một language model cực nhỏ

**02.03A.** [5,1,3].

**02.03B.** Không; chỉ xác nhận việc học trong điều kiện đó.

## 02.04 Sinh token, sampling và bộ nhớ

**02.04A.** [1,0.5,0].

**02.04B.** Không; còn cache, runtime, activations và trạng thái khác.

## 03.01 Gọi model qua HTTP và adapter

**03.01A.** Không; cần kiểm tra envelope, trạng thái hoàn thành, schema và nội dung.

**03.01B.** Không; đó là kiểm tra adapter bằng response do test tạo.

## 03.02 Prompt: nhiệm vụ, dữ liệu và điều kiện từ chối

**03.02A.** Không; vẫn phải kiểm chứng câu mới.

**03.02B.** Để hệ thống có thể không đoán khi thiếu căn cứ và đo được quyết định đó.

## 03.03 Structured output: cú pháp, schema và nghĩa

**03.03A.** Không; cần schema và kiểm tra dữ liệu/nghĩa.

**03.03B.** Không; phải đọc nội dung nguồn có hỗ trợ claim hay không.

## 03.04 Timeout, retry, thời gian và chi phí

**03.04A.** Không; đó là lỗi vận hành, cần được báo riêng.

**03.04B.** 0.0012 đơn vị theo giả định.

## 04.01 Baseline lexical TF-IDF

**04.01A.** 1.

**04.01B.** Không; query cần vào cùng không gian với index.

## 04.02 Cosine, normalization và score

**04.02A.** 0.

**04.02B.** Không; đó là mức tương tự trong biểu diễn/metric đã chọn.

## 04.03 Semantic embedding và cùng không gian

**04.03A.** Không; cần cùng không gian/recipe tương thích.

**04.03B.** Index, phiên bản, normalization, phân bố score/ngưỡng và chất lượng retrieval.

## 04.04 Top-k, hybrid và reranking

**04.04A.** Không; cần cải thiện bước lấy ứng viên/nguồn.

**04.04B.** Không; top-k chỉ là số ứng viên theo xếp hạng.

## 05.01 Ingestion: từ file nguồn tới tài liệu có danh tính

**05.01A.** Có; câu trả lời có thể hiểu sai số tiền/thời gian.

**05.01B.** Không; nó phát hiện/định danh nội dung, không chứng minh tính xác thực.

## 05.02 Chunking và overlap bằng ví dụ nhỏ

**05.02A.** 5 chunk.

**05.02B.** Không; ký tự và token khác đơn vị.

## 05.03 Index, artifact và cập nhật tài liệu

**05.03A.** Không; cần reindex và nạp lại service theo thiết kế.

**05.03B.** Để query dùng cùng vocabulary/IDF và không làm lệch không gian của index.

## 05.04 Vector store và quyền truy cập nằm ở đâu

**05.04A.** Không; vai trò chính là lưu/tìm dữ liệu theo thiết kế.

**05.04B.** Có; nếu không có thể trả dữ liệu sai phạm vi hoặc lỗi thời.

## 06.01 RAG có hai luồng cần đọc riêng

**06.01A.** Không; dùng index đã chuẩn bị/nạp.

**06.01B.** Không; nó trích nguyên chunk theo quy tắc.

## 06.02 Chọn context và giữ đủ điều kiện

**06.02A.** 550, giữ đoạn thứ nhất và thứ ba.

**06.02B.** Không; service chỉ chấp nhận IDs thuộc context đã gửi.

## 06.03 Có nguồn, được nguồn hỗ trợ và biết từ chối

**06.03A.** Không.

**06.03B.** Có; ngưỡng tương tự không đủ kiểm chứng khả năng trả lời.

## 06.04 Tài liệu là dữ liệu, không là quyền ra lệnh

**06.04A.** Không; quyền thực thi phải do ứng dụng kiểm soát.

**06.04B.** Không; cần kiểm chứng rộng và hiểu giới hạn thiết kế.

## 07.01 Bộ câu hỏi chuẩn và dev/test cho RAG

**07.01A.** Bằng dev/protocol phát triển; test sau lựa chọn.

**07.01B.** Không; cần nêu miền, số mẫu và thiên lệch.

## 07.02 Đo retrieval: Recall@k và MRR

**07.02A.** Cả hai bằng 0.5 trong ví dụ.

**07.02B.** Không; phải ghi đơn vị và quy tắc khử trùng.

## 07.03 Đo câu trả lời: đúng, đủ và bám nguồn

**07.03A.** Không.

**07.03B.** Không; overlap không tự xác minh factuality.

## 07.04 Phân tích lỗi rồi cải thiện có bằng chứng

**07.04A.** Có; relevance và answerability/generation khác nhau.

**07.04B.** Kiểm tra/sửa parser trước rồi đo lại.

## 08.01 Project hỏi đáp: các module làm gì

**08.01A.** Không.

**08.01B.** Không; để đúng module lập index và service/retrieval.

## 08.02 Chạy index, hỏi CLI và gọi API

**08.02A.** Không; provider_connectivity đang ghi not_checked.

**08.02B.** Không; thiếu evidence có abstention, timeout là lỗi provider.

## 08.03 Kết nối model và embeddings thật

**08.03A.** Có; retrieval và generator là hai lựa chọn riêng.

**08.03B.** Không.

## 08.04 Tự hoàn thành chặng và bước sang tools/workflow

**08.04A.** Không; cần tự thay ví dụ, giải thích và làm bài.

**08.04B.** Không; ứng dụng phải validate và kiểm tra quyền/điều kiện hành động.
