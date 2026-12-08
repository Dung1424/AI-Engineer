# Bài luyện LLM và RAG

Tự giải trước khi mở [đáp án](WORKBOOK_ANSWERS.md). Hai câu mỗi bài.

## 01.01 Language model học gì, khác ứng dụng chat thế nào

**01.01A.** Câu trôi chảy có chắc đúng sự thật không?

**01.01B.** Ứng dụng chat có chỉ gồm weights không?

## 01.02 Token, ký tự, byte và token ID

**01.02A.** len("á") có luôn là số token LLM dùng không?

**01.02B.** ID 100 có nghĩa gấp đôi ID 50 về ngữ nghĩa không?

## 01.03 Embedding, vị trí và context

**01.03A.** Bảng vocabulary 100, dimension 8 có bao nhiêu phần tử?

**01.03B.** Đưa tài liệu mới vào context có tự cập nhật weights không?

## 01.04 Pretraining, fine-tuning và RAG

**01.04A.** Reindex có nhất thiết cập nhật weights LLM không?

**01.04B.** Retrieval bỏ lỡ đoạn đúng thì nên kiểm tra gì trước?

## 02.01 Attention: tự tính Q, K, V

**02.01A.** Hai attention scores bằng 0 cho trọng số nào?

**02.01B.** Attention weight cao có xác nhận sự thật không?

## 02.02 Causal mask và Transformer block

**02.02A.** Vị trí thứ hai được nhìn vị trí nào trong chuỗi causal ba token?

**02.02B.** 32 chiều chia đều bốn head được bao nhiêu/head?

## 02.03 Huấn luyện một language model cực nhỏ

**02.03A.** Target next-token của input [2,5,1] từ chuỗi [2,5,1,3] là gì?

**02.03B.** Loss giảm trên văn bản lặp có chứng minh chatbot tốt không?

## 02.04 Sinh token, sampling và bộ nhớ

**02.04A.** T=2 biến logits [2,1,0] thế nào?

**02.04B.** Hai GB weights có phải tổng RAM bảo đảm của model không?

## 03.01 Gọi model qua HTTP và adapter

**03.01A.** HTTP 200 có đủ xác nhận JSON nghiệp vụ đúng không?

**03.01B.** Mock pass có nghĩa đã đo LLM thật không?

## 03.02 Prompt: nhiệm vụ, dữ liệu và điều kiện từ chối

**03.02A.** Few-shot có thay bộ đánh giá độc lập không?

**03.02B.** Vì sao cần lối abstain rõ ràng?

## 03.03 Structured output: cú pháp, schema và nghĩa

**03.03A.** JSON đúng có bảo đảm số tiền đúng không?

**03.03B.** Citation nằm trong context có chứng minh mọi claim đúng không?

## 03.04 Timeout, retry, thời gian và chi phí

**03.04A.** Provider timeout có nên báo không có đáp án trong tài liệu không?

**03.04B.** a=b=1 đơn vị/triệu token, input 1000/output 200 có phí minh họa nào?

## 04.01 Baseline lexical TF-IDF

**04.01A.** df=n thì smooth idf theo công thức nêu bằng bao nhiêu?

**04.01B.** Có nên fit vectorizer bằng mỗi query không?

## 04.02 Cosine, normalization và score

**04.02A.** Cosine [1,0] và [0,1] bằng gì?

**04.02B.** Score 0.8 có nghĩa câu trả lời chắc đúng 80% không?

## 04.03 Semantic embedding và cùng không gian

**04.03A.** Cùng dimension có đủ để trộn embeddings hai model không?

**04.03B.** Đổi embedding model cần xem lại gì?

## 04.04 Top-k, hybrid và reranking

**04.04A.** Reranker có lấy được đoạn ngoài candidate set không?

**04.04B.** Top-3 có bảo đảm ba đoạn đều liên quan không?

## 05.01 Ingestion: từ file nguồn tới tài liệu có danh tính

