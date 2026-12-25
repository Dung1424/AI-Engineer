import type { InterviewQuestion } from "./interview-bank";

/** Ngân hàng bổ sung 23 câu phỏng vấn AI Engineer -> đủ 50 câu (10 câu cho mỗi 5 nhóm). */
export const INTERVIEW_BANK_EXTRA: InterviewQuestion[] = [
  // ===== ML & DỮ LIỆU (+4 -> 10 câu) =====
  {
    id: "iv-ml-07",
    category: "ML & Dữ liệu",
    level: "Junior",
    question: "Giải thích sự khác nhau giữa K-Fold Cross-Validation, Stratified K-Fold và Group K-Fold. Khi nào bắt buộc dùng Group K-Fold?",
    interviewerIntent:
      "Kiểm tra khả năng thiết kế chiến lược validation đúng cấu trúc dữ liệu thực tế.",
    answerStructure: [
      "K-Fold chia đều dữ liệu thành K phần; Stratified K-Fold giữ nguyên tỷ lệ các lớp nhãn ở từng fold (bắt buộc cho bài toán phân loại lệch lớp).",
      "Group K-Fold đảm bảo mọi mẫu cùng một nhóm (ví dụ cùng 1 bệnh nhân, cùng 1 khách hàng, cùng 1 cửa hàng) chỉ nằm ở Train HOẶC Validation, không bị xé đôi qua 2 tập.",
      "Nếu cùng 1 khách hàng xuất hiện ở cả Train và Val, model dễ học thuộc đặc điểm riêng của khách hàng đó thay vì tổng quát hóa cho khách mới (Group Leakage).",
    ],
    redFlags: [
      "Dùng K-Fold ngẫu nhiên cho dữ liệu có nhiều ảnh/bản ghi lặp lại từ cùng một thực thể.",
    ],
    followUps: [
      "Nếu dữ liệu vừa có yếu tố thời gian vừa có yếu tố nhóm khách hàng thì bạn chia thế nào?",
    ],
    relatedLinks: [
      { label: "Bài: Cross-Validation", path: "03-machine-learning/06-validation-and-tuning/lessons/02-cross-validation.md" },
      { label: "Bài: Leakage, thời gian và nhóm", path: "03-machine-learning/02-data-and-splitting/lessons/05-leakage-time-and-groups.md" },
    ],
  },
  {
    id: "iv-ml-08",
    category: "ML & Dữ liệu",
    level: "Mid",
    question: "Xử lý dữ liệu bị thiếu (Missing Values) thế nào trong thực tế? Khi nào KHÔNG nên xóa dòng hoặc điền trung bình đơn giản?",
    interviewerIntent:
      "Kiểm tra tư duy phân tích nguyên nhân thiếu dữ liệu (MCAR vs MAR vs MNAR).",
    answerStructure: [
      "Tìm hiểu vì sao thiếu trước khi điền: thiếu ngẫu nhiên hoàn toàn (lỗi cảm biến) khác hẳn thiếu có ý nghĩa (khách không khai thu nhập hoặc chưa từng mua hàng nên `days_since_last_order` trống).",
      "Kỹ thuật thực chiến: dùng `SimpleImputer` (median cho cột lệch, most_frequent/hằng `'MISSING'` cho cột phân loại) fit CHỈ trên tập train, đồng thời tạo thêm cột cờ nhị phân `is_missing` (`add_indicator=True`) để giữ lại tín hiệu thiếu.",
      "Với GBDT (LightGBM/XGBoost/CatBoost), thuật toán tự học nhánh rẽ tối ưu cho giá trị `NaN` — đôi khi giữ nguyên `NaN` lại tốt hơn điền 0 tùy tiện.",
    ],
    redFlags: [
      "Gọi `df.fillna(0)` trên toàn bộ bảng khiến tuổi = 0 hoặc thu nhập = 0 làm méo hoàn toàn phân phối.",
    ],
    followUps: [
      "Tại sao nên dùng Median thay vì Mean khi cột có nhiều outlier?",
    ],
    relatedLinks: [
      { label: "Bài: Missing Values & Encoding", path: "03-machine-learning/02-data-and-splitting/lessons/03-missing-values-and-encoding.md" },
    ],
  },
  {
    id: "iv-ml-09",
    category: "ML & Dữ liệu",
    level: "Mid",
    question: "Độ quan trọng của đặc trưng (Feature Importance) theo cây (MDI/Gini) có nhược điểm gì so với Permutation Importance và SHAP?",
    interviewerIntent:
      "Kiểm tra khả năng giải thích mô hình (Explainability) mà không đọc nhầm biểu đồ.",
    answerStructure: [
      "MDI (Impurity-based importance mặc định trong Random Forest) thường thiên vị các cột số liên tục hoặc cột phân loại có rất nhiều giá trị duy nhất (high cardinality), và chỉ đo trên tập Train (dễ bị nhiễu khi overfit).",
      "Permutation Importance xáo trộn từng cột trên tập Validation rồi đo mức tụt điểm — phản ánh trung thực khả năng tổng quát hóa, nhưng khi 2 cột tương quan rất cao có thể chia nhỏ điểm của nhau.",
      "SHAP (dựa trên lý thuyết trò chơi Shapley) giải thích được cả mức độ toàn cục lẫn từng dự đoán cá nhân (cột nào kéo xác suất tăng hay giảm bao nhiêu).",
    ],
    redFlags: [
      "Thấy cột `customer_id` có Feature Importance cao nhất trong cây nhưng không nhận ra đó là dấu hiệu overfitting/leakage.",
    ],
    followUps: [
      "Nếu 2 đặc trưng tương quan 0.98, Permutation Importance của cả hai sẽ thay đổi ra sao?",
    ],
    relatedLinks: [
      { label: "Bài: Feature Inspection", path: "03-machine-learning/06-validation-and-tuning/lessons/04-feature-inspection.md" },
    ],
  },
  {
    id: "iv-ml-10",
    category: "ML & Dữ liệu",
    level: "Senior",
    question: "Trong bài toán dự báo chuỗi thời gian (Time-Series Forecasting như dự báo tải hệ thống hoặc doanh số), bạn thiết kế đặc trưng (Feature Engineering) và kiểm chứng như thế nào?",
    interviewerIntent:
      "Kiểm tra khả năng áp dụng ML bài bản cho chuỗi thời gian thực tế (khớp Repo 09).",
    answerStructure: [
      "Baseline trước: Naive (giá trị kỳ trước) và Seasonal Naive (giá trị cùng khung giờ tuần trước) — rất nhiều mô hình phức tạp còn thua cả Seasonal Naive nếu không đo kỹ!",
      "Đặc trưng an toàn (chỉ nhìn quá khứ): lag (`t-1`, `t-7`, `t-24`), rolling mean/std có `shift(1)`, đặc trưng lịch (giờ trong ngày, thứ trong tuần, ngày lễ, mã hóa sin/cos tuần hoàn).",
      "Kiểm chứng bằng Walk-Forward / Expanding Window CV qua nhiều mốc thời gian (tránh rò rỉ tương lai) và đo MAE/RMSE/WAPE trên từng chân trời dự báo (horizon).",
    ],
    redFlags: [
      "Tính `rolling_mean` mà quên `.shift(1)` khiến chính giá trị mục tiêu `y_t` bị gộp vào đặc trưng đầu vào.",
    ],
    followUps: [
      "Khi nào nên dự báo trực tiếp (Direct multi-step) vs dự báo đệ quy (Recursive)?",
    ],
    relatedLinks: [
      { label: "Repo 09: Dự báo tải, Bất thường & Drift", path: "projects/09-prediction-anomaly/README.md" },
    ],
  },

  // ===== DEEP LEARNING & CV (+5 -> 10 câu) =====
  {
    id: "iv-dl-06",
    category: "Deep Learning & CV",
    level: "Junior",
    question: "Giải thích Gradient Vanishing và Gradient Exploding. Những kỹ thuật hiện đại nào đã giúp kiểm soát hai hiện tượng này?",
    interviewerIntent:
      "Kiểm tra hiểu biết cốt lõi về quá trình tối ưu mạng sâu.",
    answerStructure: [
      "Khi lan truyền ngược qua nhiều tầng, gradient là tích của nhiều đạo hàm cục bộ: nếu đạo hàm nhỏ hơn 1 (như Sigmoid bão hòa), tích tiến nhanh về 0 (Vanishing → các tầng đầu không học được); nếu lớn hơn 1, tích tăng bùng nổ thành NaN (Exploding).",
      "Giải pháp chống Vanishing: dùng hàm kích hoạt không bão hòa ở miền dương (ReLU/GELU/SiLU), khởi tạo trọng số đúng phương sai (Kaiming/Xavier), chuẩn hóa (BatchNorm/LayerNorm) và Residual Skip Connections.",
      "Giải pháp chống Exploding: Gradient Clipping (`clip_grad_norm_`), Learning Rate Warmup và giảm LR hợp lý.",
    ],
    redFlags: [
      "Chỉ nhớ tên thuật ngữ mà không liên hệ được với phép nhân dây chuyền (Chain Rule).",
    ],
    followUps: [
      "Tại sao ReLU có thể gặp hiện tượng 'Dead ReLU' và GELU/LeakyReLU khắc phục ra sao?",
    ],
    relatedLinks: [
      { label: "Bài: Activation Functions", path: "04-deep-learning/01-neurons-and-networks/lessons/03-activation-functions.md" },
      { label: "Bài: Chain Rule by Hand", path: "04-deep-learning/03-autograd-and-training/lessons/01-chain-rule-by-hand.md" },
    ],
  },
  {
    id: "iv-dl-07",
    category: "Deep Learning & CV",
    level: "Junior",
    question: "Kiến trúc CLIP / OpenCLIP hoạt động như thế nào để cho phép tìm kiếm ảnh bằng văn bản tiếng Việt/Anh mà không cần train lại cho từng nhãn mới (Zero-Shot)?",
    interviewerIntent:
      "Kiểm tra kiến thức Multimodal Embeddings (rất khớp Repo 05 Tìm kiếm văn bản và ảnh).",
    answerStructure: [
      "CLIP huấn luyện song song 2 encoder: Image Encoder (ViT/ResNet) và Text Encoder (Transformer) trên hàng trăm triệu cặp (ảnh, chú thích) bằng Contrastive Loss (InfoNCE).",
      "Mục tiêu là kéo vector ảnh và vector chú thích đúng của nó lại gần nhau (cosine cao) đồng thời đẩy các cặp không khớp trong batch ra xa nhau trong CÙNG một không gian vector chung.",
      "Nhờ không gian chung này, lúc suy luận ta chỉ cần mã hóa câu truy vấn văn bản thành vector và tìm ảnh gần nhất theo Cosine Similarity — không bị giới hạn vào tập nhãn đóng cố định.",
    ],
    redFlags: [
      "Nghĩ rằng CLIP chỉ là bộ OCR đọc chữ xuất hiện trên ảnh.",
    ],
    followUps: [
      "Nếu sản phẩm của bạn là ảnh nội bộ chuyên ngành (linh kiện cơ khí, mã SKU riêng) mà CLIP gốc nhận kém, bạn cải thiện thế nào?",
    ],
    relatedLinks: [
      { label: "Repo 05: Tìm kiếm văn bản và ảnh", path: "projects/05-semantic-search/README.md" },
    ],
  },
  {
    id: "iv-dl-08",
    category: "Deep Learning & CV",
    level: "Mid",
    question: "Tại sao hệ thống kiểm duyệt/tìm kiếm ảnh trùng lặp thường kết hợp Perceptual Hash (dHash / pHash) với mô hình Deep Learning thay vì chạy CNN cho mọi ảnh?",
    interviewerIntent:
      "Kiểm tra tư duy thiết kế pipeline nhiều tầng tối ưu tốc độ và chi phí (khớp Repo 04).",
    answerStructure: [
      "Perceptual Hash (dHash/pHash) nén cấu trúc sáng tối ảnh thành chuỗi 64-bit trong chưa đầy 1ms trên CPU; hai ảnh giống nhau hoặc bị resize/nén nhẹ có khoảng cách Hamming rất nhỏ.",
      "Dùng dHash ở tầng lọc đầu tiên giúp bắt tức thì ảnh trùng lặp/spam đã từng bị chặn (blacklist) mà tốn gần như 0 chi phí GPU, sau đó mới đẩy các ảnh mới qua mô hình Deep Learning (MobileNetV3 / ViT).",
      "Cần lưu ý dHash không hiểu ngữ nghĩa (ảnh bị cắt mạnh hoặc xoay 90° sẽ đổi hash) nên chỉ bổ trợ chứ không thay thế embedding ngữ nghĩa.",
    ],
    redFlags: [
      "Nhầm lẫn MD5/SHA256 (đổi 1 pixel là đổi hoàn toàn hash) với Perceptual Hash.",
    ],
    followUps: [
      "Làm thế nào để phát hiện ảnh mờ (blur), tối hoặc bị hỏng trước khi đưa vào mô hình phân loại?",
    ],
    relatedLinks: [
      { label: "Repo 04: Phân loại và duyệt ảnh", path: "projects/04-image-classification-moderation/README.md" },
    ],
  },
  {
    id: "iv-dl-09",
    category: "Deep Learning & CV",
    level: "Mid",
    question: "Bạn tối ưu tốc độ suy luận (Inference Latency) cho mô hình Vision/NLP từ PyTorch gốc lên gấp 3–5 lần trước khi đưa ra production bằng những kỹ thuật nào?",
    interviewerIntent:
      "Kiểm tra năng lực tối ưu hóa hiệu năng mô hình (ONNX, Quantization, Batching).",
    answerStructure: [
      "1) Xuất sang runtime tối ưu: ONNX Runtime (CPU/GPU) hoặc TensorRT (GPU NVIDIA) giúp gộp tầng (operator fusion) và loại bỏ overhead Python.",
      "2) Lượng tử hóa (Quantization): chuyển FP32 → FP16/BF16 hoặc INT8 (PTQ/QAT) giảm 2–4× bộ nhớ và tăng mạnh throughput, luôn đo lại độ sụt giảm accuracy/mAP trên tập chuẩn.",
      "3) Tối ưu hệ thống: Dynamic Batching (gom nhiều request đồng thời), Resize ảnh đúng kích thước tối thiểu cần thiết, tách luồng decode ảnh/video khỏi luồng inference.",
    ],
    redFlags: [
      "Đề xuất lượng tử hóa INT8 mà không kiểm tra lại sai số/độ chính xác trên tập test.",
    ],
    followUps: [
      "Dynamic Quantization và Static Quantization (cần calibration dataset) khác nhau thế nào?",
    ],
    relatedLinks: [
      { label: "Bài: Serving Models & Resource Limits", path: "07-deployment-and-mlops/03-serving-and-scaling/lessons/02-serving-models-and-resource-limits.md" },
    ],
  },
  {
    id: "iv-dl-10",
    category: "Deep Learning & CV",
    level: "Senior",
    question: "Thiết kế hệ thống phân tích video từ 20 camera RTSP thời gian thực (đếm người/xe, phát hiện xâm nhập vùng cấm, đo tốc độ, phân tích cảm xúc/tuổi). Bạn xử lý kiến trúc ra sao?",
    interviewerIntent:
      "Bài toán System Design Computer Vision thực chiến (khớp trực tiếp Repo 12 Mây Vision).",
    answerStructure: [
      "Tách tầng Ingestion & Decode (FFmpeg / GStreamer giải mã phần cứng NVDEC, drop frame thông minh giữ hàng đợi độ trễ thấp, chỉ lấy đúng FPS cần thiết như 5–10 FPS cho đếm người và 15–25 FPS cho xe tốc độ cao).",
      "Tầng Inference gom batch đa luồng camera (batched YOLO11s/Pose trên GPU qua TensorRT/ONNX), tách riêng tracker state (ByteTrack) và bộ lọc sự kiện (ROI Polygon, Line Crossing, Dwell Time, Cooldown, Homography km/h) theo từng `camera_id`.",
      "Tầng lưu trữ & cảnh báo: chỉ lưu ảnh bằng chứng JPEG + metadata JSON + đoạn clip ngắn quanh sự kiện (không ghi nguyên video 24/7 vào DB), đẩy sự kiện qua Redis/Kafka tới dashboard WebSocket và cảnh báo Telegram/Webhook.",
    ],
    redFlags: [
      "Mở 20 tiến trình Python riêng biệt nạp 20 bản sao model YOLO lên cùng 1 GPU (OOM ngay lập tức).",
      "Đọc khung hình trực tiếp trong endpoint HTTP đồng bộ mà không có ring buffer chống nghẽn.",
    ],
    followUps: [
      "Khi camera đặt ở góc nghiêng làm vật ở xa nhỏ đi, bạn hiệu chuẩn đo tốc độ km/h và đếm người như thế nào?",
    ],
    relatedLinks: [
      { label: "Repo 12: Phân tích Video & Giám sát Khu vực AI", path: "projects/12-video-analytics/README.md" },
    ],
  },

  // ===== LLM & RAG (+3 -> 10 câu) =====
  {
    id: "iv-llm-08",
    category: "LLM & RAG",
    level: "Mid",
    hot: true,
    question: "Giải thích hiện tượng Lost in the Middle và cách bạn thiết kế Prompt + Context Packing cho RAG để khắc phục.",
    interviewerIntent:
      "Kiểm tra kinh nghiệm thực tế khi nhồi nhiều chunk RAG vào cửa sổ ngữ cảnh dài.",
    answerStructure: [
      "Nghiên cứu và thực nghiệm cho thấy LLM chú ý tốt nhất tới thông tin nằm ở ĐẦU và CUỐI context, nhưng dễ bỏ sót chi tiết nằm ở giữa khi context dài.",
      "Cách khắc phục: (1) Không tham lam nhồi quá nhiều chunk — dùng Reranker tinh lọc lấy Top 3–6 chunk thực sự sát câu hỏi; (2) Đặt chunk có điểm liên quan cao nhất ở đầu/cuối thay vì chôn giữa; (3) Làm sạch văn bản thừa, loại chunk trùng lặp và đặt câu hỏi người dùng kèm chỉ dẫn trích dẫn rõ ở cuối prompt.",
    ],
    redFlags: [
      "Nghĩ rằng model có context window 128k–1M token nghĩa là cứ nhét hết tài liệu vào thì không cần RAG hay Reranker nữa (tốn tiền cực lớn, chậm TTFT và giảm độ chính xác).",
    ],
    followUps: [
      "Context Window 1M token có làm RAG lỗi thời không? Hãy phân tích đánh đổi về chi phí, độ trễ và phân quyền.",
    ],
    relatedLinks: [
      { label: "Bài: Context Packing & Evidence", path: "05-llm-and-rag/06-rag-and-grounding/lessons/02-context-packing-and-evidence.md" },
    ],
  },
  {
    id: "iv-llm-09",
    category: "LLM & RAG",
    level: "Junior",
    question: "Khi chọn Embedding Model cho tài liệu tiếng Việt, bạn đánh giá và so sánh các ứng viên dựa trên những tiêu chí nào?",
    interviewerIntent:
      "Kiểm tra xem ứng viên có biết chọn model đúng ngôn ngữ và tự benchmark trên dữ liệu của mình không.",
    answerStructure: [
      "Hỗ trợ đa ngôn ngữ / tiếng Việt tốt (ví dụ họ BGE-M3, E5-Multilingual, hoặc Embedding API có benchmark tiếng Việt tốt — tránh dùng model thuần tiếng Anh như `all-MiniLM-L6-v2` cho kho tiếng Việt).",
      "Khớp độ dài tối đa của chunk (max sequence length 512 vs 8192 token), kích thước chiều vector (384/768/1024 ảnh hưởng RAM & tốc độ), và hỗ trợ Matryoshka/Hybrid (dense + sparse).",
      "Quan trọng nhất: không chỉ nhìn bảng xếp hạng MTEB chung, mà chạy benchmark Recall@5 và MRR trên 50–100 câu hỏi thật của chính miền dữ liệu công ty.",
    ],
    redFlags: [
      "Chọn model theo cảm tính hoặc dùng 1 model embedding lúc index và vô tình đổi sang model khác lúc query.",
    ],
    followUps: [
      "Tại sao họ model E5 yêu cầu thêm tiền tố `query: ` và `passage: ` vào đầu văn bản?",
    ],
    relatedLinks: [
      { label: "Bài: Semantic Model & Vector Space", path: "05-llm-and-rag/04-embeddings-and-search/lessons/03-semantic-model-and-vector-space.md" },
    ],
  },
  {
    id: "iv-llm-10",
    category: "LLM & RAG",
    level: "Senior",
    question: "Phân biệt Semantic Cache và Exact Cache cho ứng dụng LLM. Rủi ro lớn nhất của Semantic Cache là gì và phòng tránh ra sao?",
    interviewerIntent:
      "Kiểm tra tư duy kỹ sư cẩn trọng — mọi tối ưu đều có mặt trái cần kiểm soát.",
    answerStructure: [
      "Exact Cache băm chính xác cặp `(prompt_version, normalized_query, user_scope)` → độ chính xác 100%, an toàn cho câu FAQ lặp.",
      "Semantic Cache nhúng câu hỏi thành vector và trả câu trả lời cũ nếu độ tương đồng vượt ngưỡng rất cao (ví dụ cosine ≥ 0.96) → tăng tỷ lệ hit cho các cách hỏi đồng nghĩa.",
      "Rủi ro lớn nhất của Semantic Cache: (1) Hai câu rất giống nhau nhưng khác mã đơn/số tiền/thời gian ('Đơn ORD-901' vs 'Đơn ORD-902') bị trả nhầm câu trả lời; (2) Rò rỉ dữ liệu giữa 2 user khác quyền! Cách chặn: CHỈ bật Semantic Cache cho tri thức công khai chung, gắn khóa `tenant_id`/`acl_role` và `index_version`, và loại trừ câu chứa thực thể cá nhân/mã đơn.",
    ],
    redFlags: [
      "Đề xuất bật Semantic Cache toàn cục cho cả chatbot tra cứu đơn hàng cá nhân.",
    ],
    followUps: [
      "Làm thế nào để xóa cache tự động (cache invalidation) ngay khi một tài liệu chính sách vừa được cập nhật?",
    ],
    relatedLinks: [
      { label: "Bài: Cloud Deploy & Cost Control", path: "07-deployment-and-mlops/03-serving-and-scaling/lessons/03-cloud-deploy-and-cost-control.md" },
    ],
  },

  // ===== AI AGENTS & VOICE (+6 -> 10 câu) =====
  {
    id: "iv-ag-05",
    category: "AI Agents & Voice",
    level: "Mid",
    hot: true,
    question: "Quản lý bộ nhớ hội thoại (Conversation Memory) cho Chatbot/Agent khi cuộc trò chuyện kéo dài 50–100 lượt như thế nào để vừa nhớ ngữ cảnh vừa không vỡ Context Window?",
    interviewerIntent:
      "Kiểm tra kỹ thuật thiết kế bộ nhớ nhiều tầng (Short-term, Summary, Structured State, Long-term).",
    answerStructure: [
      "Tách rõ 3 tầng: (1) Sliding Window giữ nguyên 6–10 lượt gần nhất; (2) Rolling Summary tóm tắt các lượt cũ thành đoạn ngắn súc tích; (3) Structured DialogState (JSON lưu chắc các slot quan trọng: tên khách, mã đơn đã xác nhận, ý định hiện tại, yêu cầu đã chốt) không bao giờ bị nén mất.",
      "Với bộ nhớ dài hạn qua nhiều ngày (Cross-session memory): trích xuất các fact quan trọng lưu vào DB/Vector Store gắn `user_id` và có cơ chế cho người dùng xem/xóa.",
      "Khi bắt đầu cuộc gọi/phiên mới, tách sạch `session_id` để không lẫn lịch sử phiên cũ.",
    ],
    redFlags: [
      "Gửi nguyên mảng lịch sử 100 tin nhắn thô lên API cho mỗi lượt chat mới (vừa đắt tiền, vừa chậm, vừa chạm giới hạn token).",
    ],
    followUps: [
      "Làm sao tránh việc bước tóm tắt (Rolling Summary) làm sai lệch con số hoặc mã đơn hàng quan trọng?",
    ],
    relatedLinks: [
      { label: "Bài: State vs Messages", path: "06-tools-and-workflows/03-workflow-and-state/lessons/02-state-versus-messages.md" },
      { label: "Repo 01: Chatbot chăm sóc khách hàng", path: "projects/01-customer-support-chatbot/README.md" },
    ],
  },
  {
    id: "iv-ag-06",
    category: "AI Agents & Voice",
    level: "Mid",
    question: "Khi Agent có danh sách tới 40–50 tool khác nhau, đưa hết 50 schema vào System Prompt gây vấn đề gì và bạn tối ưu ra sao?",
    interviewerIntent:
      "Kiểm tra kinh nghiệm thực tế khi mở rộng hệ thống Tool Calling.",
    answerStructure: [
      "Vấn đề: tốn hàng nghìn token cố định mỗi lượt gọi, giảm độ chính xác chọn tool (LLM dễ nhầm các tool tên/mô tả na ná nhau) và tăng rủi ro gọi nhầm công cụ không thuộc bước hiện tại.",
      "Giải pháp: (1) Dynamic Tool Routing / Tool Retrieval — chỉ nạp 5–8 tool liên quan nhất với ý định hiện tại; (2) State-scoped Allowlist — mỗi trạng thái của State Graph chỉ mở đúng nhóm tool hợp lệ; (3) Gom nhóm các tool mảnh nhỏ thành các tool cấp nghiệp vụ rõ ràng, mô tả sắc nét với ví dụ tham số.",
    ],
    redFlags: [
      "Nhét nguyên 100 endpoint Swagger/OpenAPI thô vào danh sách tools của LLM.",
    ],
    followUps: [
      "Khi nào nên tách thành Multi-Agent (Router → Specialized Sub-agents) thay vì một Agent đơn?",
    ],
    relatedLinks: [
      { label: "Bài: Input Schemas", path: "06-tools-and-workflows/02-contracts-and-permissions/lessons/01-input-schemas.md" },
      { label: "Bài: Allowlists & Trusted Context", path: "06-tools-and-workflows/02-contracts-and-permissions/lessons/03-allowlists-and-trusted-context.md" },
    ],
  },
  {
    id: "iv-ag-07",
    category: "AI Agents & Voice",
    level: "Junior",
    question: "Xử lý lỗi trong vòng lặp Tool Calling như thế nào khi LLM sinh sai tham số JSON hoặc gọi vào một ID không tồn tại?",
    interviewerIntent:
      "Kiểm tra tư duy thiết kế phản hồi lỗi thân thiện cho cả LLM (self-correction) lẫn người dùng.",
    answerStructure: [
      "Phân loại lỗi: lỗi xác thực tham số / không tìm thấy dữ liệu (`400/404`) có thể trả về thông báo lỗi ngắn gọn, có cấu trúc (`{error: 'order_not_found', hint: 'Hãy hỏi lại khách mã đơn dạng ORD-xxx'}`) để LLM tự sửa hoặc hỏi lại người dùng.",
      "Lỗi hạ tầng tạm thời (`429/503/timeout`) được xử lý ở tầng tool executor bằng retry + backoff giới hạn chứ không đổ rác stack trace vào LLM.",
      "Luôn đếm `consecutive_errors` và `max_steps` để tự động dừng và chuyển sang phương án dự phòng / gặp nhân viên thật nếu lỗi lặp lại.",
    ],
    redFlags: [
      "Trả nguyên Python Traceback chứa đường dẫn file nội bộ và câu SQL vào prompt của LLM hoặc ra giao diện khách hàng.",
    ],
    followUps: [
      "Làm sao phân biệt lỗi 'Retryable' và 'Non-retryable' trong một workflow tự động?",
    ],
    relatedLinks: [
      { label: "Bài: Classify Failures", path: "06-tools-and-workflows/04-errors-and-recovery/lessons/01-classify-failures.md" },
      { label: "Bài: Resume & Stop Conditions", path: "06-tools-and-workflows/04-errors-and-recovery/lessons/04-resume-and-stop-conditions.md" },
    ],
  },
  {
    id: "iv-ag-08",
    category: "AI Agents & Voice",
    level: "Mid",
    question: "Trong bài toán Xử lý cuộc gọi & QA tổng đài (Whisper ASR + LLM đánh giá chất lượng), những khó khăn đặc thù của tiếng nói thực tế là gì?",
    interviewerIntent:
      "Kiểm tra kinh nghiệm xử lý dữ liệu âm thanh thật (khớp Repo 07).",
    answerStructure: [
      "Thách thức ASR: nhiễu nền, giọng vùng miền, nói chồng lời (overlapping speech), thuật ngữ riêng/mã sản phẩm dễ bị Whisper phiên âm sai, và cần tách người nói (Speaker Diarization: Tổng đài viên vs Khách hàng).",
      "Kiến trúc đáng tin cậy: lưu timestamp từng đoạn thoại (`start_sec`, `end_sec`) để người kiểm duyệt bấm vào câu nhận xét là nghe lại đúng giây đó trên thanh audio; chuẩn hóa phiên âm có versioning để nhân viên hiệu chỉnh được; chấm tiêu chí QA (chào hỏi, xác minh, thái độ, giải quyết vấn đề) kèm trích dẫn câu nói cụ thể làm bằng chứng.",
    ],
    redFlags: [
      "Đưa cả file audio 20 phút vào một lệnh gọi đồng bộ không tách chunk/background job và không gắn timestamp dẫn nguồn.",
    ],
    followUps: [
      "Bạn đo độ chính xác của mô hình Speech-to-Text bằng chỉ số gì? (WER — Word Error Rate / CER).",
    ],
    relatedLinks: [
      { label: "Repo 07: Xử lý cuộc gọi & QA tổng đài", path: "projects/07-call-processing/README.md" },
    ],
  },
  {
    id: "iv-ag-09",
    category: "AI Agents & Voice",
    level: "Senior",
    question: "Hệ thống Multi-Agent (nhiều Agent phối hợp) nghe rất hấp dẫn nhưng hay gặp thất bại nào trong production? Khi nào mới thực sự nên dùng Multi-Agent?",
    interviewerIntent:
      "Đánh giá bản lĩnh kiến trúc sư Senior — không chạy theo buzzword mà hiểu rõ chi phí phối hợp.",
    answerStructure: [
      "Thất bại phổ biến: độ trễ cộng dồn (nhiều lượt LLM tuần tự), mất ngữ cảnh khi bàn giao giữa các agent ('tam sao thất bản'), vòng lặp chuyền bóng qua lại không hội tụ, chi phí token tăng gấp 3–5× và cực khó debug.",
      "Chỉ nên dùng Multi-Agent khi: (1) Các nhánh công việc độc lập có thể chạy SONG SONG (ví dụ 1 nhánh tra cứu pháp lý, 1 nhánh kiểm tra kho đơn, rồi tổng hợp); (2) Cần tách ranh giới quyền hạn/bảo mật nghiêm ngặt giữa các vai trò; hoặc (3) Mỗi nhánh cần model/prompt chuyên biệt hoàn toàn khác nhau.",
      "Ưu tiên kiến trúc Supervisor có state rõ ràng (deterministic orchestrator) thay vì cho các agent chat tự do không kiểm soát.",
    ],
    redFlags: [
      "Dùng 5 agent nói chuyện vòng tròn chỉ để làm một việc đơn giản mà 1 Workflow + 2 hàm Python giải quyết gọn trong 500ms.",
    ],
    followUps: [
      "Bạn áp dụng nguyên tắc gì khi truyền ngữ cảnh bàn giao (handoff payload) từ Agent A sang Agent B?",
    ],
    relatedLinks: [
      { label: "Bài: Graph & Transitions", path: "06-tools-and-workflows/03-workflow-and-state/lessons/01-graph-and-transitions.md" },
      { label: "Bài: Budgets & Final Verification", path: "06-tools-and-workflows/06-bounded-agents/lessons/02-budgets-and-final-verification.md" },
    ],
  },
  {
    id: "iv-ag-10",
    category: "AI Agents & Voice",
    level: "Mid",
    question: "Một AI Agent hỗ trợ tổng đài giọng nói cần tích hợp vào số điện thoại thật (PSTN / Tổng đài doanh nghiệp). Kiến trúc kết nối gồm những lớp nào?",
    interviewerIntent:
      "Kiểm tra kiến thức tích hợp viễn thông thực tế (SIP Trunking + WebRTC Voice Agent).",
    answerStructure: [
      "Khách hàng gọi số hotline thật (1900 / 024 / 028) → nhà mạng viễn thông (VNPT/Viettel/FPT/Twilio) định tuyến qua SIP Trunk vào cầu nối SIP Bridge (ví dụ LiveKit SIP Server).",
      "SIP Bridge chuyển luồng thoại RTP/SIP sang phòng WebRTC nội bộ nơi Voice AI Agent (VAD + Streaming STT + LLM + Tool Calling + Streaming TTS) đang trực sẵn.",
      "Cần bổ sung cơ chế Warm/Cold Transfer (SIP REFER) để khi khách yêu cầu gặp quản lý hoặc AI không chắc chắn, cuộc gọi được chuyển mượt sang máy nhánh nhân viên thật kèm bản tóm tắt hội thoại trên màn hình CRM.",
    ],
    redFlags: [
      "Tưởng rằng trình duyệt web tự nhận được cuộc gọi từ mạng di động mà không qua SIP Trunk / Telephony Gateway.",
    ],
    followUps: [
      "Âm thanh qua mạng điện thoại (8 kHz G.711) khác âm thanh micro web (16–48 kHz) ảnh hưởng gì đến độ chính xác của STT và VAD?",
    ],
    relatedLinks: [
      { label: "Repo 11: Tổng đài AI đàm thoại 2 chiều (Mây Voice)", path: "projects/11-voice-agent/README.md" },
    ],
  },

  // ===== MLOPS & SYSTEM DESIGN (+5 -> 10 câu) =====
  {
    id: "iv-ops-06",
    category: "MLOps & System Design",
    level: "Junior",
    question: "Giải thích CI/CD cho dự án AI Engineer. Một GitHub Actions pipeline cơ bản cho dự án Python AI + Frontend nên gồm những bước nào?",
    interviewerIntent:
      "Kiểm tra nền tảng kỹ thuật phần mềm chuyên nghiệp của kỹ sư AI.",
    answerStructure: [
      "CI (Continuous Integration): tự động chạy trên mỗi Pull Request gồm: cài dependency từ lockfile có cache → Lint & Format (`ruff`) → Type-check (`mypy`/`tsc`) → Unit & Integration test (`pytest`, mock API ngoài) → Build Docker / Frontend để đảm bảo không vỡ build.",
      "AI-specific Gate: chạy bộ Eval nhỏ trên golden dataset trước khi merge nhánh chính để phát hiện hồi quy chất lượng prompt/model.",
      "CD (Continuous Deployment): tag phiên bản bất biến (git SHA), đẩy image lên Registry, triển khai staging → smoke test `/health` & `/ready` → phát hành production theo chiến lược Canary/Rolling.",
    ],
    redFlags: [
      "Đưa API key thật trực tiếp vào file `.github/workflows/ci.yml` thay vì GitHub Secrets.",
    ],
    followUps: [
      "Làm thế nào để giữ thời gian chạy CI nhanh dưới 3 phút dù dự án dùng PyTorch hoặc nhiều thư viện nặng?",
    ],
    relatedLinks: [
      { label: "Bài: CI Pipeline for AI", path: "07-deployment-and-mlops/02-ci-cd-and-testing/lessons/01-ci-pipeline-for-ai.md" },
    ],
  },
  {
    id: "iv-ops-07",
    category: "MLOps & System Design",
    level: "Mid",
    question: "Khi nào bạn nên gọi Commercial LLM API (OpenAI/Gemini/Claude/Cloudflare) và khi nào nên tự host Open-Weights LLM (vLLM / SGLang trên GPU)?",
    interviewerIntent:
      "Đánh giá tư duy cân bằng giữa chi phí, bảo mật dữ liệu, độ trễ và năng lực đội ngũ.",
    answerStructure: [
      "Chọn API thương mại khi: cần tốc độ ra sản phẩm nhanh (MVP/PMF), traffic biến động lớn (lúc thấp gần như không tốn tiền), cần model đầu bảng suy luận phức tạp và đội ngũ chưa có kỹ sư hạ tầng GPU chuyên sâu.",
      "Chọn tự host (vLLM/SGLang với Qwen/Llama/Mistral) khi: yêu cầu tuân thủ dữ liệu cực nghiêm ngặt (ngân hàng, y tế, on-premise không được đẩy dữ liệu ra ngoài), lưu lượng ổn định cực lớn đủ lấp đầy công suất GPU để rẻ hơn giá token, hoặc cần fine-tune sâu/kiểm soát phiên bản model cố định không bị nhà cung cấp tự đổi hành vi.",
      "Chiến lược thực tế: thiết kế một lớp LLM Gateway/Adapter mỏng để dễ dàng định tuyến (routing) và hoán đổi giữa API và self-host khi quy mô thay đổi.",
    ],
    redFlags: [
      "Quyết định tự mua/thuê cụm H100 ngay từ tuần đầu tiên khi chưa có người dùng thật.",
    ],
    followUps: [
      "vLLM sử dụng kỹ thuật PagedAttention và Continuous Batching giúp tăng throughput gấp nhiều lần bằng cách nào?",
    ],
    relatedLinks: [
      { label: "Bài: Cloud Deploy & Cost Control", path: "07-deployment-and-mlops/03-serving-and-scaling/lessons/03-cloud-deploy-and-cost-control.md" },
      { label: "Cẩm nang: Cách hệ thống AI hoạt động", path: "docs/AI_OPERATING_MODELS.md" },
    ],
  },
  {
    id: "iv-ops-08",
    category: "MLOps & System Design",
    level: "Mid",
    question: "Thiết kế cơ chế Bảo mật & Quyền riêng tư dữ liệu (PII / Compliance) cho ứng dụng LLM doanh nghiệp.",
    interviewerIntent:
      "Kiểm tra nhận thức an toàn dữ liệu — yếu tố sống còn để doanh nghiệp duyệt đưa AI lên production.",
    answerStructure: [
      "Tầng đầu vào (Input Guardrail): phát hiện và che/ẩn danh PII nhạy cảm (số CCCD, số thẻ ngân hàng, mật khẩu) trước khi gửi ra API ngoài hoặc ghi vào log.",
      "Tầng truy xuất & công cụ: cưỡng chế RBAC/ABAC từ Trusted Context (không dùng prompt thay quyền), kiểm soát allowlist tool và phân tách dữ liệu giữa các tenant (multi-tenant isolation).",
      "Tầng nhà cung cấp & lưu trữ: ký cam kết Zero Data Retention (không dùng dữ liệu khách hàng để train lại model), mã hóa dữ liệu in-transit (TLS) và at-rest, xoay vòng API key định kỳ qua Secret Manager.",
    ],
    redFlags: [
      "Ghi toàn bộ prompt chứa số điện thoại, địa chỉ, thông tin thanh toán của khách ra file log plain-text.",
    ],
    followUps: [
      "Nếu lỡ commit một API key lên Git public, bạn phải xử lý theo đúng thứ tự nào? (Thu hồi/rotate key NGAY lập tức trước, rồi mới dọn lịch sử Git).",
    ],
    relatedLinks: [
      { label: "Bài: Secrets & Reproducibility", path: "07-deployment-and-mlops/01-packaging-and-docker/lessons/02-secrets-and-reproducibility.md" },
    ],
  },
  {
    id: "iv-ops-09",
    category: "MLOps & System Design",
    level: "Senior",
    question: "Làm thế nào để chạy A/B Testing hoặc đánh giá tác động kinh doanh thực sự khi ra mắt phiên bản AI mới (Chatbot/Recommender/Model dự đoán)?",
    interviewerIntent:
      "Kiểm tra khả năng kết nối chỉ số kỹ thuật (F1, Recall@5) với giá trị kinh doanh thật.",
    answerStructure: [
      "Offline Eval (Recall, F1, Faithfulness) chỉ là điều kiện cần; Online A/B Test đo tác động thật lên KPI kinh doanh (tỷ lệ giải quyết không cần chuyển nhân viên, CSAT, conversion rate, doanh thu ròng).",
      "Thiết kế chặt: chia traffic ngẫu nhiên nhất quán theo `user_id` (để 1 người không bị nhảy qua lại giữa bản A và B), tính cỡ mẫu tối thiểu (power analysis) tránh dừng thí nghiệm quá sớm (peeking bias), và đặt Guardrail Metrics (độ trễ P95, tỷ lệ lỗi, tỷ lệ khiếu nại — chạm ngưỡng là tự động dừng).",
      "Kiểm tra SRM (Sample Ratio Mismatch) để đảm bảo bộ chia traffic không bị lỗi kỹ thuật.",
    ],
    redFlags: [
      "Chỉ nhìn điểm F1 tăng 1% trên tập test offline rồi khẳng định chắc chắn doanh thu sẽ tăng.",
    ],
    followUps: [
      "Trong hệ thống gợi ý hoặc chatbot có hiệu ứng mới lạ (Novelty Effect), bạn nên chạy A/B test tối thiểu bao lâu?",
    ],
    relatedLinks: [
      { label: "Bài: Logging, Metrics & Alerts", path: "07-deployment-and-mlops/04-observability-and-portfolio/lessons/01-logging-metrics-and-alerts.md" },
    ],
  },
  {
    id: "iv-ops-10",
    category: "MLOps & System Design",
    level: "Senior",
    question: "Hệ thống AI Backend của bạn có một tác vụ nặng (phân tích video 5 phút hoặc trích xuất 50 trang PDF). Bạn thiết kế kiến trúc Async Job Queue ra sao để không bị HTTP Timeout?",
    interviewerIntent:
      "Kiểm tra nền tảng thiết kế backend bất đồng bộ thực tế (khớp Repo 03, 07, 12).",
    answerStructure: [
      "Endpoint POST nhận file (lưu sang Object Storage như S3/MinIO thay vì nhồi vào DB), tạo bản ghi Job trạng thái `queued` kèm `job_id` và trả ngay HTTP `202 Accepted` trong < 100ms.",
      "Đẩy `job_id` vào hàng đợi (Redis/Celery/RQ/SQS); các Worker chuyên dụng (tách riêng khỏi Web API server) rút việc, cập nhật tiến độ `%` và trạng thái (`running` → `completed` / `failed`), có timeout, retry với backoff và Dead-Letter Queue cho job lỗi liên tiếp.",
      "Frontend theo dõi tiến độ qua Polling (`GET /jobs/{id}`) hoặc SSE/WebSocket; kèm Idempotency-Key chống nộp trùng khi người dùng bấm đúp nút.",
    ],
    redFlags: [
      "Để request HTTP POST treo 3 phút chờ xử lý xong cả video rồi mới trả response (gãy ngay tại Nginx/Cloudflare timeout 60s).",
    ],
    followUps: [
      "Nếu Worker bị chết đột ngột (OOMKilled) ngay lúc đang xử lý dở Job ở trạng thái `running`, hệ thống làm sao phát hiện và chạy lại (visibility timeout / heartbeat)?",
    ],
    relatedLinks: [
      { label: "Repo 12: Phân tích Video (Async Job Pipeline)", path: "projects/12-video-analytics/README.md" },
      { label: "Bài: API & Recovery", path: "06-tools-and-workflows/08-report-project-and-api/lessons/03-api-and-recovery.md" },
    ],
  },
];
