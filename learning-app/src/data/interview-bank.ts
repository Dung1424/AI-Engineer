import { INTERVIEW_BANK_EXTRA } from "./interview-bank-extra";

export type InterviewCategory =
  | "ML & Dữ liệu"
  | "Deep Learning & CV"
  | "LLM & RAG"
  | "AI Agents & Voice"
  | "MLOps & System Design";

export type InterviewLevel = "Junior" | "Mid" | "Senior";

export interface InterviewQuestion {
  id: string;
  category: InterviewCategory;
  level: InterviewLevel;
  hot?: boolean;
  question: string;
  interviewerIntent: string;
  answerStructure: string[];
  redFlags: string[];
  followUps: string[];
  relatedLinks: { label: string; path: string }[];
}

export const INTERVIEW_CATEGORIES: ("all" | InterviewCategory)[] = [
  "all",
  "ML & Dữ liệu",
  "Deep Learning & CV",
  "LLM & RAG",
  "AI Agents & Voice",
  "MLOps & System Design",
];

const INTERVIEW_BANK_CORE: InterviewQuestion[] = [
  // ===== ML & DỮ LIỆU =====
  {
    id: "iv-ml-01",
    category: "ML & Dữ liệu",
    level: "Junior",
    hot: true,
    question: "Data Leakage là gì? Kể 3 tình huống gây leakage rất dễ mắc trong thực tế và cách phòng tránh triệt để.",
    interviewerIntent:
      "Kiểm tra xem bạn đã từng làm dữ liệu thật chưa hay mới chỉ chạy tutorial trên dữ liệu sạch.",
    answerStructure: [
      "Định nghĩa ngắn gọn: thông tin từ tập validation/test hoặc tương lai vô tình lọt vào bước huấn luyện/tiền xử lý khiến điểm offline cao ảo nhưng lên production tụt thảm.",
      "3 tình huống kinh điển: (1) Fit `StandardScaler`/`Imputer`/TF-IDF trên toàn bộ dataset trước khi split; (2) Target leakage — dùng cột chỉ có SAU khi sự kiện xảy ra (ví dụ `ngay_huy_don` để đoán đơn có hủy không); (3) Trộn ngẫu nhiên dữ liệu chuỗi thời gian hoặc cùng 1 `user_id` xuất hiện ở cả train lẫn test.",
      "Cách chặn: chia dữ liệu trước (theo time/group split), đóng gói mọi bước tiền xử lý trong `sklearn.pipeline.Pipeline` và chỉ gọi `.fit()` trên tập train.",
    ],
    redFlags: [
      "Chỉ nói chung chung 'dữ liệu bị trùng' mà không phân biệt preprocessing leakage vs target leakage vs temporal leakage.",
      "Đề xuất dùng `train_test_split(..., shuffle=True)` cho dữ liệu giao dịch theo thời gian.",
    ],
    followUps: [
      "Nếu dùng K-Fold Cross Validation thì bước chuẩn hóa và chọn đặc trưng phải đặt ở đâu?",
      "Làm sao phát hiện target leakage khi một model đạt AUC = 0.999 bất thường?",
    ],
    relatedLinks: [
      { label: "Bài: Leakage, thời gian và nhóm", path: "03-machine-learning/02-data-and-splitting/lessons/05-leakage-time-and-groups.md" },
      { label: "Repo 09: Dự báo & Bất thường", path: "projects/09-prediction-anomaly/README.md" },
    ],
  },
  {
    id: "iv-ml-02",
    category: "ML & Dữ liệu",
    level: "Junior",
    hot: true,
    question: "Khi dữ liệu mất cân bằng nặng (ví dụ 99% bình thường, 1% gian lận), bạn chọn metric nào và xử lý ra sao?",
    interviewerIntent:
      "Đánh giá tư duy gắn metric với chi phí kinh doanh thay vì chạy theo Accuracy.",
    answerStructure: [
      "Giải thích vì sao Accuracy vô nghĩa (dummy model đã đạt 99%) và vì sao PR-AUC nhạy hơn ROC-AUC khi lớp dương rất hiếm (ROC-AUC bị pha loãng bởi lượng True Negative khổng lồ).",
      "Chọn metric theo chi phí sai số: Precision (chi phí báo nhầm) vs Recall (chi phí bỏ sót) → chọn ngưỡng threshold tối ưu theo bài toán (F-beta hoặc chi phí kỳ vọng).",
      "Kỹ thuật xử lý: dùng `class_weight='balanced'`, giữ nguyên phân phối thật trên tập val/test (chỉ resample/SMOTE nếu cần trong từng fold train), và calibrate xác suất đầu ra.",
    ],
    redFlags: [
      "Dùng SMOTE trên toàn bộ dataset trước khi chia train/test (gây leakage nặng!).",
      "Chỉ nêu F1 mà không hỏi chi phí False Positive và False Negative bên nào đắt hơn.",
    ],
    followUps: [
      "Khi nào PR-AUC giảm mạnh dù ROC-AUC vẫn 0.95?",
      "Bạn sẽ tinh chỉnh threshold trên tập val hay tập test?",
    ],
    relatedLinks: [
      { label: "Bài: Dữ liệu lệch & Baseline", path: "03-machine-learning/04-classification/lessons/03-imbalance-and-baselines.md" },
      { label: "Bài: Ngưỡng & Xếp hạng", path: "03-machine-learning/04-classification/lessons/04-thresholds-and-ranking.md" },
    ],
  },
  {
    id: "iv-ml-03",
    category: "ML & Dữ liệu",
    level: "Junior",
    question: "Phân biệt Bias–Variance (Underfitting vs Overfitting) và cách bạn chẩn đoán từ đường cong học (learning curve).",
    interviewerIntent:
      "Kiểm tra khả năng đọc chỉ số train/val để chọn đúng hành động cải thiện model thay vì thử bừa.",
    answerStructure: [
      "High Bias (Underfit): cả Train lẫn Val đều kém → model quá đơn giản hoặc thiếu đặc trưng tín hiệu → thêm feature tốt, tăng độ phức tạp model, giảm regularization.",
      "High Variance (Overfit): Train rất cao nhưng Val thấp (gap lớn) → model học thuộc nhiễu → thêm dữ liệu, tăng regularization (L2/weight decay/dropout/min_samples_leaf), giảm độ sâu hoặc dùng ensemble bagging.",
      "Luôn kiểm tra chất lượng nhãn và noise sàn (Bayes error) trước khi ép model phức tạp hơn.",
    ],
    redFlags: [
      "Thấy Val thấp là đề xuất ngay 'thu thêm dữ liệu' ngay cả khi Train cũng đang rất thấp (Underfit).",
    ],
    followUps: [
      "L1 (Lasso) và L2 (Ridge) khác nhau thế nào về tác động lên trọng số?",
      "Vì sao Gradient Boosting dễ overfit hơn Random Forest nếu tăng số cây quá lớn?",
    ],
    relatedLinks: [
      { label: "Bài: Underfit & Overfit", path: "03-machine-learning/06-validation-and-tuning/lessons/01-underfit-and-overfit.md" },
      { label: "Bài: Regularization", path: "03-machine-learning/03-regression/lessons/04-regularization.md" },
    ],
  },
  {
    id: "iv-ml-04",
    category: "ML & Dữ liệu",
    level: "Mid",
    question: "Khi nào nên chọn Gradient Boosted Trees (XGBoost/LightGBM) thay vì Deep Learning cho dữ liệu bảng (tabular data)?",
    interviewerIntent:
      "Kiểm tra tính thực dụng — kỹ sư giỏi không đem mạng neural cồng kềnh vào mọi bài toán.",
    answerStructure: [
      "Với dữ liệu bảng cỡ nhỏ đến trung bình, có cột rời rạc/thiếu giá trị/lệch thang đo và tương tác phi tuyến kiểu ngưỡng, GBDT (LightGBM/XGBoost/CatBoost) thường thắng về độ chính xác, tốc độ train, ít tốn GPU và dễ giải thích (SHAP).",
      "Deep Learning vượt trội khi dữ liệu là phi cấu trúc (ảnh, văn bản, âm thanh, video), đa phương thức (multimodal), hoặc bài toán gợi ý cực lớn cần học embedding liên tục.",
      "Luôn bắt đầu từ baseline đơn giản (Logistic/Linear → LightGBM) rồi mới cân nhắc kiến trúc nặng hơn.",
    ],
    redFlags: [
      "Mặc định nói Deep Learning lúc nào cũng chính xác hơn ML cổ điển.",
    ],
    followUps: [
      "Làm thế nào để giải thích kết quả dự đoán của LightGBM cho bộ phận nghiệp vụ?",
      "Tree-based model có cần chuẩn hóa `StandardScaler` không? Tại sao?",
    ],
    relatedLinks: [
      { label: "Bài: Gradient Boosting", path: "03-machine-learning/05-model-families/lessons/03-gradient-boosting.md" },
      { label: "Cẩm nang: Bản đồ mô hình AI", path: "docs/AI_MODELS_GUIDE.md" },
    ],
  },
  {
    id: "iv-ml-05",
    category: "ML & Dữ liệu",
    level: "Mid",
    question: "Hệ thống gợi ý (Recommendation) gặp vấn đề Cold-Start cho người dùng mới và sản phẩm mới. Bạn giải quyết thế nào?",
    interviewerIntent:
      "Kiểm tra khả năng kết hợp tín hiệu nội dung (content-based), phổ biến (popularity) và cộng tác (collaborative).",
    answerStructure: [
      "User Cold-Start (chưa có lịch sử tương tác): dùng Popularity theo ngữ cảnh/khu vực, hỏi nhanh sở thích lúc onboarding, rồi cập nhật theo tín hiệu phiên đầu tiên (session-based).",
      "Item Cold-Start (sản phẩm mới chưa ai click): dùng Content-Based / Embedding từ tiêu đề, mô tả, ảnh sản phẩm để tìm láng giềng gần nhất và dành một phần traffic khám phá (exploration / epsilon-greedy).",
      "Kiến trúc 2 tầng thực tế: Candidate Generation (truy hồi nhanh vài trăm ứng viên từ nhiều nguồn) → Ranking & Re-ranking (tối ưu đa dạng hóa + giải thích lý do gợi ý).",
    ],
    redFlags: [
      "Chỉ nhắc Matrix Factorization / Collaborative Filtering thuần mà không có giải pháp cho item 0 tương tác.",
    ],
    followUps: [
      "Bạn đo chất lượng hệ thống gợi ý offline bằng metric nào (NDCG@k, Recall@k) và online bằng chỉ số gì?",
    ],
    relatedLinks: [
      { label: "Repo 06: Hệ thống gợi ý có giải thích", path: "projects/06-recommendation-system/README.md" },
    ],
  },

  // ===== DEEP LEARNING & CV =====
  {
    id: "iv-dl-01",
    category: "Deep Learning & CV",
    level: "Junior",
    hot: true,
    question: "Giải thích sự khác nhau giữa `model.train()`, `model.eval()`, `torch.no_grad()` và `torch.inference_mode()` trong PyTorch.",
    interviewerIntent:
      "Câu hỏi sàng lọc kinh điển để biết ứng viên có thực sự viết và triển khai code PyTorch chưa.",
    answerStructure: [
      "`model.train()` vs `model.eval()` điều khiển trạng thái các tầng có hành vi khác nhau lúc train/test: Dropout (tắt khi eval) và BatchNorm (dùng running mean/var thay vì thống kê của batch hiện tại).",
      "`torch.no_grad()` tắt ghi đồ thị tính toán Autograd giúp tiết kiệm bộ nhớ activation và tăng tốc.",
      "`torch.inference_mode()` còn mạnh hơn `no_grad()` (tắt thêm version tracking của tensor), là lựa chọn ưu tiên cho production serving.",
    ],
    redFlags: [
      "Nhầm tưởng gọi `model.eval()` là đã tự động tắt tính gradient.",
    ],
    followUps: [
      "Nếu quên `model.eval()` khi chạy API với `batch_size = 1`, BatchNorm sẽ gặp lỗi gì?",
    ],
    relatedLinks: [
      { label: "Bài: Train, Eval & Inference", path: "04-deep-learning/04-validation-and-debugging/lessons/01-train-eval-and-inference.md" },
    ],
  },
  {
    id: "iv-dl-02",
    category: "Deep Learning & CV",
    level: "Junior",
    question: "Batch Normalization và Layer Normalization khác nhau ở điểm nào? Vì sao Transformer chuộng LayerNorm/RMSNorm hơn BatchNorm?",
    interviewerIntent:
      "Kiểm tra hiểu biết nền tảng về kiến trúc mạng hiện đại (CNN vs Transformer).",
    answerStructure: [
      "BatchNorm chuẩn hóa theo chiều batch (qua nhiều mẫu cho cùng 1 kênh) → phụ thuộc kích thước batch và cần lưu running stats.",
      "LayerNorm (và RMSNorm) chuẩn hóa trên các đặc trưng của TỪNG mẫu/token độc lập → không phụ thuộc batch size, hành xử giống hệt nhau giữa train và inference.",
      "Trong NLP/LLM, độ dài chuỗi thay đổi liên tục và batch size khi inference thường nhỏ (thậm chí = 1), nên LayerNorm/RMSNorm ổn định hơn nhiều.",
    ],
    redFlags: [
      "Không phân biệt trục (dimension) mà hai phép chuẩn hóa tính mean/variance.",
    ],
    followUps: [
      "Pre-Norm và Post-Norm trong Transformer ảnh hưởng thế nào đến độ ổn định lúc train mạng rất sâu?",
    ],
    relatedLinks: [
      { label: "Bài: Causal Mask & Transformer", path: "05-llm-and-rag/02-transformer-and-generation/lessons/02-causal-mask-and-transformer.md" },
    ],
  },
  {
    id: "iv-dl-03",
    category: "Deep Learning & CV",
    level: "Mid",
    hot: true,
    question: "Trong bài toán Computer Vision (Object Detection + Tracking như YOLO + ByteTrack), giải thích IoU, NMS và cách xử lý khi hai người/xe đi cắt ngang nhau.",
    interviewerIntent:
      "Đánh giá năng lực làm Computer Vision thực tế (rất khớp với Repo 12 Mây Vision).",
    answerStructure: [
      "IoU (Intersection over Union) đo mức chồng lấn giữa 2 bounding box. NMS (Non-Maximum Suppression) loại bỏ các box trùng lặp cùng chỉ vào 1 đối tượng bằng cách giữ box có confidence cao nhất và xóa các box có IoU vượt ngưỡng.",
      "Tracking (ByteTrack): kết hợp bộ lọc Kalman dự đoán vị trí khung kế tiếp + ghép cặp Hungarian theo IoU. Điểm hay của ByteTrack là tận dụng cả các detection điểm thấp ở vòng ghép thứ 2 để giữ ID khi vật thể bị che khuất một phần.",
      "Giảm lỗi thực tế: tăng FPS lấy mẫu, tinh chỉnh `track_buffer`, kết hợp Dwell Time + Cooldown cho cảnh báo vùng cấm (ROI) và lọc góc/vạch đếm 2 chiều.",
    ],
    redFlags: [
      "Nhầm lẫn giữa Detection (từng khung hình rời rạc) và Tracking (duy trì ID xuyên suốt thời gian).",
    ],
    followUps: [
      "Làm sao ước lượng tốc độ thực (km/h) từ camera cố định? (Gợi ý: Homography biến đổi phối cảnh 2D sang mặt phẳng mét thực).",
      "Khi camera chuyển sang luồng RTSP sống 24/7, bạn xử lý nghẽn khung hình (frame drop) thế nào?",
    ],
    relatedLinks: [
      { label: "Repo 12: Phân tích Video AI (Mây Vision)", path: "projects/12-video-analytics/README.md" },
      { label: "Repo 04: Phân loại & duyệt ảnh", path: "projects/04-image-classification-moderation/README.md" },
    ],
  },
  {
    id: "iv-dl-04",
    category: "Deep Learning & CV",
    level: "Mid",
    question: "Khi Fine-tune mô hình lớn (LLM hoặc Vision backbone), LoRA hoạt động thế nào và khi nào nên dùng LoRA thay vì Full Fine-Tuning?",
    interviewerIntent:
      "Kiểm tra kiến thức Parameter-Efficient Fine-Tuning (PEFT) trong thực tiễn tiết kiệm VRAM.",
    answerStructure: [
      "LoRA đóng băng trọng số gốc W₀ và chèn thêm hai ma trận hạng thấp A · B (r ≪ d) song song vào các lớp chiếu (như Q, K, V, O). Chỉ cập nhật A, B nên số tham số cần train giảm hàng chục đến hàng trăm lần.",
      "Ưu điểm: tiết kiệm mạnh VRAM (đặc biệt trạng thái optimizer của AdamW), giảm nguy cơ quên kiến thức cũ (catastrophic forgetting), dễ hoán đổi nhiều adapter cho nhiều khách hàng trên cùng 1 base model, và có thể gộp W = W₀ + A·B lúc inference mà không tăng độ trễ.",
      "Full Fine-Tuning chỉ cần khi dữ liệu miền chuyên sâu rất lớn và khác xa phân phối pretrain.",
    ],
    redFlags: [
      "Nói LoRA làm tăng độ trễ inference gấp đôi (thực tế sau khi merge trọng số thì độ trễ gần như không đổi).",
    ],
    followUps: [
      "QLoRA khác LoRA ở điểm nào? Chọn rank `r` và `alpha` ra sao?",
    ],
    relatedLinks: [
      { label: "Bài: Fine-tuning & Unfreezing", path: "04-deep-learning/06-transfer-learning/lessons/04-fine-tuning-and-unfreezing.md" },
      { label: "Cẩm nang: Bản đồ mô hình AI", path: "docs/AI_MODELS_GUIDE.md" },
    ],
  },

  // ===== LLM & RAG =====
  {
    id: "iv-llm-01",
    category: "LLM & RAG",
    level: "Junior",
    hot: true,
    question: "So sánh Prompt Engineering, RAG và Fine-tuning. Khi khách hàng yêu cầu 'train lại ChatGPT bằng tài liệu công ty', bạn tư vấn thế nào?",
    interviewerIntent:
      "Câu hỏi số 1 trong hầu hết buổi phỏng vấn AI Engineer hiện nay — kiểm tra tư duy kiến trúc trước khi code.",
    answerStructure: [
      "Prompt Engineering: nhanh nhất, rẻ nhất, thử trước để định hình vai trò, định dạng JSON và few-shot ví dụ.",
      "RAG: dành cho tri thức nội bộ hay thay đổi, cần trích dẫn nguồn đối chiếu, kiểm soát phân quyền theo phòng ban và cập nhật trong vài giây mà không cần train lại.",
      "Fine-tuning: dùng để dạy phong cách trả lời, tuân thủ cấu trúc phức tạp, thuật ngữ chuyên ngành hoặc nén hành vi của model lớn sang model nhỏ/rẻ hơn — KHÔNG dùng để nhồi tài liệu biến động hàng ngày.",
      "Tư vấn khách hàng: bắt đầu bằng RAG + eval đo chất lượng; chỉ cân nhắc fine-tune sau khi đã có dữ liệu log thực tế và xác định rõ điểm yếu mà prompt/RAG không giải quyết được.",
    ],
    redFlags: [
      "Đồng ý ngay việc fine-tune LLM bằng 50 file PDF tài liệu chính sách.",
    ],
    followUps: [
      "Có trường hợp nào kết hợp cả RAG lẫn Fine-tuning cùng lúc không?",
    ],
    relatedLinks: [
      { label: "Bài: Pretraining, Fine-tuning & RAG", path: "05-llm-and-rag/01-language-model-basics/lessons/04-pretraining-fine-tuning-and-rag.md" },
      { label: "Repo 02: Hỏi đáp tài liệu có nguồn", path: "projects/02-document-rag/README.md" },
    ],
  },
  {
    id: "iv-llm-02",
    category: "LLM & RAG",
    level: "Mid",
    hot: true,
    question: "Hệ thống RAG của bạn đang trả lời sai hoặc bịa thông tin. Quy trình từng bước bạn debug và tối ưu nó là gì?",
    interviewerIntent:
      "Kiểm tra phương pháp luận kỹ thuật: có biết tách lỗi Retrieval vs Generation và đo bằng số liệu không.",
    answerStructure: [
      "Bước 1 — Lập tập kiểm thử chuẩn (Golden Dataset 50–100 câu gồm cả câu trả lời được và câu ngoài phạm vi phải từ chối).",
      "Bước 2 — Tách lỗi Retrieval trước: đo `Recall@k` và `MRR`. Nếu đoạn chứa đáp án không lọt Top-k → sửa Ingestion (PDF/bảng biểu lỗi), chiến lược Chunking (semantic/heading-aware + overlap), thêm Hybrid Search (BM25 + Dense + RRF) và Cross-Encoder Reranker, hoặc Query Rewrite.",
      "Bước 3 — Nếu Retrieval tốt mà câu trả lời vẫn sai → sửa tầng Generation: giảm nhiễu context (lấy ít chunk chất lượng cao thay vì nhồi 20 chunk), hạ temperature, ép trích dẫn `[chunk_id]`, và đặt ngưỡng Abstention.",
    ],
    redFlags: [
      "Lao vào đổi model LLM đắt hơn hoặc sửa câu chữ prompt mò mẫm mà chưa từng kiểm tra xem Retriever có tìm đúng đoạn văn hay không.",
    ],
    followUps: [
      "Hiện tượng 'Lost in the Middle' ảnh hưởng gì đến cách bạn sắp xếp các chunk trong prompt?",
      "Làm sao đánh giá Faithfulness tự động (LLM-as-a-Judge) mà không bị thiên lệch?",
    ],
    relatedLinks: [
      { label: "Bài: Error Analysis & Thực nghiệm RAG", path: "05-llm-and-rag/07-evaluation-and-improvement/lessons/04-error-analysis-and-experiments.md" },
      { label: "Bài: Retrieval Recall & MRR", path: "05-llm-and-rag/07-evaluation-and-improvement/lessons/02-retrieval-recall-and-mrr.md" },
    ],
  },
  {
    id: "iv-llm-03",
    category: "LLM & RAG",
    level: "Mid",
    hot: true,
    question: "Giải thích cách hoạt động của Self-Attention và vì sao độ dài context tăng gấp đôi lại làm chi phí tính toán và KV Cache tăng mạnh?",
    interviewerIntent:
      "Kiểm tra nền tảng Transformer — hiểu bản chất thay vì chỉ gọi API.",
    answerStructure: [
      "Mỗi token chiếu thành 3 vector Query (Q), Key (K), Value (V). Điểm tương đồng tính bằng softmax(QKᵀ / √d_k) · V. Chia √d_k để tránh tích vô hướng quá lớn làm bão hòa Softmax.",
      "Mỗi token so sánh với mọi token trước nó nên độ phức tạp Attention là O(n²) theo độ dài chuỗi n (tăng gấp đôi n → tăng 4 lần phép tính Attention).",
      "Khi sinh token (decoding), hệ thống lưu lại các ma trận K, V của các token trước vào KV Cache để không phải tính lại; KV Cache tăng tuyến tính theo `(số tầng × độ dài context × batch size)`, trở thành nút thắt VRAM chính khi phục vụ nhiều người dùng đồng thời.",
    ],
    redFlags: [
      "Không giải thích được vai trò của √d_k hoặc nhầm lẫn giữa Prefill (tính song song prompt) và Decode (sinh tuần tự từng token).",
    ],
    followUps: [
      "Grouped-Query Attention (GQA) và PagedAttention (vLLM) giúp tối ưu KV Cache ra sao?",
    ],
    relatedLinks: [
      { label: "Bài: Attention tính tay", path: "05-llm-and-rag/02-transformer-and-generation/lessons/01-attention-by-hand.md" },
      { label: "Bài: Decoding & KV Cache", path: "05-llm-and-rag/02-transformer-and-generation/lessons/04-decoding-and-memory.md" },
    ],
  },
  {
    id: "iv-llm-04",
    category: "LLM & RAG",
    level: "Mid",
    question: "Chiến lược Chunking nào hiệu quả nhất cho tài liệu PDF có bảng biểu, hóa đơn hoặc văn bản pháp lý?",
    interviewerIntent:
      "Kiểm tra kinh nghiệm xử lý dữ liệu bẩn thực tế (tài liệu doanh nghiệp hiếm khi là text phẳng).",
    answerStructure: [
      "Fixed-size chunking đơn giản dễ cắt nát bảng biểu và làm mất tiêu đề mục cha.",
      "Với văn bản cấu trúc (Markdown/HTML/Pháp lý): dùng Structure-aware / Recursive chunking theo chương–điều–mục, đồng thời chèn tiêu đề cha (breadcrumb header) vào đầu mỗi chunk để giữ ngữ cảnh.",
      "Với PDF có bảng/hóa đơn: dùng layout-aware parser (giữ nguyên bảng dạng Markdown/HTML), hoặc kỹ thuật Parent-Document / Contextual Retrieval (index chunk nhỏ để tìm chính xác, nhưng trả đoạn cha đầy đủ cho LLM đọc).",
    ],
    redFlags: [
      "Trả lời cứng nhắc 'cứ cắt 500 ký tự' cho mọi loại tài liệu.",
    ],
    followUps: [
      "Nếu tài liệu gốc được sửa đổi một đoạn, bạn cập nhật Vector DB thế nào để không để lại chunk cũ lỗi thời (stale chunks)?",
    ],
    relatedLinks: [
      { label: "Bài: Chunks & Overlap", path: "05-llm-and-rag/05-documents-and-indexing/lessons/02-chunks-and-overlap.md" },
      { label: "Repo 03: Đọc hóa đơn & hợp đồng", path: "projects/03-document-extraction/README.md" },
    ],
  },
  {
    id: "iv-llm-05",
    category: "LLM & RAG",
    level: "Junior",
    question: "Giải thích `Temperature`, `Top-p` (Nucleus Sampling) và cách đảm bảo LLM luôn trả về JSON hợp lệ để hệ thống backend parse không lỗi.",
    interviewerIntent:
      "Kiểm tra kỹ năng điều khiển hành vi LLM và xây contract ổn định cho ứng dụng thật.",
    answerStructure: [
      "Temperature chia logits trước Softmax: thấp (0–0.2) làm phân phối nhọn → ổn định, ít sáng tạo (hợp tra cứu, trích xuất); cao (>0.8) làm phân phối phẳng → đa dạng hơn nhưng dễ lạc đề.",
      "Top-p chỉ lấy mẫu trong tập nhỏ nhất các token có tổng xác suất đạt p (ví dụ 0.9), cắt đuôi các token xác suất quá thấp.",
      "Ép JSON đáng tin cậy: dùng Structured Outputs / JSON Schema (constrained decoding) từ provider, validate lại bằng Pydantic ở backend, và có fallback/retry kèm thông báo lỗi schema cụ thể nếu parse hỏng.",
    ],
    redFlags: [
      "Chỉ viết 'Hãy trả về JSON nhé' trong prompt và gọi thẳng `json.loads()` không validate hay xử lý lỗi.",
    ],
    followUps: [
      "Tại sao ngay cả khi `temperature = 0`, kết quả API LLM đôi khi vẫn không giống hệt 100% giữa hai lần gọi?",
    ],
    relatedLinks: [
      { label: "Bài: JSON Schema & Citations", path: "05-llm-and-rag/03-model-calls-and-prompts/lessons/03-json-schema-and-citations.md" },
    ],
  },

  // ===== AI AGENTS & VOICE =====
  {
    id: "iv-ag-01",
    category: "AI Agents & Voice",
    level: "Mid",
    hot: true,
    question: "Thiết kế một AI Agent có quyền tra cứu đơn hàng và tạo yêu cầu hoàn tiền. Bạn làm gì để đảm bảo an toàn, không hoàn tiền nhầm và chống Prompt Injection?",
    interviewerIntent:
      "Kiểm tra khả năng xây Agent chạy được trong doanh nghiệp (phân biệt bản demo đồ chơi với hệ thống có kiểm soát).",
    answerStructure: [
      "Tách quyền đọc vs ghi: tra cứu đơn có thể chạy tự động, nhưng tạo hoàn tiền (tác động tiền bạc) phải dừng lại ở bước Human-in-the-Loop (duyệt tay trên đúng bản nháp đã khóa) hoặc kiểm tra quy tắc nghiệp vụ bằng code thuần (không để LLM tự tính tiền hay tự duyệt chính sách).",
      "Bảo mật Tool: kiểm tra Allowlist theo bước, validate Pydantic schema chặt, tiêm `user_id`/`role` từ Trusted Context (không nhận từ LLM), và coi nội dung khiếu nại/tài liệu là untrusted data.",
      "Chống trùng & truy vết: bắt buộc `Idempotency-Key` cho thao tác tạo phiếu, kiểm tra `expected_version` chống ghi đè, giới hạn `max_steps` và ghi audit log mọi bước.",
    ],
    redFlags: [
      "Tin tưởng vào câu nhắc trong System Prompt như lớp bảo mật duy nhất.",
      "Để LLM tự cộng trừ số tiền hoàn trả thay vì tính bằng code Python/SQL với số thập phân chính xác.",
    ],
    followUps: [
      "Nếu một tool ngoài (cổng thanh toán) trả về timeout 504 sau 15 giây, Agent nên xử lý thế nào?",
    ],
    relatedLinks: [
      { label: "Repo 10: AI Agent điều phối công việc có duyệt", path: "projects/10-task-agent/README.md" },
      { label: "Bài: Allowlists & Trusted Context", path: "06-tools-and-workflows/02-contracts-and-permissions/lessons/03-allowlists-and-trusted-context.md" },
    ],
  },
  {
    id: "iv-ag-02",
    category: "AI Agents & Voice",
    level: "Mid",
    question: "Sự khác nhau giữa Workflow (State Graph như LangGraph) và ReAct Agent tự do? Khi nào dùng cái nào?",
    interviewerIntent:
      "Xem ứng viên có bị cuốn theo trào lưu 'cái gì cũng cho thành Agent tự chủ' hay biết chọn kiến trúc tối ưu độ tin cậy.",
    answerStructure: [
      "Workflow / State Graph: luồng đi và điều kiện chuyển trạng thái do kỹ sư kiểm soát rõ ràng, có checkpoint lưu state để tạm dừng/khôi phục, dễ test từng nút, độ trễ và chi phí dễ dự đoán.",
      "ReAct Agent tự do: LLM tự lặp Thought → Action → Observation cho tới khi xong — linh hoạt với bài toán mở chưa biết trước số bước, nhưng dễ lặp vô hạn, tốn token và khó đảm bảo tuân thủ quy trình chặt.",
      "Thực tế hay kết hợp: khung ngoài là State Graph (có trạng thái, điểm duyệt, giới hạn bước), bên trong một nút cụ thể mới cho LLM chọn tool trong allowlist hẹp.",
    ],
    redFlags: [
      "Cho rằng dùng framework phức tạp (nhiều agent nói chuyện với nhau) lúc nào cũng tốt hơn một workflow rõ ràng.",
    ],
    followUps: [
      "Làm thế nào để đánh giá (evaluate) một Agent có gọi đúng tool và đúng thứ tự hay không?",
    ],
    relatedLinks: [
      { label: "Bài: Workflow vs Agent", path: "06-tools-and-workflows/01-tools-and-workflows/lessons/03-workflow-versus-agent.md" },
      { label: "Bài: Đánh giá một Agent", path: "06-tools-and-workflows/07-tracing-and-evaluation/lessons/04-evaluate-an-agent.md" },
    ],
  },
  {
    id: "iv-ag-03",
    category: "AI Agents & Voice",
    level: "Senior",
    hot: true,
    question: "Thiết kế Tổng đài AI đàm thoại thời gian thực (Voice Agent) có độ trễ dưới 1 giây và hỗ trợ ngắt lời (Barge-in). Những nút thắt lớn nhất là gì?",
    interviewerIntent:
      "Đánh giá năng lực kiến trúc hệ thống AI thời gian thực (streaming audio, WebRTC, state management — rất khớp Repo 11 Mây Voice).",
    answerStructure: [
      "Kiến trúc truyền tải: dùng WebRTC (như LiveKit) thay cho HTTP REST từng lượt để giảm độ trễ mạng và truyền âm thanh song công (full-duplex).",
      "Chuỗi Streaming: Audio mic → Server VAD (Silero VAD) phát hiện bắt đầu/kết thúc câu → Streaming STT (Deepgram/Whisper) → Streaming LLM từng token → tách câu ngắn theo dấu câu gửi ngay sang Streaming TTS để giảm Voice-to-Voice latency.",
      "Barge-in & State: ngay khi VAD phát hiện người dùng nói xen vào lúc AI đang phát loa, lập tức hủy stream TTS/LLM hiện tại, xóa hàng đợi audio ở client và chỉ giữ phần AI đã thực sự nói xong vào lịch sử hội thoại.",
      "Chuẩn hóa văn bản nói (Text Normalization): chuyển `anh/chị`, số tiền `1.200.000đ`, mã đơn `ORD-901` thành văn nói tự nhiên trước khi đưa vào TTS.",
    ],
    redFlags: [
      "Dùng REST API gửi file WAV rồi chờ LLM sinh xong toàn bộ câu mới gọi TTS (độ trễ dễ lên 4–7 giây, không thể ngắt lời).",
    ],
    followUps: [
      "Làm sao tránh mic máy tính thu ngược tiếng loa của chính AI gây kích hoạt Barge-in giả? (AEC — Acoustic Echo Cancellation).",
    ],
    relatedLinks: [
      { label: "Repo 11: Tổng đài AI đàm thoại 2 chiều (Mây Voice)", path: "projects/11-voice-agent/README.md" },
      { label: "Repo 07: Xử lý cuộc gọi & QA tổng đài", path: "projects/07-call-processing/README.md" },
    ],
  },
  {
    id: "iv-ag-04",
    category: "AI Agents & Voice",
    level: "Junior",
    question: "MCP (Model Context Protocol) là gì và khác gì so với Function Calling thông thường?",
    interviewerIntent:
      "Kiểm tra khả năng cập nhật chuẩn công nghệ AI mới mà không hiểu sai bản chất.",
    answerStructure: [
      "Function Calling là cơ chế giao tiếp giữa ứng dụng của bạn và LLM API để model sinh JSON đề xuất gọi hàm.",
      "MCP là giao thức chuẩn mở ở lớp kết nối giữa ứng dụng AI (Host/Client) và các dịch vụ/dữ liệu bên ngoài (MCP Server), chuẩn hóa cách khám phá và gọi Tools, đọc Resources, dùng Prompts.",
      "Lợi ích: thay vì viết M × N đoạn code tích hợp riêng cho từng app AI và từng dịch vụ (Slack, GitHub, DB), chỉ cần viết 1 MCP Server dùng chung; tuy nhiên mọi kiểm soát phân quyền và an toàn vẫn phải xử lý nghiêm ngặt ở phía server.",
    ],
    redFlags: [
      "Nhầm MCP là một mô hình AI hoặc nghĩ dùng MCP là tự động có khả năng suy luận Agent.",
    ],
    followUps: [
      "Nếu một MCP Server bên thứ ba trả về nội dung độc hại chứa prompt injection, ứng dụng host phòng thủ thế nào?",
    ],
    relatedLinks: [
      { label: "Bài: Frameworks & MCP", path: "06-tools-and-workflows/06-bounded-agents/lessons/04-frameworks-and-mcp.md" },
    ],
  },

  // ===== MLOPS & SYSTEM DESIGN =====
  {
    id: "iv-ops-01",
    category: "MLOps & System Design",
    level: "Mid",
    hot: true,
    question: "Đưa một dịch vụ FastAPI + AI Model (hoặc RAG) ra production: bạn đóng gói Docker, cấu hình worker và kiểm soát bộ nhớ như thế nào?",
    interviewerIntent:
      "Kiểm tra kinh nghiệm vận hành thực tế thay vì chỉ chạy `uvicorn --reload` trên laptop.",
    answerStructure: [
      "Docker: dùng Multi-stage build, base image slim, ghim version dependency, thêm `.dockerignore`, chạy dưới user non-root, và không bao giờ nhúng `.env`/secret vào image.",
      "Serving & Concurrency: tách rõ tác vụ I/O-bound (`async def` gọi LLM API, streaming SSE) và CPU/GPU-bound (chạy inference trong threadpool/worker chuyên dụng để không block event loop).",
      "Tính ngân sách RAM/VRAM: mỗi Uvicorn worker là 1 process riêng nạp 1 bản sao model → tính `(model_ram + overhead) × workers < 80% RAM container` để tránh OOMKilled, kết hợp Readiness/Liveness probe (`/health`, `/ready`).",
    ],
    redFlags: [
      "Để `uvicorn --workers 8` khi mỗi bản sao model PyTorch đã tốn 2 GB RAM trên máy 8 GB.",
      "Gọi hàm đồng bộ nặng (blocking inference) trực tiếp trong `async def` endpoint làm treo toàn bộ server.",
    ],
    followUps: [
      "Liveness probe và Readiness probe khác nhau gì khi model nặng cần 20 giây mới nạp xong?",
    ],
    relatedLinks: [
      { label: "Bài: Multi-stage Docker", path: "07-deployment-and-mlops/01-packaging-and-docker/lessons/01-multistage-docker.md" },
      { label: "Bài: FastAPI Workers & Streaming", path: "07-deployment-and-mlops/03-serving-and-scaling/lessons/01-fastapi-workers-and-streaming.md" },
      { label: "Bài: Resource Limits & OOM", path: "07-deployment-and-mlops/03-serving-and-scaling/lessons/02-serving-models-and-resource-limits.md" },
    ],
  },
  {
    id: "iv-ops-02",
    category: "MLOps & System Design",
    level: "Mid",
    hot: true,
    question: "Bạn xây dựng hệ thống giám sát (Monitoring & Observability) cho ứng dụng AI trên production như thế nào? Cần theo dõi những chỉ số nào?",
    interviewerIntent:
      "Hệ thống AI có thể trả HTTP 200 OK nhưng vẫn... nói nhảm hoặc suy giảm độ chính xác âm thầm.",
    answerStructure: [
      "Nhóm hạ tầng & hiệu năng: RPS, tỷ lệ lỗi 4xx/5xx, Latency P50/P95/P99, TTFT (Time to First Token cho LLM), RAM/VRAM/GPU utilization.",
      "Nhóm chi phí & vận hành AI: token đầu vào/đầu ra theo từng tính năng, tỷ lệ cache hit, số bước trung bình của Agent, tỷ lệ fallback/retry.",
      "Nhóm chất lượng & Drift: Data Drift (PSI/KS-test trên đặc trưng đầu vào), tỷ lệ Abstention (bỗng tăng vọt chứng tỏ tài liệu/retriever có vấn đề), tỷ lệ trích dẫn hợp lệ, và phản hồi người dùng (👍/👎, tỷ lệ chuyển sang nhân viên thật).",
      "Structured JSON Logging gắn `request_id` / `trace_id` xuyên suốt, che PII nhạy cảm và đặt cảnh báo theo SLO.",
    ],
    redFlags: [
      "Chỉ theo dõi CPU và HTTP 500 mà không giám sát chất lượng đầu ra AI hay chi phí token.",
    ],
    followUps: [
      "Khi nào bạn cần retrain model ML định kỳ vs retrain kích hoạt theo drift?",
    ],
    relatedLinks: [
      { label: "Bài: Logging, Metrics & Alerts", path: "07-deployment-and-mlops/04-observability-and-portfolio/lessons/01-logging-metrics-and-alerts.md" },
      { label: "Bài: Drift, Versioning & Rollback", path: "07-deployment-and-mlops/04-observability-and-portfolio/lessons/02-drift-versioning-and-rollback.md" },
    ],
  },
  {
    id: "iv-ops-03",
    category: "MLOps & System Design",
    level: "Senior",
    question: "Thiết kế CI/CD và chiến lược phát hành an toàn khi cập nhật Prompt, Embedding Model hoặc trọng số Model mới.",
    interviewerIntent:
      "Kiểm tra quy trình release chuyên nghiệp (Eval Gate, Canary, Rollback đồng bộ).",
    answerStructure: [
      "Version hóa thành một bộ bất biến (Artifact Bundle): `code_sha + prompt_version + model_version + index_version`.",
      "CI phân tầng: PR chạy lint + unit test (mock API) nhanh; trước merge chạy Eval Gate trên golden dataset so sánh với bản đang chạy (chặn nếu Recall/Faithfulness tụt hoặc chi phí/latency tăng quá ngưỡng).",
      "Release an toàn: triển khai Shadow/Canary (5% → 25% → 100% traffic) hoặc Blue-Green; lưu ý nếu đổi Embedding Model thì phải build sẵn Vector Index song song (dual-index) trước khi cắt traffic để rollback 1 chạm không bị lệch không gian vector.",
    ],
    redFlags: [
      "Sửa thẳng prompt trên server production không có version control hay eval đo hồi quy.",
    ],
    followUps: [
      "Nếu đổi Embedding Model trên kho 5 triệu chunk, bạn làm migration không gián đoạn (zero-downtime) như thế nào?",
    ],
    relatedLinks: [
      { label: "Bài: Tiered Testing & Eval Gate", path: "07-deployment-and-mlops/02-ci-cd-and-testing/lessons/02-tiered-testing-and-eval-gate.md" },
      { label: "Bài: Smoke Tests & Release Safety", path: "07-deployment-and-mlops/02-ci-cd-and-testing/lessons/03-smoke-tests-and-release-safety.md" },
    ],
  },
  {
    id: "iv-ops-04",
    category: "MLOps & System Design",
    level: "Senior",
    hot: true,
    question: "Hãy chọn 1 dự án AI tâm đắc nhất trong portfolio của bạn và trình bày trong 3 phút theo góc nhìn kỹ sư hệ thống.",
    interviewerIntent:
      "Câu hỏi chắc chắn gặp ở mọi buổi phỏng vấn — đánh giá bạn hiểu sâu kiến trúc của chính mình đến mức nào.",
    answerStructure: [
      "1) Bài toán & Ràng buộc thực tế (30s): Ai dùng, giải quyết nỗi đau gì, ràng buộc về độ trễ/độ chính xác/bảo mật.",
      "2) Kiến trúc & Đánh đổi kỹ thuật (90s): Luồng dữ liệu từ đầu tới cuối, tại sao chọn công nghệ A thay vì B (ví dụ: vì sao dùng Hybrid Search + Rerank, vì sao tách worker, vì sao có Human-in-the-Loop).",
      "3) Con số đo đạc & Bài học thất bại (60s): Nêu rõ sự cố/lỗi từng gặp (ví dụ: xe chạy nhanh bị sót, TTS ngắt lời chồng âm, leakage, OOM) và cách bạn đo trước–sau khi sửa.",
    ],
    redFlags: [
      "Chỉ liệt kê tên thư viện ('em dùng FastAPI, Vue, YOLO, LangGraph') mà không nêu được một đánh đổi kỹ thuật hay con số đo đạc nào.",
      "Không giải thích được dòng code cốt lõi do chính mình viết.",
    ],
    followUps: [
      "Nếu lượng người dùng dự án đó tăng gấp 100 lần vào ngày mai, thành phần nào sẽ sập đầu tiên và bạn sửa ra sao?",
    ],
    relatedLinks: [
      { label: "Bài: Portfolio & Cẩm nang phỏng vấn", path: "07-deployment-and-mlops/04-observability-and-portfolio/lessons/03-portfolio-and-interview-playbook.md" },
      { label: "Danh sách 12 dự án trong repo", path: "projects/README.md" },
    ],
  },
  {
    id: "iv-ops-05",
    category: "MLOps & System Design",
    level: "Mid",
    hot: true,
    question: "Chi phí API LLM tăng gấp 5 lần khi lượng người dùng tăng. Nêu ít nhất 4 đòn bẩy kỹ thuật giúp giảm mạnh chi phí mà không làm giảm trải nghiệm.",
    interviewerIntent:
      "Kiểm tra tư duy FinOps / tối ưu chi phí thực chiến — doanh nghiệp rất quan tâm bài toán biên lợi nhuận AI.",
    answerStructure: [
      "1) Prompt & Context Pruning: cắt lịch sử hội thoại dài (tóm tắt theo cửa sổ trượt), giảm số chunk dư thừa sau reranker, và tận dụng Prompt Caching cho System Prompt dài cố định.",
      "2) Response Caching (Exact + Semantic Cache): câu hỏi lặp lại như chính sách đổi trả, giờ làm việc trả ngay từ cache với chi phí = 0 và latency < 20ms.",
      "3) Model Routing (Cascading): phân loại độ khó để 70–80% truy vấn đơn giản chạy model nhỏ/rẻ (Mini/Flash/8B), chỉ chuyển câu suy luận phức tạp sang model đầu bảng.",
      "4) Đặt giới hạn `max_tokens`, `max_steps` cho Agent và theo dõi `cost_per_request` theo từng tính năng để phát hiện vòng lặp đốt tiền.",
    ],
    redFlags: [
      "Chỉ nói 'tự mua GPU host model open-source sẽ miễn phí' mà quên tính chi phí thuê GPU 24/7, kỹ sư vận hành và tải thấp vào ban đêm.",
    ],
    followUps: [
      "Khi nào tự host LLM bằng vLLM rẻ hơn gọi API tính theo token?",
    ],
    relatedLinks: [
      { label: "Bài: Cloud Deploy & Kiểm soát chi phí", path: "07-deployment-and-mlops/03-serving-and-scaling/lessons/03-cloud-deploy-and-cost-control.md" },
      { label: "Bài: Timeouts, Cost & Logs", path: "05-llm-and-rag/03-model-calls-and-prompts/lessons/04-timeouts-cost-and-logs.md" },
    ],
  },
  {
    id: "iv-llm-06",
    category: "LLM & RAG",
    level: "Mid",
    question: "Vector Database (HNSW / IVF) tìm kiếm gần đúng (ANN) hoạt động khác gì tìm kiếm chính xác (Flat Brute-Force)? Khi nào cần Vector DB riêng và khi nào chỉ cần `pgvector` / NumPy?",
    interviewerIntent:
      "Kiểm tra xem bạn chọn hạ tầng theo quy mô dữ liệu thật hay over-engineering.",
    answerStructure: [
      "Flat (Exact search) so sánh query với toàn bộ vector O(N · d) → Recall 100% và cực nhanh khi N < 50.000 chunk (chỉ tốn vài mili-giây bằng NumPy/FAISS Flat).",
      "ANN (như đồ thị đa tầng HNSW hoặc phân cụm IVF) đánh đổi một chút Recall (95–99%) để giảm độ phức tạp xuống gần O(log N), cần thiết khi lên hàng trăm nghìn tới hàng chục triệu vector.",
      "Thực tế doanh nghiệp: dưới vài triệu vector và cần lọc metadata/RBAC chặt theo SQL (phòng ban, ngày hiệu lực), dùng Postgres + `pgvector` (kết hợp full-text search) giúp đồng bộ transaction và giảm gánh nặng vận hành thêm một hệ CSDL mới.",
    ],
    redFlags: [
      "Mới có 500 tài liệu đã triển khai cụm Vector DB phân tán phức tạp gây khó đồng bộ quyền truy cập.",
    ],
    followUps: [
      "Pre-filtering và Post-filtering khi kết hợp lọc RBAC với chỉ mục HNSW khác nhau thế nào?",
    ],
    relatedLinks: [
      { label: "Bài: Vector Stores & Access", path: "05-llm-and-rag/05-documents-and-indexing/lessons/04-vector-stores-and-access.md" },
      { label: "Repo 05: Tìm kiếm văn bản & ảnh", path: "projects/05-semantic-search/README.md" },
    ],
  },
  {
    id: "iv-llm-07",
    category: "LLM & RAG",
    level: "Senior",
    question: "LLM-as-a-Judge (dùng LLM chấm điểm câu trả lời của hệ thống AI) có những thiên lệch (bias) gì và bạn làm sao để kết quả chấm đáng tin cậy?",
    interviewerIntent:
      "Đánh giá chiều sâu về AI Evaluation — kỹ năng ngày càng quan trọng ở mức Mid/Senior.",
    answerStructure: [
      "Các thiên lệch phổ biến: Position Bias (ưu ái phương án đứng trước), Verbosity Bias (thích câu dài dòng dù thừa chữ), và Self-Preference Bias (ưu ái văn phong của chính họ model đó).",
      "Cách khắc phục: dùng tiêu chí chấm rõ ràng theo thang điểm rời rạc (rubric 0/1 hoặc 1–3) kèm yêu cầu trích dẫn lý do trước khi cho điểm; đảo vị trí khi so sánh cặp (pairwise swap); ưu tiên metric xác định bằng code ở những chỗ đo được (JSON hợp lệ, citation tồn tại, khớp số tiền, Recall@k).",
      "Hiệu chỉnh Judge: chấm chéo 50–100 mẫu bởi con người để đo độ đồng thuận (Cohen's Kappa / Precision-Recall của Judge) trước khi tin dùng trong CI.",
    ],
    redFlags: [
      "Đưa một prompt chung chung 'Chấm câu trả lời này từ 1 đến 10' và tin tuyệt đối vào điểm trung bình mà không kiểm chứng chéo với người thật.",
    ],
    followUps: [
      "Làm sao phân biệt lỗi Faithfulness (bịa ngoài context) với lỗi Answer Relevance (trả lời đúng context nhưng lạc đề câu hỏi)?",
    ],
    relatedLinks: [
      { label: "Bài: Answer Quality & Giới hạn Metric", path: "05-llm-and-rag/07-evaluation-and-improvement/lessons/03-answer-quality-and-metric-limits.md" },
    ],
  },
  {
    id: "iv-dl-05",
    category: "Deep Learning & CV",
    level: "Mid",
    question: "Khi xây hệ thống bóc tách hóa đơn / hợp đồng (IDP — OCR + LLM), làm sao để đảm bảo các con số tiền tệ và ngày tháng chính xác gần tuyệt đối?",
    interviewerIntent:
      "Kiểm tra khả năng kết hợp AI với quy tắc kiểm chứng xác định (deterministic verification).",
    answerStructure: [
      "Không bao giờ tin 100% vào một lần trích xuất OCR/LLM duy nhất: lưu kèm tọa độ vùng đọc (bounding box) hoặc đoạn văn nguồn để người duyệt đối chiếu tức thì.",
      "Kiểm tra chéo bằng code xác định (deterministic rules): `subtotal + tax == total`, tổng từng dòng hàng khớp tổng hóa đơn, định dạng ngày hợp lệ, mã số thuế đúng chuẩn.",
      "Định tuyến theo độ tin cậy: phiếu khớp mọi quy tắc kiểm tra chéo & confidence cao cho đi thẳng (straight-through processing); phiếu lệch tổng tiền hoặc mờ chữ tự động đẩy sang hàng đợi duyệt tay (Human Review Queue).",
    ],
    redFlags: [
      "Cho LLM tự cộng tiền và ghi thẳng vào phần mềm kế toán mà không kiểm tra chéo toán học bằng code.",
    ],
    followUps: [
      "Bạn sẽ dùng kiểu dữ liệu nào trong Python/SQL để tính tiền tệ nhằm tránh sai số dấu phẩy động (`0.1 + 0.2 != 0.3`)? (`Decimal` / số nguyên theo đơn vị nhỏ nhất).",
    ],
    relatedLinks: [
      { label: "Repo 03: Đọc hóa đơn và hợp đồng", path: "projects/03-document-extraction/README.md" },
      { label: "Repo 08: Phân tích CSV/Excel chính xác bằng số hữu tỷ", path: "projects/08-csv-reporting/README.md" },
    ],
  },
  {
    id: "iv-ml-06",
    category: "ML & Dữ liệu",
    level: "Mid",
    question: "Trong Python backend phục vụ AI, giải thích sự khác biệt giữa `async/await` (asyncio), `threading` và `multiprocessing` — và nên dùng cái nào cho từng tác vụ?",
    interviewerIntent:
      "Kiểm tra nền tảng hệ thống Python thực thụ (GIL, I/O-bound vs CPU-bound).",
    answerStructure: [
      "`asyncio` (`async/await`): đơn luồng hợp tác, cực mạnh cho tác vụ I/O-bound (gọi hàng trăm API LLM song song, truy vấn DB async, streaming SSE/WebSocket) với chi phí bộ nhớ rất thấp.",
      "`threading`: hữu ích cho thư viện I/O đồng bộ cũ hoặc thư viện C/NumPy/PyTorch đã nhả GIL; tuy nhiên do GIL nên không tăng tốc tính toán thuần Python trên nhiều nhân CPU.",
      "`multiprocessing` (hoặc nhiều Uvicorn workers / Celery worker): mỗi process có GIL và vùng nhớ riêng, phù hợp cho tác vụ CPU-bound nặng — nhưng cần đặc biệt chú ý nhân bản RAM khi nạp model AI lớn.",
    ],
    redFlags: [
      "Chạy hàm xử lý ảnh/model đồng bộ tốn 2 giây trực tiếp trong `async def` FastAPI mà không đẩy sang `run_in_threadpool` hoặc worker queue, làm treo toàn bộ request khác.",
    ],
    followUps: [
      "FastAPI xử lý endpoint viết bằng `def` thường khác với `async def` như thế nào?",
    ],
    relatedLinks: [
      { label: "Bài: FastAPI Workers & Streaming", path: "07-deployment-and-mlops/03-serving-and-scaling/lessons/01-fastapi-workers-and-streaming.md" },
    ],
  },
];

export const INTERVIEW_BANK: InterviewQuestion[] = [
  ...INTERVIEW_BANK_CORE,
  ...INTERVIEW_BANK_EXTRA,
];
