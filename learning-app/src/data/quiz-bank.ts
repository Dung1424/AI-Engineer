import { QUIZ_BANK_FOUNDATIONS } from "./quiz-bank-foundations";
import { QUIZ_BANK_APPLIED } from "./quiz-bank-applied";

export type QuizType = "single" | "multi" | "written";
export type Difficulty = "Cơ bản" | "Trung bình" | "Nâng cao";

export interface QuizRubricItem {
  label: string;
  keywords: string[];
}

export interface QuizQuestion {
  id: string;
  stageId: string;
  stageLabel: string;
  type: QuizType;
  difficulty: Difficulty;
  prompt: string;
  options?: { key: "A" | "B" | "C" | "D"; text: string }[];
  correctKeys?: ("A" | "B" | "C" | "D")[];
  sampleAnswer?: string;
  rubric?: QuizRubricItem[];
  explanation: string;
  sourcePath: string;
}

export const QUIZ_STAGES = [
  { id: "all", label: "Tất cả chủ đề" },
  { id: "01-python-and-data", label: "Chặng 1 · Python & Dữ liệu" },
  { id: "02-math-for-ai", label: "Chặng 2 · Toán cho AI" },
  { id: "03-machine-learning", label: "Chặng 3 · Machine Learning" },
  { id: "04-deep-learning", label: "Chặng 4 · Deep Learning" },
  { id: "05-llm-and-rag", label: "Chặng 5 · LLM & RAG" },
  { id: "06-tools-and-workflows", label: "Chặng 6 · Tools & Workflows" },
  { id: "07-deployment-and-mlops", label: "Chặng 7 · Triển khai & MLOps" },
] as const;