**05.01A.** Parser làm mất đơn vị “mỗi ngày” có thể gây lỗi dù retrieval đúng file không?

**05.01B.** Hash nội dung có chứng minh chính sách là thật không?

## 05.02 Chunking và overlap bằng ví dụ nhỏ

**05.02A.** 350 ký tự, max100, overlap20 tạo bao nhiêu chunk theo ví dụ?

**05.02B.** max_chars=420 có nghĩa chính xác 420 token không?

## 05.03 Index, artifact và cập nhật tài liệu

**05.03A.** Sửa file nguồn có tự đổi index đang được API giữ không?

**05.03B.** Vì sao query không được fit lại TF-IDF?

## 05.04 Vector store và quyền truy cập nằm ở đâu

**05.04A.** Vector database có tự tạo câu trả lời như LLM không?

**05.04B.** Cache câu trả lời có cần xét quyền/phiên bản nguồn không?

## 06.01 RAG có hai luồng cần đọc riêng

**06.01A.** Mỗi query có phải ingest lại toàn bộ tài liệu không?

**06.01B.** Offline_extractive có đang sinh bằng LLM không?

## 06.02 Chọn context và giữ đủ điều kiện

**06.02A.** Greedy budget600 với chi phí [400,300,150] giữ tổng bao nhiêu theo ví dụ?

**06.02B.** ID có trong retrieval nhưng không gửi trong context có được model dẫn tùy ý không?

## 06.03 Có nguồn, được nguồn hỗ trợ và biết từ chối

**06.03A.** Tìm đúng tài liệu có đồng nghĩa có đáp án không?

**06.03B.** Một câu gần miền nhưng không có giá trị cần tìm có thể vượt threshold không?

## 06.04 Tài liệu là dữ liệu, không là quyền ra lệnh

**06.04A.** Lệnh nằm trong chunk có tự trở thành lệnh của ứng dụng không?

**06.04B.** Một test injection pass có chứng nhận an toàn mọi trường hợp không?

## 07.01 Bộ câu hỏi chuẩn và dev/test cho RAG

**07.01A.** Threshold nên chọn bằng dev hay bằng test rồi lấy số đẹp nhất?

**07.01B.** Bộ 15 câu giả lập có đại diện mọi ứng dụng RAG không?

## 07.02 Đo retrieval: Recall@k và MRR

**07.02A.** Relevant {A,C}, rank [B,A,D] có Recall@3 và RR bao nhiêu?

**07.02B.** Có phải document-level và chunk-level metric luôn giống nhau?

## 07.03 Đo câu trả lời: đúng, đủ và bám nguồn

**07.03A.** Citation ID hợp lệ có chứng minh faithfulness không?

**07.03B.** ROUGE cao có bảo đảm mọi con số đúng không?

## 07.04 Phân tích lỗi rồi cải thiện có bằng chứng

**07.04A.** Recall=1 có thể đi cùng abstention kém không?

**07.04B.** Nếu parser mất điều kiện, nên thử sửa parser hay tăng size generator trước?

## 08.01 Project hỏi đáp: các module làm gì

**08.01A.** Indexing có train chat model không?

**08.01B.** Schema HTTP có nên chứa trực tiếp logic fit vectorizer không?

## 08.02 Chạy index, hỏi CLI và gọi API

**08.02A.** Health index_ready có chứng minh Ollama đang hoạt động không?

**08.02B.** Thiếu evidence và provider timeout có cùng trạng thái không?

## 08.03 Kết nối model và embeddings thật

**08.03A.** TF-IDF retrieval + LLM generator thật có hợp lệ không?

**08.03B.** Test adapter giả có thay phép đo model thật không?

## 08.04 Tự hoàn thành chặng và bước sang tools/workflow

**08.04A.** Chạy đáp án pass có tự chứng minh bạn hiểu cả chặng không?

**08.04B.** Tool JSON do model sinh có tự trao quyền thực thi không?
