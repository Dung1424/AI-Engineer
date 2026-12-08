# Tiến độ LLM và RAG

Chỉ đánh dấu khi tự làm và giải thích được; chạy đáp án không thay bài của bạn.

- [ ] 01.01 Language model học gì, khác ứng dụng chat thế nào: Tách được model, dự đoán token và hệ thống bao quanh.

- [ ] 01.02 Token, ký tự, byte và token ID: Không nhầm các đơn vị và biết phải dùng đúng tokenizer.

- [ ] 01.03 Embedding, vị trí và context: Theo được ID→vector và tách context khỏi trạng thái đã học.

- [ ] 01.04 Pretraining, fine-tuning và RAG: Chọn đúng lớp cần can thiệp: nguồn, truy xuất, prompt hay training.

- [ ] 02.01 Attention: tự tính Q, K, V: Tính được scores, scale, softmax và tổng có trọng số.

- [ ] 02.02 Causal mask và Transformer block: Giải thích được mask và vai trò từng thành phần chính của block.

- [ ] 02.03 Huấn luyện một language model cực nhỏ: Theo được shifted targets, logits và loop của tiny causal LM.

- [ ] 02.04 Sinh token, sampling và bộ nhớ: Tách sampling khỏi factuality, ước lượng tài nguyên có giả định.

- [ ] 03.01 Gọi model qua HTTP và adapter: Theo được ranh giới provider/adapter/service.

- [ ] 03.02 Prompt: nhiệm vụ, dữ liệu và điều kiện từ chối: Viết được prompt có nhiệm vụ, evidence, schema và giới hạn.

- [ ] 03.03 Structured output: cú pháp, schema và nghĩa: Phân biệt syntax/schema/semantics và kiểm tra draft trước khi dùng.

- [ ] 03.04 Timeout, retry, thời gian và chi phí: Phân loại lỗi và báo latency/cost theo đúng đơn vị/chế độ.

- [ ] 04.01 Baseline lexical TF-IDF: Dùng TF-IDF làm mốc so và nêu đúng giới hạn lexical.

- [ ] 04.02 Cosine, normalization và score: Tính được cosine và không nhầm similarity với confidence.

- [ ] 04.03 Semantic embedding và cùng không gian: Giữ cùng model/recipe cho document và query.

- [ ] 04.04 Top-k, hybrid và reranking: Đặt top-k/filter/rerank vào đúng tầng và nêu giới hạn core.

- [ ] 05.01 Ingestion: từ file nguồn tới tài liệu có danh tính: Giữ danh tính/nguồn/phiên bản và kiểm tra chất lượng text sau đọc.

- [ ] 05.02 Chunking và overlap bằng ví dụ nhỏ: Tự tính offset/overlap và nêu được lỗi do cắt đoạn.

- [ ] 05.03 Index, artifact và cập nhật tài liệu: Truy được nguồn→artifact→service và cập nhật có phiên bản.

- [ ] 05.04 Vector store và quyền truy cập nằm ở đâu: Phân biệt embedder/store/generator và đặt quyền trước context.

- [ ] 06.01 RAG có hai luồng cần đọc riêng: Vẽ được hai luồng và phân biệt mode thực thi.

- [ ] 06.02 Chọn context và giữ đủ điều kiện: Phân biệt hits/context và quản lý budget theo đơn vị rõ.

- [ ] 06.03 Có nguồn, được nguồn hỗ trợ và biết từ chối: Tách relevance, support và answerability khi đánh giá.

- [ ] 06.04 Tài liệu là dữ liệu, không là quyền ra lệnh: Giữ ranh giới nguồn tham khảo với chỉ dẫn/quyền thực thi.

- [ ] 07.01 Bộ câu hỏi chuẩn và dev/test cho RAG: Định nghĩa gold theo từng tầng và giữ vai trò dev/test.

- [ ] 07.02 Đo retrieval: Recall@k và MRR: Tự tính recall/MRR và đọc đúng mẫu số/đơn vị.

- [ ] 07.03 Đo câu trả lời: đúng, đủ và bám nguồn: Dùng metric theo đúng câu hỏi và nhận ra proxy/giới hạn judge.

- [ ] 07.04 Phân tích lỗi rồi cải thiện có bằng chứng: Phân loại lỗi theo luồng và thiết kế phép so có kiểm chứng.

- [ ] 08.01 Project hỏi đáp: các module làm gì: Truy được hai luồng qua các module và giữ rõ trạng thái.

- [ ] 08.02 Chạy index, hỏi CLI và gọi API: Chạy đúng thứ tự và đọc đúng lỗi/mode của API.

- [ ] 08.03 Kết nối model và embeddings thật: Kết nối đúng hai vai trò và phân biệt hợp đồng với chất lượng thực tế.

- [ ] 08.04 Tự hoàn thành chặng và bước sang tools/workflow: Tự vận hành/giải thích được phạm vi đã làm và nền cần mang sang chặng 6.