const QUIZ_BANK_CORE: QuizQuestion[] = [
  // ===== CHẶNG 1: PYTHON & DỮ LIỆU =====
  {
    id: "q-py-01",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Trong NumPy, phép toán vector hóa (ví dụ `a * 2 + b`) nhanh hơn vòng lặp `for` thuần Python hàng chục lần chủ yếu vì lý do nào?",
    options: [
      { key: "A", text: "NumPy tự động chạy trên GPU ngay cả khi máy chỉ có CPU." },
      {
        key: "B",
        text: "Dữ liệu lưu liên tiếp cùng kiểu (`dtype`) trong bộ nhớ và vòng lặp tính toán thực thi ở tầng C thay vì kiểm tra kiểu từng phần tử ở Python.",
      },
      { key: "C", text: "Python bỏ qua bước cấp phát bộ nhớ cho mảng kết quả." },
      { key: "D", text: "NumPy nén số float64 thành int8 trước khi nhân." },
    ],
    correctKeys: ["B"],
    explanation:
      "NumPy `ndarray` lưu dữ liệu đồng nhất kiểu (contiguous memory) và ủy thác vòng lặp sang mã C/BLAS đã biên dịch, loại bỏ chi phí boxing/type-checking từng phần tử của Python.",
    sourcePath: "01-python-and-data/04-numpy/README.md",
  },
  {
    id: "q-py-02",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Khi thiết kế hàm xử lý một dòng CSV từ người dùng gửi lên, cách viết nào tránh lỗi làm sập toàn bộ pipeline khi gặp ô tiền tệ bị rỗng hoặc sai định dạng?",
    options: [
      { key: "A", text: "Ép thẳng `float(row['amount'])` và để hệ thống crash." },
      {
        key: "B",
        text: "Validate rõ từng trường, ghi nhận lỗi dòng bẩn vào danh sách `rejected` kèm lý do và tiếp tục xử lý dòng hợp lệ.",
      },
      { key: "C", text: "Tự động gán mọi giá trị lỗi thành `0` mà không ghi log." },
      { key: "D", text: "Xóa luôn toàn bộ cột `amount` khỏi dataset." },
    ],
    correctKeys: ["B"],
    explanation:
      "Pipeline dữ liệu thực tế luôn tách rõ dữ liệu hợp lệ và dữ liệu lỗi (dead-letter / rejected rows) kèm thống kê, không nuốt lỗi âm thầm (silent corruption).",
    sourcePath: "01-python-and-data/06-csv-pipeline/README.md",
  },
  {
    id: "q-py-03",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Khi xây ứng dụng FastAPI + SQLAlchemy ở Chặng 1, những thực hành nào giúp tách lớp sạch và dễ kiểm thử? (Chọn tất cả đáp án đúng)",
    options: [
      {
        key: "A",
        text: "Dùng Pydantic schema kiểm tra kiểu và ràng buộc dữ liệu đầu vào trước khi chạm tới DB.",
      },
      {
        key: "B",
        text: "Tách router (HTTP), service (nghiệp vụ) và repository/model (truy vấn DB) thành các module riêng.",
      },
      {
        key: "C",
        text: "Ghép trực tiếp chuỗi người dùng vào câu lệnh SQL bằng f-string cho ngắn gọn.",
      },
      {
        key: "D",
        text: "Trả mã HTTP chuẩn (201 khi tạo mới, 404 khi không tìm thấy, 422 khi sai dữ liệu).",
      },
    ],
    correctKeys: ["A", "B", "D"],
    explanation:
      "A, B, D là nền tảng của backend chuẩn mực. Tuyệt đối không dùng f-string nối SQL (C) vì gây lỗ hổng SQL Injection.",
    sourcePath: "01-python-and-data/07-crud-web-app/README.md",
  },
  {
    id: "q-py-04",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "written",
    difficulty: "Trung bình",
    prompt:
      "Tự luận: Khi đọc một file CSV lớn trong pandas có các giá trị bị thiếu (`NaN`) và kiểu số bị lẫn chuỗi `'N/A'`, bạn sẽ kiểm tra và làm sạch theo những bước nào để đảm bảo dữ liệu không bị sai lệch ngầm?",
    sampleAnswer:
      "1) Dùng `pd.read_csv(..., na_values=['N/A', ''])` để chuẩn hóa giá trị thiếu. 2) Kiểm tra `.info()`, `.isna().sum()` và `dtypes` trước khi tính toán. 3) Chuyển cột số bằng `pd.to_numeric(..., errors='coerce')` và ghi nhận số dòng bị ép thành NaN. 4) Quyết định bỏ dòng hay điền giá trị (median/mean theo tập train) có lý do rõ ràng thay vì điền 0 tùy tiện.",
    rubric: [
      { label: "Chuẩn hóa giá trị thiếu (na_values / isna)", keywords: ["na_values", "isna", "isnull", "nan", "thieu"] },
      { label: "Kiểm tra kiểu dữ liệu (dtypes / info / to_numeric)", keywords: ["dtype", "info", "to_numeric", "coerce", "kieu"] },
      { label: "Ghi log / đếm dòng lỗi trước khi lọc hoặc điền", keywords: ["log", "dem", "loc", "dropna", "fillna", "median", "mean"] },
    ],
    explanation:
      "Làm sạch dữ liệu tốt luôn bắt đầu bằng đo lường mức độ thiếu/lỗi rồi mới quyết định chiến lược xử lý rõ ràng, có thể tái lập.",
    sourcePath: "01-python-and-data/05-pandas/README.md",
  },

  // ===== CHẶNG 2: TOÁN CHO AI =====
  {
    id: "q-math-01",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Cho hai vector embedding u = [2, 0] và v = [10, 0]. Cosine similarity giữa u và v bằng bao nhiêu?",
    options: [
      { key: "A", text: "0.2" },
      { key: "B", text: "1.0" },
      { key: "C", text: "20.0" },
      { key: "D", text: "0.0" },
    ],
    correctKeys: ["B"],
    explanation:
      "Cosine similarity chỉ đo góc giữa hai vector, không phụ thuộc độ dài. Vì u và v cùng hướng dương trên trục hoành nên cos(0°) = 1.0.",
    sourcePath: "02-math-for-ai/02-linear-algebra/lessons/04-cosine-similarity.md",
  },
  {
    id: "q-math-02",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trong Gradient Descent với bước cập nhật w ← w − η · (∂L/∂w), điều gì thường xảy ra nếu learning rate η đặt quá lớn?",
    options: [
      { key: "A", text: "Loss luôn giảm mượt về 0 nhanh nhất có thể." },
      { key: "B", text: "Trọng số nhảy vọt qua đáy cực tiểu, làm loss dao động mạnh hoặc phân kỳ (NaN)." },
      { key: "C", text: "Đạo hàm tự động bằng 0 ngay ở bước đầu." },
      { key: "D", text: "Model chuyển sang học không giám sát." },
    ],
    correctKeys: ["B"],
    explanation:
      "Learning rate quá lớn khiến bước nhảy vượt quá thung lũng cực tiểu, gây dao động biên độ tăng dần và tràn số (diverge / NaN).",
    sourcePath: "02-math-for-ai/06-optimization-and-ml/lessons/02-gradient-descent-step.md",
  },
  {
    id: "q-math-03",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Một bệnh hiếm gặp có tỷ lệ nền 1%. Xét nghiệm có độ nhạy 90% và tỷ lệ dương tính giả 10%. Nếu một người ngẫu nhiên có kết quả dương tính, theo định lý Bayes xác suất mắc bệnh thực sự gần nhất với giá trị nào?",
    options: [
      { key: "A", text: "Khoảng 90%" },
      { key: "B", text: "Khoảng 50%" },
      { key: "C", text: "Khoảng 8.3%" },
      { key: "D", text: "Khoảng 1%" },
    ],
    correctKeys: ["C"],
    explanation:
      "Trong 1000 người: 10 người bệnh → 9 dương tính thật; 990 người khỏe → 99 dương tính giả. Xác suất hậu nghiệm = 9 / (9 + 99) ≈ 8.33%. Bỏ qua tỷ lệ nền (base rate) là bẫy xác suất rất hay gặp.",
    sourcePath: "02-math-for-ai/04-probability/lessons/03-bayes-rule.md",
  },
  {
    id: "q-math-04",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Những phát biểu nào ĐÚNG về chuẩn hóa dữ liệu (Standardization: z = (x − μ) / σ) và tương quan (Correlation)? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Chuẩn hóa đưa các đặc trưng khác đơn vị (ví dụ tuổi và thu nhập) về cùng thang đo quanh trung bình 0, độ lệch chuẩn 1." },
      { key: "B", text: "Tương quan cao (r = 0.92) chứng minh chắc chắn biến này gây ra biến kia (nhân quả)." },
      { key: "C", text: "Giá trị μ và σ phải tính trên tập train rồi áp dụng cho validation/test." },
      { key: "D", text: "Chuẩn hóa giúp Gradient Descent hội tụ ổn định hơn khi các cột lệch thang đo lớn." },
    ],
    correctKeys: ["A", "C", "D"],
    explanation:
      "Tương quan KHÔNG đồng nghĩa nhân quả (B sai). A, C, D là các nguyên tắc cốt lõi của thống kê và tiền xử lý dữ liệu.",
    sourcePath: "02-math-for-ai/03-statistics/lessons/05-standardization.md",
  },
  {
    id: "q-math-05",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Cho ma trận đầu vào X có shape `(32, 128)` (batch 32 mẫu, mỗi mẫu 128 đặc trưng) nhân với ma trận trọng số W có shape `(128, 64)`. Kết quả X · W có shape là gì?",
    options: [
      { key: "A", text: "(128, 128)" },
      { key: "B", text: "(32, 64)" },
      { key: "C", text: "(64, 32)" },
      { key: "D", text: "Không nhân được vì lệch chiều." },
    ],
    correctKeys: ["B"],
    explanation:
      "Phép nhân ma trận `(m, k) @ (k, n)` cho ra `(m, n)`. Ở đây `k = 128` khớp nhau nên kết quả là `(32, 64)`.",
    sourcePath: "02-math-for-ai/02-linear-algebra/lessons/05-matrices-and-batches.md",
  },
  {
    id: "q-math-06",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "written",
    difficulty: "Trung bình",
    prompt:
      "Tự luận: Quy tắc dây chuyền (Chain Rule) đóng vai trò gì trong việc huấn luyện mạng neural nhiều tầng? Giải thích ngắn gọn bằng trực giác.",
    sampleAnswer:
      "Mạng neural là hàm hợp nhiều lớp nối tiếp nhau từ đầu vào tới Loss. Chain Rule cho phép tách đạo hàm của Loss theo một trọng số ở tầng sâu thành tích các đạo hàm cục bộ qua từng tầng đi ngược từ đầu ra về (Backpropagation), giúp biết chính xác mỗi trọng số cần tăng hay giảm bao nhiêu để giảm Loss.",
    rubric: [
      { label: "Nhắc hàm hợp / nhiều tầng nối tiếp", keywords: ["ham hop", "nhieu tang", "lop", "composite", "layer"] },
      { label: "Tích các đạo hàm cục bộ", keywords: ["tich", "nhan", "dao ham", "gradient"] },
      { label: "Lan truyền ngược (Backpropagation) cập nhật trọng số", keywords: ["nguoc", "backprop", "trong so", "weight", "loss"] },
    ],
    explanation:
      "Hiểu trực giác Chain Rule giúp bạn đọc hiểu dễ dàng toàn bộ cơ chế Autograd và nguyên nhân Vanishing Gradient ở Chặng 4.",
    sourcePath: "02-math-for-ai/05-calculus/lessons/03-chain-rule.md",
  },

  // ===== CHẶNG 3: MACHINE LEARNING =====
  {
    id: "q-ml-01",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Hành động nào sau đây chắc chắn gây ra Data Leakage (rò rỉ dữ liệu) nghiêm trọng?",
    options: [
      { key: "A", text: "Dùng `Pipeline([('scaler', StandardScaler()), ('clf', LogisticRegression())])` và fit trên `X_train`." },
      { key: "B", text: "Gọi `StandardScaler().fit_transform(X)` trên toàn bộ dataset rồi mới gọi `train_test_split`." },
      { key: "C", text: "Chia dữ liệu chuỗi thời gian theo mốc ngày (quá khứ làm train, tương lai làm test)." },
      { key: "D", text: "Đặt `random_state=42` để tái lập kết quả." },
    ],
    correctKeys: ["B"],
    explanation:
      "Fit scaler trên toàn bộ tập dữ liệu trước khi chia khiến trung bình và độ lệch chuẩn của tập test rò rỉ vào tập train, làm điểm đánh giá cao ảo.",
    sourcePath: "03-machine-learning/02-data-and-splitting/lessons/05-leakage-time-and-groups.md",
  },
  {
    id: "q-ml-02",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Trong bài toán phát hiện gian lận thẻ tín dụng (chỉ 0.5% giao dịch là gian lận), vì sao Accuracy = 99.5% KHÔNG chứng minh model tốt?",
    options: [
      { key: "A", text: "Vì Accuracy chỉ dùng được cho bài toán hồi quy." },
      {
        key: "B",
        text: "Một model ngây thơ luôn dự đoán 'không gian lận' đã đạt 99.5% Accuracy nhưng bỏ sót 100% ca gian lận thật (Recall = 0).",
      },
      { key: "C", text: "Vì Accuracy không thể vượt quá 99% trong scikit-learn." },
      { key: "D", text: "Vì dữ liệu mất cân bằng bắt buộc phải dùng MSE." },
    ],
    correctKeys: ["B"],
    explanation:
      "Với dữ liệu mất cân bằng mạnh, luôn so với dummy baseline và dùng Precision, Recall, F1 và PR-AUC thay vì nhìn mỗi Accuracy.",
    sourcePath: "03-machine-learning/04-classification/lessons/03-imbalance-and-baselines.md",
  },
  {
    id: "q-ml-03",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Bạn tăng ngưỡng phân loại (decision threshold) từ `0.5` lên `0.85` cho model lọc spam. Điều gì thường xảy ra với Precision và Recall của lớp spam?",
    options: [
      { key: "A", text: "Precision tăng (ít báo nhầm thư thường là spam), nhưng Recall giảm (bỏ sót nhiều thư spam hơn)." },
      { key: "B", text: "Cả Precision và Recall đều chắc chắn tăng lên 1.0." },
      { key: "C", text: "Precision giảm còn Recall tăng." },
      { key: "D", text: "Ngưỡng không ảnh hưởng tới Confusion Matrix." },
    ],
    correctKeys: ["A"],
    explanation:
      "Nâng ngưỡng nghĩa là model đòi hỏi độ chắc chắn rất cao mới gắn nhãn dương: ít dương tính giả (Precision tăng) nhưng dễ bỏ lọt ca dương thật (Recall giảm).",
    sourcePath: "03-machine-learning/04-classification/lessons/04-thresholds-and-ranking.md",
  },
  {
    id: "q-ml-04",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Model đạt Train F1 = `0.99` nhưng Validation F1 = `0.62`. Hiện tượng này gọi là gì và hướng xử lý hợp lý đầu tiên là gì?",
    options: [
      { key: "A", text: "Underfitting — tăng độ sâu cây quyết định hoặc thêm bậc đa thức." },
      { key: "B", text: "Overfitting — kiểm tra dữ liệu/leakage, tăng regularization, giới hạn độ phức tạp model hoặc bổ sung dữ liệu." },
      { key: "C", text: "Model đã tối ưu vì Train F1 gần bằng 1." },
      { key: "D", text: "Bỏ qua tập validation và đánh giá thẳng trên tập train." },
    ],
    correctKeys: ["B"],
    explanation:
      "Khoảng cách rất lớn giữa điểm Train và Validation là dấu hiệu kinh điển của Overfitting (học thuộc nhiễu tập train, kém tổng quát hóa).",
    sourcePath: "03-machine-learning/06-validation-and-tuning/lessons/01-underfit-and-overfit.md",
  },
  {
    id: "q-ml-05",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Trong bài toán dự đoán nhu cầu đơn hàng theo từng ngày cho nhiều cửa hàng, những kỹ thuật chia tập dữ liệu nào hợp lý để tránh rò rỉ tương lai? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Chia theo mốc thời gian (Time-based split: tháng 1–9 train, tháng 10 val, tháng 11–12 test)." },
      { key: "B", text: "Trộn ngẫu nhiên (`shuffle=True`) toàn bộ các ngày rồi chia 80/20." },
      { key: "C", text: "Dùng Walk-forward / `TimeSeriesSplit` để đánh giá cuốn chiếu qua nhiều giai đoạn." },
      { key: "D", text: "Đảm bảo các đặc trưng trượt (rolling mean, lag) chỉ nhìn về quá khứ trước thời điểm dự đoán." },
    ],
    correctKeys: ["A", "C", "D"],
    explanation:
      "Trộn ngẫu nhiên chuỗi thời gian (B) làm model nhìn thấy ngày tương lai để đoán ngày quá khứ, gây ảo giác hiệu năng cực lớn.",
    sourcePath: "03-machine-learning/02-data-and-splitting/lessons/05-leakage-time-and-groups.md",
  },
  {
    id: "q-ml-06",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "So sánh Random Forest và Gradient Boosting (XGBoost / LightGBM), khác biệt cốt lõi trong cách huấn luyện các cây là gì?",
    options: [
      { key: "A", text: "Random Forest chỉ dùng cho hồi quy, Gradient Boosting chỉ dùng cho phân loại." },
      {
        key: "B",
        text: "Random Forest xây nhiều cây song song độc lập (bagging) để giảm variance; Gradient Boosting xây các cây tuần tự, mỗi cây sau sửa sai số (residual) của cụm cây trước để giảm bias.",
      },
      { key: "C", text: "Gradient Boosting không bao giờ bị overfitting." },
      { key: "D", text: "Random Forest bắt buộc phải chuẩn hóa `StandardScaler` mới chạy được." },
    ],
    correctKeys: ["B"],
    explanation:
      "Bagging (Random Forest) trung bình hóa nhiều cây độc lập giúp ổn định và giảm phương sai; Boosting xây tuần tự theo gradient của loss giúp bám sát mẫu phức tạp hơn nhưng cần tinh chỉnh learning rate và early stopping để tránh overfit.",
    sourcePath: "03-machine-learning/05-model-families/lessons/03-gradient-boosting.md",
  },
  {
    id: "q-ml-07",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "written",
    difficulty: "Nâng cao",
    prompt:
      "Tự luận: Bạn xây model dự đoán khách hàng rời bỏ (Churn). Nếu đội chăm sóc khách hàng chỉ gọi điện được cho tối đa 200 người/tuần trong 10.000 khách hàng, bạn nên tối ưu chỉ số nào và chọn ngưỡng quyết định ra sao?",
    sampleAnswer:
      "Vì ngân sách gọi giới hạn đúng top 200 khách (top 2%), nên ưu tiên xếp hạng xác suất tốt nhất ở đầu danh sách — cụ thể là Precision@200 (hoặc Lift@2% và PR-AUC) và cần hiệu chỉnh xác suất (calibration). Thay vì cố định ngưỡng 0.5, ta sắp xếp theo xác suất churn giảm dần và chọn top 200 (hoặc chọn ngưỡng sao cho tỷ lệ báo dương ~2%) kết hợp ước lượng giá trị khách hàng.",
    rubric: [
      { label: "Nhận ra bài toán giới hạn năng lực (Top-K / ranking)", keywords: ["top", "200", "xep hang", "rank", "precision@"] },
      { label: "Ưu tiên Precision / PR-AUC thay vì chỉ Accuracy", keywords: ["precision", "pr-auc", "lift", "recall", "f1"] },
      { label: "Điều chỉnh ngưỡng (threshold) thay vì giữ cứng 0.5", keywords: ["nguong", "threshold", "0.5", "calibration", "hieu chinh"] },
    ],
    explanation:
      "ML trong thực tế không dừng ở `predict()` ngưỡng 0.5 mà phải gắn trực tiếp với ràng buộc vận hành và chi phí kinh doanh.",
    sourcePath: "03-machine-learning/04-classification/lessons/04-thresholds-and-ranking.md",
  },

  // ===== CHẶNG 4: DEEP LEARNING =====
  {
    id: "q-dl-01",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Trong vòng lặp huấn luyện PyTorch chuẩn, điều gì xảy ra nếu bạn QUÊN gọi `optimizer.zero_grad()` trước mỗi bước `loss.backward()`?",
    options: [
      { key: "A", text: "PyTorch báo lỗi biên dịch ngay lập tức." },
      { key: "B", text: "Gradient mới sẽ cộng dồn vào gradient các batch trước đó, làm hướng cập nhật sai lệch và dễ nổ gradient." },
      { key: "C", text: "Trọng số model bị đóng băng không cập nhật." },
      { key: "D", text: "Loss tự động chuyển sang chế độ đánh giá." },
    ],
    correctKeys: ["B"],
    explanation:
      "Mặc định PyTorch cộng dồn `.grad` (hữu ích cho gradient accumulation). Nếu quên `zero_grad()`, gradient các batch cũ dính lại và làm lệch hoàn toàn bước cập nhật.",
    sourcePath: "04-deep-learning/03-autograd-and-training/lessons/03-optimizer-and-training-step.md",
  },
  {
    id: "q-dl-02",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Vì sao khi chạy suy luận (inference / validation) trong PyTorch ta cần dùng CẢ `model.eval()` VÀ `with torch.inference_mode():`?",
    options: [
      { key: "A", text: "Hai lệnh này hoàn toàn giống nhau, chỉ cần gọi một trong hai." },
      {
        key: "B",
        text: "`model.eval()` tắt Dropout và dùng thống kê tích lũy của BatchNorm; `torch.inference_mode()` tắt đồ thị Autograd để tiết kiệm RAM/VRAM và chạy nhanh hơn.",
      },
      { key: "C", text: "`model.eval()` tự động xuất model ra file ONNX." },
      { key: "D", text: "`torch.inference_mode()` xóa toàn bộ trọng số trong bộ nhớ." },
    ],
    correctKeys: ["B"],
    explanation:
      "`model.eval()` đổi hành vi các layer (Dropout/BatchNorm), còn `inference_mode()` (hoặc `no_grad()`) tắt theo dõi gradient ở tầng tensor. Thiếu một trong hai đều gây sai kết quả hoặc tốn VRAM vô ích.",
    sourcePath: "04-deep-learning/04-validation-and-debugging/lessons/01-train-eval-and-inference.md",
  },
  {
    id: "q-dl-03",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Khi dùng `nn.CrossEntropyLoss()` trong PyTorch cho bài toán phân loại 10 lớp, đầu ra của tầng cuối cùng trong model nên là gì?",
    options: [
      { key: "A", text: "Đã đi qua `torch.softmax(..., dim=1)` trước khi đưa vào `CrossEntropyLoss`." },
      { key: "B", text: "Logits thô (chưa qua Softmax), vì `CrossEntropyLoss` đã tích hợp sẵn `LogSoftmax + NLLLoss` ổn định số học." },
      { key: "C", text: "Nhãn số nguyên `argmax` sau khi phân loại." },
      { key: "D", text: "Giá trị đi qua `Sigmoid` rồi nhân 10." },
    ],
    correctKeys: ["B"],
    explanation:
      "Đưa xác suất đã Softmax vào `CrossEntropyLoss` là lỗi rất hay gặp (double softmax), làm yếu gradient và giảm độ chính xác đáng kể.",
    sourcePath: "04-deep-learning/03-autograd-and-training/lessons/05-loss-shapes-and-stability.md",
  },
  {
    id: "q-dl-04",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Khi làm Transfer Learning phân loại ảnh với tập dữ liệu nhỏ (khoảng 600 ảnh, 4 lớp), những thực hành nào sau đây là chuẩn xác? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Dùng đúng tiền xử lý (resize, normalize mean/std) khớp với backbone pretrained đã học." },
      { key: "B", text: "Đóng băng backbone trước, chỉ train classification head mới; sau đó nếu cần mới mở băng vài tầng cuối với learning rate nhỏ hơn." },
      { key: "C", text: "Áp dụng Data Augmentation (lật ngang, xoay nhẹ, jitter màu) lên CẢ tập train lẫn tập test." },
      { key: "D", text: "Thử overfit 1 batch nhỏ trước để chắc chắn pipeline loss và nhãn không bị bug." },
    ],
    correctKeys: ["A", "B", "D"],
    explanation:
      "Augmentation chỉ áp dụng cho tập Train, tuyệt đối KHÔNG biến dạng ngẫu nhiên tập Validation/Test (C sai). A, B, D là bộ quy tắc vàng khi train CNN.",
    sourcePath: "04-deep-learning/06-transfer-learning/lessons/02-freeze-backbone-train-head.md",
  },
  {
    id: "q-dl-05",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Nếu một mạng neural chỉ gồm nhiều tầng `nn.Linear` xếp chồng liên tiếp mà KHÔNG có hàm kích hoạt phi tuyến (như ReLU / GELU) ở giữa, điều gì xảy ra?",
    options: [
      { key: "A", text: "Mạng vẫn học được mọi biên quyết định phi tuyến phức tạp." },
      { key: "B", text: "Toàn bộ các tầng gộp lại toán học chỉ tương đương ĐÚNG MỘT phép biến đổi tuyến tính duy nhất." },
      { key: "C", text: "Tốc độ hội tụ tăng gấp đôi nhưng không mất sức biểu diễn." },
      { key: "D", text: "Mạng tự chuyển thành CNN." },
    ],
    correctKeys: ["B"],
    explanation:
      "Tích của nhiều ma trận tuyến tính W₃(W₂(W₁x)) vẫn chỉ là một ma trận tuyến tính W_eq · x. Hàm kích hoạt phi tuyến là lý do mạng sâu học được hàm phức tạp.",
    sourcePath: "04-deep-learning/01-neurons-and-networks/lessons/03-activation-functions.md",
  },
  {
    id: "q-dl-06",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "written",
    difficulty: "Trung bình",
    prompt:
      "Tự luận: Model phân loại ảnh PyTorch của bạn đang train thì `loss` đột ngột biến thành `NaN` ở epoch 2. Hãy nêu ít nhất 3 nguyên nhân phổ biến và cách bạn khoanh vùng lỗi nhanh.",
    sampleAnswer:
      "Nguyên nhân phổ biến: 1) Learning rate quá lớn gây nổ gradient; 2) Dữ liệu đầu vào có ảnh hỏng / pixel NaN hoặc chia cho 0 khi normalize; 3) Dùng nhầm hàm loss (như log(0) hoặc double softmax) hoặc tràn số với float16 không có GradScaler. Cách khoanh vùng: kiểm tra `torch.isnan(x).any()`, giảm LR 10x, bật gradient clipping (`clip_grad_norm_`), và test overfit 1 batch cố định ở float32.",
    rubric: [
      { label: "Learning rate quá lớn / exploding gradient", keywords: ["learning rate", "lr", "no gradient", "explod", "clip"] },
      { label: "Dữ liệu đầu vào bẩn / NaN / chia 0", keywords: ["nan", "du lieu", "chia 0", "normalize", "input"] },
      { label: "Hàm loss / độ chính xác số học (log, fp16) hoặc test 1 batch", keywords: ["loss", "log", "fp16", "float", "1 batch", "one batch", "softmax"] },
    ],
    explanation:
      "Kỹ năng debug NaN một cách có hệ thống (dữ liệu → loss → LR/clipping → 1 batch) là điểm cộng rất lớn khi đi làm Deep Learning.",
    sourcePath: "04-deep-learning/04-validation-and-debugging/lessons/03-debug-with-one-batch.md",
  },

  // ===== CHẶNG 5: LLM & RAG =====
  {
    id: "q-llm-01",
    stageId: "05-llm-and-rag",
    stageLabel: "Chặng 5 · LLM & RAG",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Trong kiến trúc Decoder-only Transformer (như GPT, Llama), vai trò của Causal Mask (mặt nạ nhân quả) trong Self-Attention là gì?",
    options: [
      { key: "A", text: "Giảm độ dài câu trả lời xuống tối đa 100 token." },
      { key: "B", text: "Che các token ở vị trí tương lai (j > i) bằng −∞ trước Softmax để token hiện tại không nhìn lén đáp án phía sau." },
      { key: "C", text: "Ẩn toàn bộ System Prompt khỏi model." },
      { key: "D", text: "Xóa dấu câu tiếng Việt để giảm số token." },
    ],
    correctKeys: ["B"],
    explanation:
      "Gán −∞ ở tam giác trên ma trận điểm attention làm softmax(−∞) = 0, đảm bảo tính tự hồi quy (chỉ dùng ngữ cảnh quá khứ để đoán token tiếp theo).",
    sourcePath: "05-llm-and-rag/02-transformer-and-generation/lessons/02-causal-mask-and-transformer.md",
  },
  {
    id: "q-llm-02",
    stageId: "05-llm-and-rag",
    stageLabel: "Chặng 5 · LLM & RAG",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Doanh nghiệp có 2.000 tài liệu chính sách nội bộ cập nhật hàng tuần và muốn chatbot trả lời có trích dẫn nguồn chính xác. Nên chọn phương án nào làm nền tảng chính?",
    options: [
      { key: "A", text: "Fine-tune lại toàn bộ trọng số LLM mỗi tuần." },
      { key: "B", text: "Xây hệ thống RAG (truy xuất tài liệu mới nhất + trích dẫn nguồn + cơ chế từ chối khi thiếu căn cứ)." },
      { key: "C", text: "Nhét toàn bộ 2.000 tài liệu vào mỗi prompt gửi lên API." },
      { key: "D", text: "Tăng `temperature = 1.8` để model tự suy luận." },
    ],
    correctKeys: ["B"],
    explanation:
      "RAG phù hợp nhất với tri thức thay đổi thường xuyên, cần trích dẫn kiểm chứng và phân quyền theo tài liệu. Fine-tuning dùng để đổi phong cách/định dạng hoặc kỹ năng hẹp, không phải kho lưu trữ tri thức động.",
    sourcePath: "05-llm-and-rag/01-language-model-basics/lessons/04-pretraining-fine-tuning-and-rag.md",
  },
  {
    id: "q-llm-03",
    stageId: "05-llm-and-rag",
    stageLabel: "Chặng 5 · LLM & RAG",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Vì sao Hybrid Search (BM25/TF-IDF + Dense Vector Embedding + Reranker) thường vượt trội so với chỉ dùng Dense Vector Search thuần túy?",
    options: [
      { key: "A", text: "Dense Vector luôn sai với tiếng Việt." },
      {
        key: "B",
        text: "Vector mạnh về đồng nghĩa/ngữ nghĩa nhưng dễ trượt mã đơn hàng, mã lỗi, tên riêng chính xác; BM25 bắt từ khóa chính xác cực tốt; Reranker đọc sâu cặp (câu hỏi, đoạn văn) để xếp lại Top-k chuẩn nhất.",
      },
      { key: "C", text: "Hybrid Search không cần chia chunk tài liệu." },
      { key: "D", text: "Hybrid Search miễn phí token LLM." },
    ],
    correctKeys: ["B"],
    explanation:
      "Kết hợp lexical (BM25) + semantic (Embedding) qua RRF rồi tinh lọc bằng Cross-Encoder Reranker là kiến trúc tiêu chuẩn cho RAG production.",
    sourcePath: "05-llm-and-rag/04-embeddings-and-search/lessons/04-top-k-hybrid-and-reranking.md",
  },
  {
    id: "q-llm-04",
    stageId: "05-llm-and-rag",
    stageLabel: "Chặng 5 · LLM & RAG",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Bạn kiểm thử hệ thống RAG trên 100 câu hỏi chuẩn: `Recall@5 = 0.94`, nhưng `Faithfulness / Answer Correctness` chỉ đạt `0.58`. Nút thắt chính nằm ở đâu?",
    options: [
      { key: "A", text: "Bộ tìm kiếm (Retriever) tìm sai tài liệu hoàn toàn." },
      {
        key: "B",
        text: "Retriever đã tìm đúng đoạn văn trong Top-5 khá tốt, nhưng bước đóng gói ngữ cảnh (context packing), thứ hạng/nhiễu hoặc prompt sinh câu trả lời (Generator) đang có vấn đề.",
      },
      { key: "C", text: "Cần tăng kích thước chunk lên 20.000 token." },
      { key: "D", text: "Chỉ số Recall@5 không liên quan tới RAG." },
    ],
    correctKeys: ["B"],
    explanation:
      "Tách đánh giá Retrieval (Recall@k, MRR) khỏi Generation (Faithfulness, Citation accuracy) giúp khoanh vùng đúng chỗ cần sửa thay vì đoán mò.",
    sourcePath: "05-llm-and-rag/07-evaluation-and-improvement/lessons/02-retrieval-recall-and-mrr.md",
  },
  {
    id: "q-llm-05",
    stageId: "05-llm-and-rag",
    stageLabel: "Chặng 5 · LLM & RAG",
    type: "multi",
    difficulty: "Nâng cao",
    prompt:
      "Những biện pháp nào giúp giảm thiểu Hallucination và Indirect Prompt Injection trong một hệ thống RAG doanh nghiệp? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Tách biệt rõ khung System Instruction với dữ liệu trích xuất (coi tài liệu RAG là untrusted data, không phải lệnh)." },
      { key: "B", text: "Bắt buộc câu trả lời gắn mã trích dẫn `[chunk_id]` hợp lệ và kích hoạt Abstention (từ chối trả lời) khi điểm truy xuất dưới ngưỡng." },
      { key: "C", text: "Hạ `temperature` xuống thấp (0.0–0.2) cho tác vụ tra cứu sự thật và ép định dạng đầu ra có kiểm chứng schema." },
      { key: "D", text: "Cho phép tài liệu người dùng tải lên tự gọi trực tiếp công cụ xóa database nếu nội dung tài liệu yêu cầu." },
    ],
    correctKeys: ["A", "B", "C"],
    explanation:
      "Tài liệu ngoài luôn là nguồn dữ liệu không đáng tin (untrusted). Không bao giờ trao quyền thực thi từ nội dung văn bản (D là lỗ hổng Indirect Prompt Injection kinh điển).",
    sourcePath: "05-llm-and-rag/06-rag-and-grounding/lessons/04-untrusted-context-and-tool-boundaries.md",
  },
  {
    id: "q-llm-06",
    stageId: "05-llm-and-rag",
    stageLabel: "Chặng 5 · LLM & RAG",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Khi chia nhỏ tài liệu (Chunking) cho RAG, mục đích chính của tham số Overlap (phần chồng lấn giữa 2 chunk liên tiếp) là gì?",
    options: [
      { key: "A", text: "Giảm dung lượng lưu trữ vector database." },
      { key: "B", text: "Giảm nguy cơ một câu hoặc ý quan trọng bị cắt đôi ngay ranh giới giữa hai chunk làm mất ngữ cảnh." },
      { key: "C", text: "Tăng số lượng từ khóa trùng lặp để tăng điểm TF-IDF." },
      { key: "D", text: "Bắt buộc để model embedding không báo lỗi." },
    ],
    correctKeys: ["B"],
    explanation:
      "Overlap (thường 10–20% độ dài chunk) giữ mạch liên kết giữa ranh giới các đoạn để câu trả lời không bị đứt gãy ngữ nghĩa.",
    sourcePath: "05-llm-and-rag/05-documents-and-indexing/lessons/02-chunks-and-overlap.md",
  },
  {
    id: "q-llm-07",
    stageId: "05-llm-and-rag",
    stageLabel: "Chặng 5 · LLM & RAG",
    type: "written",
    difficulty: "Nâng cao",
    prompt:
      "Tự luận: Khi người dùng hỏi một câu KHÔNG CÓ thông tin trong kho tài liệu RAG, hệ thống nên xử lý thế nào ở tầng truy xuất và tầng sinh câu trả lời để tránh bịa đặt (hallucination)?",
    sampleAnswer:
      "1) Ở tầng truy xuất: đặt ngưỡng điểm tối thiểu (relevance threshold) sau reranker; nếu không có chunk nào đạt ngưỡng thì trả về kết quả rỗng hoặc kích hoạt nhánh abstention ngay mà không ép LLM đoán. 2) Ở tầng prompt/output: hướng dẫn rõ chỉ trả lời từ bằng chứng được cung cấp, yêu cầu trả JSON có trường `grounded: boolean` và `citations: []`; nếu không đủ bằng chứng thì trả lời trung thực là chưa có thông tin trong tài liệu và gợi ý cách liên hệ/bổ sung tài liệu.",
    rubric: [
      { label: "Đặt ngưỡng điểm truy xuất / rerank threshold", keywords: ["nguong", "threshold", "rerank", "score", "diem"] },
      { label: "Cơ chế Abstention (từ chối có cấu trúc khi thiếu căn cứ)", keywords: ["abstention", "tu choi", "khong du", "khong co thong tin", "khong biet"] },
      { label: "Kiểm tra citation / bằng chứng và schema đầu ra", keywords: ["citation", "trich dan", "nguon", "bang chung", "grounded", "json"] },
    ],
    explanation:
      "Abstention có kỷ luật là ranh giới giữa demo RAG dễ bịa chuyện và sản phẩm RAG dùng được trong doanh nghiệp.",
    sourcePath: "05-llm-and-rag/06-rag-and-grounding/lessons/03-citations-and-abstention.md",
  },

  // ===== CHẶNG 6: TOOLS & WORKFLOWS =====
  {
    id: "q-wf-01",
    stageId: "06-tools-and-workflows",
    stageLabel: "Chặng 6 · Tools & Workflows",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Trong cơ chế Tool Calling an toàn, ai là bên thực sự quyết định quyền gọi hàm, kiểm tra tham số và thực thi thao tác lên database?",
    options: [
      { key: "A", text: "LLM trực tiếp kết nối vào SQL database." },
      {
        key: "B",
        text: "LLM chỉ sinh ra đề xuất tên hàm + tham số JSON; Application Server mới kiểm tra Allowlist, validate Schema, tiêm Trusted Context rồi mới thực thi.",
      },
      { key: "C", text: "Trình duyệt người dùng chạy thẳng hàm ghi DB." },
      { key: "D", text: "System Prompt đảm bảo 100% nên server không cần kiểm tra lại." },
    ],
    correctKeys: ["B"],
    explanation:
      "Nguyên tắc vàng: LLM chỉ là bộ đề xuất (proposer), KHÔNG bao giờ là nguồn cấp quyền (authority). Mọi kiểm soát bảo mật phải cưỡng chế bằng code ở phía server.",
    sourcePath: "06-tools-and-workflows/01-tools-and-workflows/lessons/02-model-proposal-and-execution.md",
  },
  {
    id: "q-wf-02",
    stageId: "06-tools-and-workflows",
    stageLabel: "Chặng 6 · Tools & Workflows",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Một AI Agent hỗ trợ hoàn tiền gọi tool `create_refund(order_id='ORD-901')` nhưng mạng bị timeout ngay lúc server đã tạo phiếu xong. Agent tự động retry. Kỹ thuật nào ngăn việc hoàn tiền 2 lần cho cùng một đơn?",
    options: [
      { key: "A", text: "Tăng `max_tokens` của LLM." },
      { key: "B", text: "Dùng `Idempotency-Key` lưu trong sổ cái giao dịch (effect ledger) để lần retry trả về kết quả của lần tạo đầu tiên." },
      { key: "C", text: "Nhắc trong System Prompt: 'Làm ơn đừng hoàn tiền 2 lần'." },
      { key: "D", text: "Tắt toàn bộ cơ chế retry trong hệ thống." },
    ],
    correctKeys: ["B"],
    explanation:
      "Mạng luôn có thể timeout sau khi tác vụ ghi đã thành công. `Idempotency-Key` + ràng buộc unique ở DB đảm bảo retry an toàn tuyệt đối (exactly-once effect).",
    sourcePath: "06-tools-and-workflows/05-idempotency-and-transactions/lessons/01-request-keys.md",
  },
  {
    id: "q-wf-03",
    stageId: "06-tools-and-workflows",
    stageLabel: "Chặng 6 · Tools & Workflows",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trong một workflow có bước duyệt tay (Human-in-the-Loop), vì sao cần dùng Trusted Context cho `user_id` thay vì để LLM tự điền `user_id` vào tham số tool?",
    options: [
      { key: "A", text: "Để tiết kiệm 5 token JSON." },
      {
        key: "B",
        text: "Ngăn kẻ tấn công prompt-inject ép LLM truyền `user_id` của người khác để đọc trộm đơn hàng hoặc thực hiện thao tác trái phép (IDOR).",
      },
      { key: "C", text: "Vì LLM không đọc được chuỗi số." },
      { key: "D", text: "Vì JSON Schema không hỗ trợ trường `user_id`." },
    ],
    correctKeys: ["B"],
    explanation:
      "Danh tính phiên đăng nhập (`user_id`, `role`, `tenant_id`) luôn phải lấy từ token/session đã xác thực ở server (Trusted Context), không bao giờ tin giá trị do LLM truyền ra.",
    sourcePath: "06-tools-and-workflows/02-contracts-and-permissions/lessons/03-allowlists-and-trusted-context.md",
  },
  {
    id: "q-wf-04",
    stageId: "06-tools-and-workflows",
    stageLabel: "Chặng 6 · Tools & Workflows",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Khi nào nên chọn Workflow xác định (State Graph / Pipeline cố định) thay vì Autonomous Agent tự do chọn tool?",
    options: [
      { key: "A", text: "Khi quy trình nghiệp vụ đã rõ các bước, cần độ tin cậy cao, dễ kiểm toán, chi phí và độ trễ ổn định." },
      { key: "B", text: "Không bao giờ nên dùng Workflow vì Agent luôn tốt hơn trong mọi trường hợp." },
      { key: "C", text: "Chỉ khi không có internet." },
      { key: "D", text: "Khi muốn LLM tự sáng tạo quy trình mới mỗi lần chạy." },
    ],
    correctKeys: ["A"],
    explanation:
      "Trong production, 80% bài toán nên là Workflow có cấu trúc rõ ràng và chỉ thả quyền quyết định có giới hạn (bounded agent) ở những bước thực sự cần linh hoạt.",
    sourcePath: "06-tools-and-workflows/01-tools-and-workflows/lessons/03-workflow-versus-agent.md",
  },
  {
    id: "q-wf-05",
    stageId: "06-tools-and-workflows",
    stageLabel: "Chặng 6 · Tools & Workflows",
    type: "multi",
    difficulty: "Nâng cao",
    prompt:
      "Những cơ chế bảo vệ nào BẮT BUỘC phải có khi đưa một Bounded Agent (vòng lặp gọi tool) vào chạy thực tế? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Giới hạn ngân sách: `max_steps`, `max_tool_calls`, `max_tokens` và `timeout` tổng." },
      { key: "B", text: "Chốt chặn duyệt tay (Human-in-the-Loop) trước các hành động có tác động ngoài khó đảo ngược (hoàn tiền, gửi email hàng loạt, xóa dữ liệu)." },
      { key: "C", text: "Ghi trace / audit log đầy đủ từng bước (input, tool call, kết quả, thời gian, lỗi) để truy vết." },
      { key: "D", text: "Cho phép vòng lặp chạy vô hạn (`while True`) cho tới khi model tự thấy hài lòng." },
    ],
    correctKeys: ["A", "B", "C"],
    explanation:
      "Không có budget/stop condition (D) là nguyên nhân hàng đầu khiến Agent đốt sạch hóa đơn API khi kẹt vòng lặp lỗi.",
    sourcePath: "06-tools-and-workflows/06-bounded-agents/lessons/02-budgets-and-final-verification.md",
  },
  {
    id: "q-wf-06",
    stageId: "06-tools-and-workflows",
    stageLabel: "Chặng 6 · Tools & Workflows",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "MCP (Model Context Protocol) giải quyết đúng bài toán nào trong hệ sinh thái AI?",
    options: [
      { key: "A", text: "Là thuật toán tối ưu thay thế AdamW khi huấn luyện LLM." },
      {
        key: "B",
        text: "Chuẩn hóa giao thức kết nối và mô tả Tools / Resources / Prompts giữa ứng dụng AI (Client/Host) và các dịch vụ bên ngoài (MCP Server).",
      },
      { key: "C", text: "Là một cơ sở dữ liệu vector lưu ảnh và video." },
      { key: "D", text: "Tự động bỏ qua yêu cầu phân quyền người dùng." },
    ],
    correctKeys: ["B"],
    explanation:
      "MCP đóng vai trò giống cổng USB-C cho tích hợp tool/ngữ cảnh — giúp tái sử dụng connector, không phải planner hay thay thế cơ chế bảo mật phía server.",
    sourcePath: "06-tools-and-workflows/06-bounded-agents/lessons/04-frameworks-and-mcp.md",
  },
  {
    id: "q-wf-07",
    stageId: "06-tools-and-workflows",
    stageLabel: "Chặng 6 · Tools & Workflows",
    type: "written",
    difficulty: "Nâng cao",
    prompt:
      "Tự luận: Hai nhân viên cùng mở phiếu hoàn tiền phiên bản `version = 3` và cùng bấm duyệt/sửa gần như đồng thời. Bạn thiết kế cơ chế gì ở tầng API/DB để tránh ghi đè mất dữ liệu (lost update)?",
    sampleAnswer:
      "Dùng Optimistic Locking (khóa lạc quan): yêu cầu client gửi kèm `expected_version = 3` trong payload cập nhật. Câu lệnh SQL cập nhật có điều kiện `WHERE id = ? AND version = 3` và tăng `version = version + 1` trong cùng transaction nguyên tử. Request thứ hai thấy `rowcount == 0` sẽ nhận HTTP `409 Conflict` và được yêu cầu tải lại bản mới nhất trước khi quyết định.",
    rubric: [
      { label: "Khóa lạc quan / kiểm tra expected_version", keywords: ["version", "expected_version", "optimistic", "lac quan"] },
      { label: "Cập nhật có điều kiện nguyên tử (WHERE version = ... / transaction)", keywords: ["where", "transaction", "nguyen tu", "atomic", "rowcount"] },
      { label: "Trả mã 409 Conflict để người dùng tải lại bản mới", keywords: ["409", "conflict", "tai lai", "reload", "stale"] },
    ],
    explanation:
      "Concurrency & Stale Version Control là điểm phân biệt rõ hệ thống workflow thực chiến với đồ án demo một người dùng.",
    sourcePath: "06-tools-and-workflows/05-idempotency-and-transactions/lessons/04-concurrency-and-versions.md",
  },

  // ===== CHẶNG 7: TRIỂN KHAI & MLOPS =====
  {
    id: "q-ops-01",
    stageId: "07-deployment-and-mlops",
    stageLabel: "Chặng 7 · Triển khai & MLOps",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Vì sao Multi-stage Docker Build đặc biệt quan trọng khi đóng gói dịch vụ Python AI (PyTorch / FastAPI / C-extensions)?",
    options: [
      { key: "A", text: "Vì Docker cấm cài thư viện Python trong một stage duy nhất." },
      {
        key: "B",
        text: "Stage builder chứa trình biên dịch (`gcc`, `build-essential`) để build wheel; stage runtime chỉ copy môi trường `.venv` và mã nguồn nên image gọn, tải nhanh và giảm bề mặt tấn công.",
      },
      { key: "C", text: "Multi-stage tự động nén trọng số model giảm 90% kích thước." },
      { key: "D", text: "Giúp container chạy bằng quyền `root` nhanh hơn." },
    ],
    correctKeys: ["B"],
    explanation:
      "Tách builder và runtime slim image giúp giảm hàng trăm MB công cụ biên dịch thừa, tối ưu layer cache và tăng bảo mật production.",
    sourcePath: "07-deployment-and-mlops/01-packaging-and-docker/lessons/01-multistage-docker.md",
  },
  {
    id: "q-ops-02",
    stageId: "07-deployment-and-mlops",
    stageLabel: "Chặng 7 · Triển khai & MLOps",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Điều gì sẽ xảy ra nếu bạn đặt `COPY . .` TRƯỚC `RUN pip install -r requirements.txt` trong Dockerfile?",
    options: [
      { key: "A", text: "Container không khởi động được." },
      {
        key: "B",
        text: "Mỗi lần sửa chỉ 1 dòng code Python, Docker Layer Cache bị vô hiệu hóa ngay tại `COPY . .` và phải cài lại toàn bộ thư viện từ đầu.",
      },
      { key: "C", text: "Docker tự động sắp xếp lại thứ tự hai lệnh này." },
      { key: "D", text: "File `.env` sẽ được mã hóa tự động." },
    ],
    correctKeys: ["B"],
    explanation:
      "Luôn copy `requirements.txt` / `pyproject.toml` và cài dependency trước, sau đó mới `COPY src/` để tận dụng triệt để Docker layer cache.",
    sourcePath: "07-deployment-and-mlops/01-packaging-and-docker/lessons/03-image-optimization-and-security.md",
  },
  {
    id: "q-ops-03",
    stageId: "07-deployment-and-mlops",
    stageLabel: "Chặng 7 · Triển khai & MLOps",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Một server có 8 GB RAM chạy FastAPI nạp model embedding nặng 1.8 GB vào bộ nhớ. Nếu bạn cấu hình `uvicorn app:app --workers 6`, điều gì rất dễ xảy ra?",
    options: [
      { key: "A", text: "6 worker tự động chia sẻ chung đúng 1.8 GB RAM nên luôn an toàn." },
      {
        key: "B",
        text: "Mỗi worker là một process riêng nạp một bản sao model (~10.8 GB tổng), dẫn tới OOMKilled (tràn bộ nhớ, container bị OS giết liên tục).",
      },
      { key: "C", text: "Uvicorn tự giảm số worker xuống 1." },
      { key: "D", text: "Tốc độ suy luận tăng đúng 6 lần không tốn thêm RAM." },
    ],
    correctKeys: ["B"],
    explanation:
      "Với dịch vụ nạp model nặng, tính ngân sách bộ nhớ theo công thức `(model_ram + overhead) * workers < memory_limit * 0.8`, hoặc tách riêng Model Server chuyên dụng.",
    sourcePath: "07-deployment-and-mlops/03-serving-and-scaling/lessons/02-serving-models-and-resource-limits.md",
  },
  {
    id: "q-ops-04",
    stageId: "07-deployment-and-mlops",
    stageLabel: "Chặng 7 · Triển khai & MLOps",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trong CI/CD cho hệ thống LLM/RAG, Eval Gate (cổng đánh giá chất lượng) dùng để làm gì?",
    options: [
      { key: "A", text: "Thay thế hoàn toàn unit test truyền thống." },
      {
        key: "B",
        text: "Chạy tập câu hỏi chuẩn (golden dataset) mỗi khi đổi prompt/model/retriever; tự động chặn merge/deploy nếu Recall, Faithfulness giảm quá ngưỡng hoặc chi phí/độ trễ vượt ngân sách.",
      },
      { key: "C", text: "Kiểm tra dấu ngoặc của file Dockerfile." },
      { key: "D", text: "Tự động tăng giá trị API key trên GitHub Secrets." },
    ],
    correctKeys: ["B"],
    explanation:
      "Đổi 1 dòng prompt có thể làm hỏng 15% trường hợp cũ mà unit test thường không phát hiện ra. Eval Gate khóa chất lượng định lượng trước khi release.",
    sourcePath: "07-deployment-and-mlops/02-ci-cd-and-testing/lessons/02-tiered-testing-and-eval-gate.md",
  },
  {
    id: "q-ops-05",
    stageId: "07-deployment-and-mlops",
    stageLabel: "Chặng 7 · Triển khai & MLOps",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Những thực hành bảo mật nào BẮT BUỘC áp dụng cho container AI chạy production? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Không bao giờ `COPY .env` hoặc nhúng API key vào image layer; tiêm secret lúc runtime qua Secret Manager / biến môi trường." },
      { key: "B", text: "Tạo user thường (`USER appuser`, non-root) thay vì chạy container bằng `root`." },
      { key: "C", text: "Ghim phiên bản thư viện rõ ràng (`requirements.lock` / `uv.lock`) và thêm `.dockerignore` loại bỏ `.git`, `.venv`, `runtime/`." },
      { key: "D", text: "In thẳng giá trị `API_KEY` ra log lúc khởi động để dễ kiểm tra." },
    ],
    correctKeys: ["A", "B", "C"],
    explanation:
      "Không bao giờ log secret (D). A, B, C là tiêu chuẩn an ninh cơ bản của mọi dịch vụ container.",
    sourcePath: "07-deployment-and-mlops/01-packaging-and-docker/lessons/02-secrets-and-reproducibility.md",
  },
  {
    id: "q-ops-06",
    stageId: "07-deployment-and-mlops",
    stageLabel: "Chặng 7 · Triển khai & MLOps",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trong theo dõi vận hành (Observability), vì sao chỉ số P95 / P99 Latency quan trọng hơn nhiều so với Average (Mean) Latency?",
    options: [
      { key: "A", text: "Vì tính trung bình tốn nhiều CPU hơn." },
      {
        key: "B",
        text: "Trung bình dễ che giấu 'đuôi dài' (tail latency): 95% request nhanh 200ms nhưng 5% người dùng phải chờ 8–12 giây vì retry/cold start vẫn khiến trải nghiệm tệ.",
      },
      { key: "C", text: "P95 luôn nhỏ hơn trung bình." },
      { key: "D", text: "P99 đo tỷ lệ lỗi HTTP 500." },
    ],
    correctKeys: ["B"],
    explanation:
      "Độ trễ hệ thống phân bố lệch phải rất mạnh; SLO luôn đặt theo P95/P99 (cộng thêm TTFT — Time to First Token cho LLM streaming).",
    sourcePath: "07-deployment-and-mlops/04-observability-and-portfolio/lessons/01-logging-metrics-and-alerts.md",
  },
  {
    id: "q-ops-07",
    stageId: "07-deployment-and-mlops",
    stageLabel: "Chặng 7 · Triển khai & MLOps",
    type: "single",
    difficulty: "Nâng cao",
    prompt:
      "Hệ thống dự đoán gian lận chạy 3 tháng thì chỉ số PSI (Population Stability Index) của đặc trưng đầu vào tăng từ `0.04` lên `0.32`. Điều này báo hiệu gì?",
    options: [
      { key: "A", text: "Model vừa học thông minh hơn 32%." },
      {
        key: "B",
        text: "Phân phối dữ liệu đầu vào đã dịch chuyển mạnh (Data Drift lớn, PSI > 0.25); cần điều tra nguyên nhân, kiểm tra hiệu năng thực tế và lên kế hoạch retrain.",
      },
      { key: "C", text: "Server bị hết ổ cứng." },
      { key: "D", text: "Bình thường hoàn toàn, không cần quan tâm." },
    ],
    correctKeys: ["B"],
    explanation:
      "Quy ước phổ biến cho PSI: < 0.1 ổn định, 0.1–0.25 cảnh báo dịch chuyển vừa, > 0.25 dịch chuyển phân phối mạnh cần điều tra ngay.",
    sourcePath: "07-deployment-and-mlops/04-observability-and-portfolio/lessons/02-drift-versioning-and-rollback.md",
  },
  {
    id: "q-ops-08",
    stageId: "07-deployment-and-mlops",
    stageLabel: "Chặng 7 · Triển khai & MLOps",
    type: "written",
    difficulty: "Nâng cao",
    prompt:
      "Tự luận: Bạn vừa triển khai phiên bản `v2.1` của chatbot RAG (đổi model embedding và prompt) thì tỷ lệ báo lỗi 5xx tăng lên 4% và P95 tăng gấp đôi. Hãy mô tả quy trình phản ứng sự cố và rollback an toàn trong 5 phút đầu.",
    sampleAnswer:
      "1) Ngăn chảy máu ngay: chuyển traffic / tag container về phiên bản `v2.0` đã kiểm chứng (hoặc hạ tỷ lệ Canary về 0%) kèm đúng cặp `(prompt_version, index_version)` tương thích để không lệch không gian vector! 2) Chạy smoke test `/health` và 2–3 câu hỏi chuẩn xác nhận P95 và 5xx trở về bình thường. 3) Thu thập structured logs / trace ID của các request lỗi để tìm nguyên nhân gốc (timeout provider, mismatch embedding dim, OOM). 4) Bổ sung regression test/eval case trước khi thử phát hành lại.",
    rubric: [
      { label: "Rollback ngay về bản ổn định trước đó (v2.0 / Canary 0%)", keywords: ["rollback", "v2.0", "canary", "phien ban cu", "quay lai"] },
      { label: "Chú ý đồng bộ phiên bản index/embedding & prompt", keywords: ["index", "embedding", "prompt", "dong bo", "tuong thich", "version"] },
      { label: "Xác nhận smoke test + phân tích log/trace sau sự cố", keywords: ["smoke", "health", "log", "trace", "postmortem", "nguyen nhan"] },
    ],
    explanation:
      "Điểm tinh tế của MLOps/RAG là rollback code/embedding phải khớp đúng phiên bản Vector Index, nếu không sẽ tạo ra lỗi âm thầm còn nguy hiểm hơn.",
    sourcePath: "07-deployment-and-mlops/04-observability-and-portfolio/lessons/02-drift-versioning-and-rollback.md",
  },

  // ===== BỔ SUNG CÂU TÌNH HUỐNG TỔNG HỢP (MIX CÁC CHẶNG) =====
  {
    id: "q-mix-01",
    stageId: "05-llm-and-rag",
    stageLabel: "Chặng 5 · LLM & RAG",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Khi chi phí API LLM tăng quá nhanh ở hệ thống hỏi đáp khách hàng, chiến lược nào vừa giảm mạnh chi phí vừa giữ chất lượng câu hỏi khó?",
    options: [
      { key: "A", text: "Đổi toàn bộ sang model lớn nhất và tắt streaming." },
      {
        key: "B",
        text: "Kết hợp Semantic/Exact Caching cho câu lặp + Model Routing (câu đơn giản dùng model nhỏ/rẻ, câu phức tạp mới đẩy sang model lớn) + cắt gọn context thừa.",
      },
      { key: "C", text: "Chặn không cho khách hỏi quá 10 ký tự." },
      { key: "D", text: "Gửi lặp mỗi câu 3 lần để lấy trung bình." },
    ],
    correctKeys: ["B"],
    explanation:
      "Caching + Model Routing + Context Pruning thường cắt giảm 50–80% hóa đơn token trong thực tế mà không làm giảm chất lượng ở các ca khó.",
    sourcePath: "07-deployment-and-mlops/03-serving-and-scaling/lessons/03-cloud-deploy-and-cost-control.md",
  },
  {
    id: "q-mix-02",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "multi",
    difficulty: "Nâng cao",
    prompt:
      "Trong hệ thống phân tích video thời gian thực (như Repo 12 — YOLO + ByteTrack), những yếu tố nào giúp giảm báo động giả và tránh bỏ sót xe chạy nhanh? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Áp dụng bộ lọc Dwell Time (thời gian lưu lại tối thiểu trong vùng ROI) và Cooldown giữa hai lần cảnh báo." },
      { key: "B", text: "Giữ FPS lấy mẫu đủ cao và tăng độ phân giải `imgsz` / nâng model (ví dụ YOLO11s) cho cảnh xe nhỏ chạy nhanh." },
      { key: "C", text: "Bật tracker có dự đoán vị trí (ByteTrack / Kalman filter) để giữ nguyên `track_id` qua các khung hình bị che khuất thoáng qua." },
      { key: "D", text: "Đặt ngưỡng confidence = `0.01` và bỏ hoàn toàn bước NMS." },
    ],
    correctKeys: ["A", "B", "C"],
    explanation:
      "Đặt confidence 0.01 và bỏ NMS (D) sẽ tạo hàng trăm khung chồng lấn rác. A, B, C chính là các nâng cấp thực tế đã áp dụng ở Repo 12.",
    sourcePath: "04-deep-learning/08-serving-and-next-steps/lessons/02-input-errors-and-limits.md",
  },
  {
    id: "q-mix-03",
    stageId: "06-tools-and-workflows",
    stageLabel: "Chặng 6 · Tools & Workflows",
    type: "multi",
    difficulty: "Nâng cao",
    prompt:
      "Khi thiết kế Tổng đài AI đàm thoại 2 chiều (Voice Agent) đạt độ trễ tự nhiên, những thành phần kỹ thuật nào đóng vai trò then chốt? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Truyền âm thanh thời gian thực qua WebRTC (như LiveKit) thay vì chờ ghi xong cả đoạn dài rồi upload HTTP." },
      { key: "B", text: "Dùng VAD (như Silero VAD) để phát hiện điểm dừng câu và hỗ trợ Barge-in (ngắt lời AI tức thì khi khách nói xen vào)." },
      { key: "C", text: "Streaming từng phần (STT → LLM token → tách câu ngắn phát TTS ngay) để giảm độ trễ câu nói đầu tiên." },
      { key: "D", text: "Chờ LLM sinh hết đoạn văn 500 từ rồi mới gọi TTS đọc một lèo." },
    ],
    correctKeys: ["A", "B", "C"],
    explanation:
      "Độ trễ thoại phụ thuộc vào độ trễ từ lúc người dùng dứt lời tới âm tiết đầu tiên của AI (Voice-to-Voice latency); WebRTC + VAD Barge-in + Streaming pipeline là chìa khóa.",
    sourcePath: "06-tools-and-workflows/04-errors-and-recovery/lessons/03-timeouts-and-cancellation.md",
  },
  {
    id: "q-mix-04",
    stageId: "07-deployment-and-mlops",
    stageLabel: "Chặng 7 · Triển khai & MLOps",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Khi kiểm thử phân tầng (Tiered Testing) trong CI cho một dự án AI Engineer, cấu trúc nào hợp lý để chạy vừa nhanh vừa chắc? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "PR mỗi commit: chạy Lint + Type-check + Unit test (mock LLM/external API) hoàn thành dưới 2 phút." },
      { key: "B", text: "Trước khi merge nhánh chính / release: chạy Integration test + Eval Gate trên bộ golden dataset cố định." },
      { key: "C", text: "Sau khi deploy staging/production: chạy Smoke Test kiểm tra `/health` và 1 luồng nghiệp vụ chính." },
      { key: "D", text: "Gọi LLM trả phí 10.000 lượt cho mỗi lần lưu file trên máy local." },
    ],
    correctKeys: ["A", "B", "C"],
    explanation:
      "Phân tầng test giúp phản hồi cực nhanh ở vòng lặp lập trình, đồng thời vẫn khóa chặt chất lượng thực tế trước và sau khi phát hành.",
    sourcePath: "07-deployment-and-mlops/02-ci-cd-and-testing/lessons/02-tiered-testing-and-eval-gate.md",
  },
  {
    id: "q-mix-05",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Những nguyên tắc nào giúp thí nghiệm Machine Learning có thể tái lập (Reproducible) và dễ so sánh công bằng giữa các mô hình? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Cố định `random_state` / seed và giữ nguyên cùng một tập chia Train/Val/Test giữa mọi mô hình đem so sánh." },
      { key: "B", text: "Luôn đo một Baseline đơn giản (Dummy / Linear) trước khi thử model phức tạp." },
      { key: "C", text: "Lưu kèm phiên bản dữ liệu, bộ siêu tham số, metric và model artifact (kèm Model Card)." },
      { key: "D", text: "Tinh chỉnh siêu tham số trực tiếp trên tập Test rồi báo cáo luôn điểm đó làm kết quả cuối." },
    ],
    correctKeys: ["A", "B", "C"],
    explanation:
      "Tinh chỉnh trên tập Test (D) làm mất tính độc lập của đánh giá cuối cùng (test set contamination).",
    sourcePath: "03-machine-learning/08-project-and-api/lessons/04-artifacts-and-reproducibility.md",
  },
  {
    id: "q-mix-06",
    stageId: "07-deployment-and-mlops",
    stageLabel: "Chặng 7 · Triển khai & MLOps",
    type: "written",
    difficulty: "Nâng cao",
    prompt:
      "Tự luận (System Design): Nếu nhà tuyển dụng đưa bạn đề bài thiết kế hệ thống Hỏi đáp tài liệu nội bộ (RAG) cho công ty 500 nhân viên (phân quyền phòng ban, tài liệu PDF/Word cập nhật hàng ngày), bạn sẽ trình bày kiến trúc gồm những thành phần chính nào?",
    sampleAnswer:
      "1) Offline Ingestion Pipeline: parser PDF/DOCX + chunking có overlap + gắn metadata (`doc_id`, `department`, `updated_at`, `acl_roles`) → index vào cả BM25 và Vector DB theo phiên bản. 2) Online Query Pipeline: xác thực user → lọc quyền truy cập (RBAC filter ngay ở tầng truy xuất, không lọc sau!) → Hybrid Search (BM25 + Dense + RRF) → Cross-Encoder Rerank Top-k → kiểm tra ngưỡng liên quan (Abstention nếu thiếu). 3) Generation & Safety: tách untrusted context, ép trả citation ID, stream SSE qua FastAPI. 4) Eval & Observability: golden dataset đo Recall@5/MRR/Faithfulness trong CI, log P95/TTFT/token cost và feedback nút 👍/👎 của nhân viên.",
    rubric: [
      { label: "Luồng Offline (parse, chunking, metadata, index)", keywords: ["chunk", "ingestion", "index", "metadata", "parser"] },
      { label: "Phân quyền RBAC lọc ngay tầng truy xuất", keywords: ["rbac", "phan quyen", "quyen", "phong ban", "acl", "filter"] },
      { label: "Hybrid Search + Rerank + Citations/Abstention", keywords: ["hybrid", "bm25", "rerank", "citation", "trich dan", "abstention"] },
      { label: "Đánh giá (Eval) & Giám sát (Latency/Cost/Log)", keywords: ["eval", "recall", "mrr", "faithfulness", "latency", "cost", "log"] },
    ],
    explanation:
      "Đây là câu hỏi System Design phổ biến nhất khi phỏng vấn AI Engineer năm nay — nhớ luôn nhấn mạnh RBAC trước khi sinh câu trả lời và cách đo chất lượng định lượng.",
    sourcePath: "07-deployment-and-mlops/04-observability-and-portfolio/lessons/03-portfolio-and-interview-playbook.md",
  },
];

export const QUIZ_BANK: QuizQuestion[] = [
  ...QUIZ_BANK_CORE,
  ...QUIZ_BANK_FOUNDATIONS,
  ...QUIZ_BANK_APPLIED,
];
