import type { QuizQuestion } from "./quiz-bank";

/** Ngân hàng bổ sung cho Chặng 1–4 (Python, Toán, Machine Learning, Deep Learning). */
export const QUIZ_BANK_FOUNDATIONS: QuizQuestion[] = [
  // ===== CHẶNG 1: PYTHON & DỮ LIỆU (+11 -> 15 câu) =====
  {
    id: "q-py-05",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Trong Python, sự khác biệt lớn nhất về tốc độ tra cứu phần tử `x in container` khi `container` có 100.000 phần tử là gì?",
    options: [
      { key: "A", text: "`list` và `set` có tốc độ tra cứu giống hệt nhau." },
      { key: "B", text: "`set` / `dict` tra cứu trung bình O(1) nhờ bảng băm (hash table), còn `list` phải duyệt tuyến tính O(n)." },
      { key: "C", text: "`list` nhanh hơn vì được sắp xếp sẵn." },
      { key: "D", text: "`set` chỉ chứa được số nguyên, không chứa chuỗi." },
    ],
    correctKeys: ["B"],
    explanation:
      "Chuyển danh sách ID cần kiểm tra sang `set` giảm độ phức tạp từ O(n²) xuống O(n) khi lọc dữ liệu hàng trăm nghìn dòng.",
    sourcePath: "01-python-and-data/01-python-basics/README.md",
  },
  {
    id: "q-py-06",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Điều gì xảy ra với hàm Python `def add_item(x, items=[]): items.append(x); return items` khi bạn gọi `add_item(1)` rồi gọi `add_item(2)`?",
    options: [
      { key: "A", text: "Lần 2 trả về `[2]` vì danh sách mặc định được tạo mới mỗi lần gọi." },
      { key: "B", text: "Lần 2 trả về `[1, 2]` vì giá trị mặc định `[]` được tạo đúng 1 lần lúc định nghĩa hàm và bị dùng chung." },
      { key: "C", text: "Python báo lỗi `TypeError` ngay khi định nghĩa hàm." },
      { key: "D", text: "Lần 2 trả về `None`." },
    ],
    correctKeys: ["B"],
    explanation:
      "Mutable default argument là lỗi rất hay gặp trong Python. Luôn viết `items: list | None = None` rồi gán `items = [] if items is None else items` bên trong hàm.",
    sourcePath: "01-python-and-data/02-functions-and-validation/README.md",
  },
  {
    id: "q-py-07",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Khi mở file CSV/JSON bằng Python, vì sao nên dùng `with open(path, 'r', encoding='utf-8') as f:` thay vì gọi `f = open(path)`?",
    options: [
      { key: "A", text: "Tự động đóng file descriptor ngay cả khi xảy ra ngoại lệ và tránh lỗi mã hóa tiếng Việt khác nhau giữa hệ điều hành." },
      { key: "B", text: "Tự động nén file giảm 50% dung lượng." },
      { key: "C", text: "Bỏ qua hoàn toàn lỗi file không tồn tại." },
      { key: "D", text: "Chỉ dùng được với file dưới 1 MB." },
    ],
    correctKeys: ["A"],
    explanation:
      "Context manager `with` đảm bảo giải phóng tài nguyên file sạch sẽ và `encoding='utf-8'` tránh lỗi `UnicodeDecodeError` khi đọc tiếng Việt trên Windows/Linux.",
    sourcePath: "01-python-and-data/03-csv-and-json/README.md",
  },
  {
    id: "q-py-08",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trong NumPy, mảng `A` có shape `(4, 3)` và vector `b` có shape `(3,)`. Phép tính `A + b` hoạt động như thế nào?",
    options: [
      { key: "A", text: "Báo lỗi `ValueError` vì khác số chiều." },
      { key: "B", text: "Broadcasting tự mở rộng `b` thành `(4, 3)` để cộng `b` vào từng hàng của `A` mà không cần copy bộ nhớ thật." },
      { key: "C", text: "Chỉ cộng `b` vào hàng đầu tiên của `A`." },
      { key: "D", text: "Cắt `A` xuống còn shape `(3,)`." },
    ],
    correctKeys: ["B"],
    explanation:
      "Broadcasting so khớp chiều từ phải sang trái (3 khớp 3, 1 tự mở rộng thành 4), đây là cơ chế nền tảng cho phép cộng bias trong mạng neural.",
    sourcePath: "01-python-and-data/04-numpy/README.md",
  },
  {
    id: "q-py-09",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trong pandas, vì sao nên tránh vòng lặp `for i, row in df.iterrows():` khi cần tính cột mới trên bảng 500.000 dòng?",
    options: [
      { key: "A", text: "`iterrows()` không đọc được cột số thực." },
      { key: "B", text: "`iterrows()` tạo một đối tượng `Series` mới cho từng dòng ở tầng Python nên rất chậm; nên dùng phép toán vector hóa theo cột hoặc NumPy." },
      { key: "C", text: "`iterrows()` làm mất dữ liệu trong DataFrame gốc." },
      { key: "D", text: "`iterrows()` chỉ chạy được tối đa 1.000 dòng." },
    ],
    correctKeys: ["B"],
    explanation:
      "Vector hóa trên Series (`df['total'] = df['price'] * df['qty']`) hoặc `np.where` nhanh hơn `iterrows()` từ 50 đến 200 lần.",
    sourcePath: "01-python-and-data/05-pandas/README.md",
  },
  {
    id: "q-py-10",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trong pandas, sự khác nhau giữa `df.groupby('dept')['salary'].transform('mean')` và `df.groupby('dept')['salary'].mean()` là gì?",
    options: [
      { key: "A", text: "Không có gì khác nhau." },
      { key: "B", text: "`.mean()` gom lại còn 1 dòng mỗi phòng ban; `.transform('mean')` trả về Series cùng số dòng với `df` ban đầu để gán thẳng thành cột mới." },
      { key: "C", text: "`.transform()` tự xóa các dòng có giá trị `NaN`." },
      { key: "D", text: "`.transform()` chỉ tính được trên kiểu chuỗi." },
    ],
    correctKeys: ["B"],
    explanation:
      "`.transform()` cực tiện cho feature engineering (ví dụ tính chênh lệch lương của nhân viên so với trung bình phòng ban) mà không cần bước `merge` phụ.",
    sourcePath: "01-python-and-data/05-pandas/README.md",
  },
  {
    id: "q-py-11",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Khi xử lý số tiền trong hệ thống hóa đơn/hoàn tiền bằng Python, vì sao `0.1 + 0.2 == 0.3` lại trả về `False` và nên dùng kiểu nào cho phép tính tiền tệ chính xác?",
    options: [
      { key: "A", text: "Do lỗi riêng của Python 3; đổi sang JavaScript sẽ bằng `True`." },
      { key: "B", text: "Do biểu diễn dấu phẩy động nhị phân IEEE 754 không biểu diễn chính xác 0.1; nên dùng `decimal.Decimal` hoặc số nguyên theo đơn vị tiền nhỏ nhất (đồng/cent)." },
      { key: "C", text: "Do chưa import thư viện `math`." },
      { key: "D", text: "Chỉ cần chuyển sang `float32` là chính xác tuyệt đối." },
    ],
    correctKeys: ["B"],
    explanation:
      "Mọi hệ thống tài chính/hóa đơn đều tránh `float` cho phép cộng trừ tiền tệ, dùng `Decimal` hoặc số nguyên (minor units) để tránh sai lệch làm tròn.",
    sourcePath: "01-python-and-data/02-functions-and-validation/README.md",
  },
  {
    id: "q-py-12",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "multi",
    difficulty: "Cơ bản",
    prompt:
      "Những thực hành nào giúp dự án Python sạch, dễ tái lập trên máy khác? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Tạo môi trường ảo `.venv` riêng cho từng dự án thay vì cài trộn vào Python hệ thống." },
      { key: "B", text: "Ghim danh sách thư viện cần thiết trong `requirements.txt` hoặc `pyproject.toml`." },
      { key: "C", text: "Commit luôn thư mục `.venv/` và file `.env` lên Git để đồng đội khỏi cài." },
      { key: "D", text: "Thêm `.venv/`, `__pycache__/`, `.env` vào `.gitignore`." },
    ],
    correctKeys: ["A", "B", "D"],
    explanation:
      "Không bao giờ commit `.venv` (nặng hàng trăm MB và phụ thuộc OS) hay `.env` (chứa secret) lên Git.",
    sourcePath: "01-python-and-data/06-csv-pipeline/README.md",
  },
  {
    id: "q-py-13",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Khi nối 2 bảng `orders` và `customers` bằng `pd.merge`, những kiểm tra nào giúp tránh nhân bản dòng ngầm (fan-out join)? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Kiểm tra số dòng `len(result)` trước và sau khi merge." },
      { key: "B", text: "Truyền tham số `validate='many_to_one'` (hoặc `'one_to_one'`) để pandas báo lỗi ngay nếu bảng `customers` bị trùng khóa." },
      { key: "C", text: "Kiểm tra trùng khóa `customers['customer_id'].is_unique` trước khi join." },
      { key: "D", text: "Mặc kệ số dòng tăng gấp 3 lần vì dữ liệu nhiều hơn thì model càng chính xác." },
    ],
    correctKeys: ["A", "B", "C"],
    explanation:
      "Trùng khóa ở bảng chiều (dimension table) khi join là lỗi kinh điển làm phình doanh thu ảo và hỏng toàn bộ tập dữ liệu train.",
    sourcePath: "01-python-and-data/05-pandas/README.md",
  },
  {
    id: "q-py-14",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "written",
    difficulty: "Trung bình",
    prompt:
      "Tự luận: Giải thích vì sao trong ứng dụng FastAPI thực tế nên tách `Pydantic schema` (đầu vào/đầu ra API) khỏi `SQLAlchemy ORM model` (bảng database)?",
    sampleAnswer:
      "Tách Pydantic schema khỏi ORM model giúp: 1) Bảo mật — không vô tình lộ cột nhạy cảm như `password_hash` hay trường nội bộ ra JSON response; 2) Kiểm soát hợp đồng API — có thể đổi cấu trúc cột DB mà không phá vỡ client, đồng thời validate chặt đầu vào (giới hạn độ dài, khoảng số, enum) cho request tạo/cập nhật khác nhau; 3) Tách biệt tầng vận chuyển HTTP với tầng lưu trữ, giúp unit test nghiệp vụ dễ dàng.",
    rubric: [
      { label: "Bảo mật / tránh lộ cột nhạy cảm (password_hash, internal fields)", keywords: ["bao mat", "lo", "nhay cam", "password", "response"] },
      { label: "Validate đầu vào chặt cho từng thao tác Create/Update", keywords: ["validate", "kiem tra", "create", "update", "dau vao"] },
      { label: "Tách biệt tầng API và tầng DB để dễ bảo trì/test", keywords: ["tach", "tang", "db", "database", "contract", "test"] },
    ],
    explanation:
      "Tách DTO/Schema khỏi Entity DB là thiết kế chuẩn của mọi backend sản xuất (Python FastAPI, Go, Java Spring).",
    sourcePath: "01-python-and-data/07-crud-web-app/README.md",
  },
  {
    id: "q-py-15",
    stageId: "01-python-and-data",
    stageLabel: "Chặng 1 · Python & Dữ liệu",
    type: "written",
    difficulty: "Trung bình",
    prompt:
      "Tự luận: Bạn cần viết một pipeline đọc file CSV 2 GB trên máy chỉ có 4 GB RAM. Nếu gọi `pd.read_csv()` toàn bộ 1 lần bị hết RAM, bạn sẽ xử lý theo những cách nào?",
    sampleAnswer:
      "1) Đọc theo từng khối (`chunksize=100_000`) trong `pd.read_csv`, xử lý/lọc/tổng hợp từng chunk rồi ghi nối kết quả (streaming). 2) Chỉ đọc các cột cần thiết bằng `usecols=[...]` và ép kiểu gọn bằng `dtype` (ví dụ `int32`/`float32`/`category`) để giảm 60–75% RAM. 3) Chuyển định dạng lưu trữ sang Parquet hoặc xử lý ngoài bộ nhớ bằng DuckDB / Polars lazy scan.",
    rubric: [
      { label: "Đọc theo khối (chunksize / streaming)", keywords: ["chunk", "chunksize", "tung phan", "stream"] },
      { label: "Giảm cột & tối ưu dtype (usecols, float32, category)", keywords: ["usecols", "dtype", "cot", "float32", "category"] },
      { label: "Định dạng cột / công cụ out-of-core (Parquet, DuckDB, Polars)", keywords: ["parquet", "duckdb", "polars", "sqlite"] },
    ],
    explanation:
      "Biết tối ưu bộ nhớ khi xử lý file lớn là kỹ năng phân biệt người mới học và kỹ sư dữ liệu/AI thực thụ.",
    sourcePath: "01-python-and-data/06-csv-pipeline/README.md",
  },

  // ===== CHẶNG 2: TOÁN CHO AI (+10 -> 16 câu) =====
  {
    id: "q-math-07",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Tích vô hướng (dot product) của hai vector u = [2, −1, 3] và v = [4, 5, 1] bằng bao nhiêu?",
    options: [
      { key: "A", text: "6" },
      { key: "B", text: "16" },
      { key: "C", text: "10" },
      { key: "D", text: "−6" },
    ],
    correctKeys: ["A"],
    explanation:
      "u · v = 2×4 + (−1)×5 + 3×1 = 8 − 5 + 3 = 6.",
    sourcePath: "02-math-for-ai/02-linear-algebra/lessons/02-dot-product.md",
  },
  {
    id: "q-math-08",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Vì sao trong Machine Learning và Deep Learning ta thường tối ưu tổng log xác suất (Log-Likelihood / Cross-Entropy) thay vì nhân trực tiếp xác suất của 10.000 mẫu?",
    options: [
      { key: "A", text: "Nhân 10.000 số nhỏ hơn 1 gây tràn dưới thành 0 (numerical underflow); lấy log biến phép nhân thành phép cộng ổn định số học và dễ lấy đạo hàm." },
      { key: "B", text: "Hàm log biến mọi số âm thành số dương." },
      { key: "C", text: "Vì CPU không thực hiện được phép nhân số thực." },
      { key: "D", text: "Hàm log làm đổi vị trí điểm cực đại của xác suất." },
    ],
    correctKeys: ["A"],
    explanation:
      "Hàm `log` đơn điệu tăng nên giữ nguyên vị trí cực trị, đồng thời biến tích xác suất cực nhỏ thành tổng dễ tính gradient và không bị underflow về 0.",
    sourcePath: "02-math-for-ai/01-algebra-and-functions/lessons/05-powers-roots-and-logarithms.md",
  },
  {
    id: "q-math-09",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Một tập dữ liệu lương của 10 nhân viên có 9 người nhận 15 triệu và 1 giám đốc nhận 200 triệu. Thước đo trung tâm nào phản ánh sát mức lương điển hình hơn?",
    options: [
      { key: "A", text: "Trung bình cộng (Mean = 33.5 triệu)." },
      { key: "B", text: "Trung vị (Median = 15 triệu), vì Median ít bị kéo lệch bởi giá trị ngoại lai (outlier)." },
      { key: "C", text: "Phương sai (Variance)." },
      { key: "D", text: "Giá trị lớn nhất (Max)." },
    ],
    correctKeys: ["B"],
    explanation:
      "Khi phân phối lệch phải mạnh (lương, thời gian phản hồi API, giá nhà), Median và các phân vị (P95, P99) mô tả thực tế chính xác hơn Mean.",
    sourcePath: "02-math-for-ai/03-statistics/lessons/01-center-and-distribution.md",
  },
  {
    id: "q-math-10",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Độ dài chuẩn L2 (Euclidean norm) của vector v = [3, −4] là bao nhiêu?",
    options: [
      { key: "A", text: "7" },
      { key: "B", text: "5" },
      { key: "C", text: "25" },
      { key: "D", text: "1" },
    ],
    correctKeys: ["B"],
    explanation:
      "||v||₂ = √(3² + (−4)²) = √(9 + 16) = √25 = 5.",
    sourcePath: "02-math-for-ai/02-linear-algebra/lessons/03-length-and-distance.md",
  },
  {
    id: "q-math-11",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Gradient ∇L(w) tại một điểm trọng số w chỉ theo hướng nào trên bề mặt hàm mất mát L?",
    options: [
      { key: "A", text: "Hướng làm L giảm nhanh nhất." },
      { key: "B", text: "Hướng làm L tăng nhanh nhất; do đó Gradient Descent đi theo hướng NGƯỢC dấu (−∇L) để hạ loss." },
      { key: "C", text: "Luôn song song trục hoành." },
      { key: "D", text: "Hướng ngẫu nhiên để tránh cực tiểu cục bộ." },
    ],
    correctKeys: ["B"],
    explanation:
      "Gradient là vector chỉ hướng dốc lên mạnh nhất; trừ đi η·∇L giúp bước xuống thung lũng hàm mất mát.",
    sourcePath: "02-math-for-ai/05-calculus/lessons/04-partial-derivatives-and-gradients.md",
  },
  {
    id: "q-math-12",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Vì sao kỹ sư thường dùng Numerical Gradient Check (sai phân trung tâm `(L(w+ε) − L(w−ε)) / (2ε)`) khi tự cài đặt công thức đạo hàm bằng tay?",
    options: [
      { key: "A", text: "Để thay thế hoàn toàn Backpropagation khi train mạng 7 tỷ tham số." },
      { key: "B", text: "Để đối chiếu nhanh xem công thức đạo hàm giải tích tự viết có sai dấu hoặc thiếu hệ số nào không trên mô hình nhỏ." },
      { key: "C", text: "Để giảm kích thước file model." },
      { key: "D", text: "Để tính tốc độ hội tụ trên GPU." },
    ],
    correctKeys: ["B"],
    explanation:
      "Sai phân trung tâm chậm (O(số tham số)) nên không dùng để train mạng lớn, nhưng là công cụ kiểm chứng cực chuẩn giúp phát hiện bug công thức đạo hàm.",
    sourcePath: "02-math-for-ai/05-calculus/lessons/05-numerical-gradient-checks.md",
  },
  {
    id: "q-math-13",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "So sánh hàm mất mát MSE (Mean Squared Error) và MAE (Mean Absolute Error) trong bài toán hồi quy có nhiều giá trị ngoại lai (outlier), phát biểu nào đúng?",
    options: [
      { key: "A", text: "MSE phạt sai số lớn theo bình phương nên rất nhạy với outlier; MAE phạt tuyến tính nên bền vững hơn với outlier." },
      { key: "B", text: "MAE nhạy với outlier hơn MSE gấp đôi." },
      { key: "C", text: "MSE chỉ dùng cho phân loại nhị phân." },
      { key: "D", text: "Cả hai luôn cho ra đúng một bộ trọng số giống hệt nhau." },
    ],
    correctKeys: ["A"],
    explanation:
      "Sai số 100 tạo phạt 10.000 trong MSE nhưng chỉ là 100 trong MAE. Huber Loss kết hợp mượt cả hai: bậc 2 quanh 0 và tuyến tính ở vùng sai số lớn.",
    sourcePath: "02-math-for-ai/06-optimization-and-ml/lessons/01-loss-functions.md",
  },
  {
    id: "q-math-14",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Hai biến cố A và B có xác suất P(A) = 0.5, P(B) = 0.4. Những phát biểu nào sau đây ĐÚNG? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Nếu A và B độc lập, thì P(A và B) = P(A) × P(B) = 0.2." },
      { key: "B", text: "Nếu A và B xung khắc (không thể xảy ra cùng lúc), thì P(A và B) = 0 và P(A hoặc B) = 0.9." },
      { key: "C", text: "Hai biến cố xung khắc (với xác suất > 0) luôn đồng thời là hai biến cố độc lập." },
      { key: "D", text: "Xác suất có điều kiện P(A | B) = P(A và B) / P(B)." },
    ],
    correctKeys: ["A", "B", "D"],
    explanation:
      "Bẫy rất hay gặp: hai biến cố xung khắc (P > 0) phụ thuộc nhau hoàn toàn (biết A xảy ra thì chắc chắn B KHÔNG xảy ra), nên C sai.",
    sourcePath: "02-math-for-ai/04-probability/lessons/04-independence.md",
  },
  {
    id: "q-math-15",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Những nhận xét nào ĐÚNG về phép biến đổi tuyến tính y = Wx + b và vector embedding? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Nếu vector u và v có tích vô hướng bằng 0 (khác vector 0), hai vector vuông góc (orthogonal) và cosine similarity = 0." },
      { key: "B", text: "Chuẩn hóa L2 từng vector về độ dài 1 giúp phép tính dot product chính bằng cosine similarity." },
      { key: "C", text: "Vector 0 (`[0, 0, 0]`) có cosine similarity xác định rõ bằng 1 với mọi vector khác." },
      { key: "D", text: "Chiều cột của ma trận W phải bằng số phần tử của vector đầu vào x." },
    ],
    correctKeys: ["A", "B", "D"],
    explanation:
      "Cosine similarity chia cho ||u||·||v|| nên không xác định với vector 0 (cần guard chia 0 trong code thực tế!).",
    sourcePath: "02-math-for-ai/02-linear-algebra/lessons/04-cosine-similarity.md",
  },
  {
    id: "q-math-16",
    stageId: "02-math-for-ai",
    stageLabel: "Chặng 2 · Toán cho AI",
    type: "written",
    difficulty: "Trung bình",
    prompt:
      "Tự luận: Khi dùng Embedding tìm kiếm tài liệu, tại sao hầu hết hệ thống dùng Cosine Similarity (hoặc Dot Product trên vector đã chuẩn hóa L2) thay vì khoảng cách Euclid thuần túy?",
    sampleAnswer:
      "Cosine similarity đo góc (hướng ngữ nghĩa) giữa hai vector và bất biến với độ dài (magnitude) của vector — tránh việc tài liệu dài hơn hoặc từ lặp lại nhiều hơn tạo vector có norm lớn làm sai lệch khoảng cách Euclid. Hơn nữa, khi chuẩn hóa L2 trước (`v / ||v||`), cosine similarity chính là dot product, tính cực nhanh bằng nhân ma trận BLAS/GPU.",
    rubric: [
      { label: "Đo góc / hướng ngữ nghĩa thay vì phụ thuộc độ lớn vector", keywords: ["goc", "huong", "do dai", "magnitude", "norm"] },
      { label: "Chuẩn hóa L2 biến cosine thành dot product tính nhanh", keywords: ["chuan hoa", "l2", "dot product", "tich vo huong", "nhanh"] },
    ],
    explanation:
      "Hiểu mối liên hệ giữa Cosine, L2 Normalization và Dot Product giúp bạn cấu hình đúng metric trong FAISS, pgvector và Qdrant.",
    sourcePath: "02-math-for-ai/02-linear-algebra/lessons/04-cosine-similarity.md",
  },

  // ===== CHẶNG 3: MACHINE LEARNING (+9 -> 17 câu) =====
  {
    id: "q-ml-08",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Khi mã hóa cột phân loại không có thứ tự tự nhiên (như `city` = Hà Nội, Đà Nẵng, TP.HCM) để đưa vào Logistic Regression, cách mã hóa nào phù hợp nhất?",
    options: [
      { key: "A", text: "Gán số nguyên 0, 1, 2 (Label Encoding) trực tiếp vào mô hình tuyến tính." },
      { key: "B", text: "One-Hot Encoding (kèm `handle_unknown='ignore'` trong Pipeline) để mô hình không hiểu nhầm TP.HCM > Đà Nẵng > Hà Nội." },
      { key: "C", text: "Xóa luôn cột `city` trong mọi bài toán." },
      { key: "D", text: "Lấy độ dài chuỗi tên thành phố làm đặc trưng." },
    ],
    correctKeys: ["B"],
    explanation:
      "Mô hình tuyến tính nhân trọng số với giá trị số nên gán 0, 1, 2 tạo ra thứ tự giả. One-Hot Encoding + `handle_unknown='ignore'` xử lý sạch và an toàn khi gặp nhãn mới lúc inference.",
    sourcePath: "03-machine-learning/02-data-and-splitting/lessons/03-missing-values-and-encoding.md",
  },
  {
    id: "q-ml-09",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "So sánh L1 Regularization (Lasso) và L2 Regularization (Ridge), đặc điểm nổi bật nhất của L1 là gì?",
    options: [
      { key: "A", text: "L1 đẩy nhiều trọng số ít quan trọng về ĐÚNG BẰNG 0 (tạo mô hình thưa — tự chọn lọc đặc trưng), còn L2 thu nhỏ đều các trọng số gần về 0." },
      { key: "B", text: "L1 không có siêu tham số điều chỉnh độ mạnh." },
      { key: "C", text: "L2 luôn cho nhiều trọng số bằng 0 hơn L1." },
      { key: "D", text: "L1 chỉ dùng cho bài toán phân cụm K-Means." },
    ],
    correctKeys: ["A"],
    explanation:
      "Hình học miền ràng buộc hình thoi của chuẩn L1 có các góc nhọn nằm trên trục tọa độ nên nghiệm tối ưu thường triệt tiêu hẳn nhiều hệ số về 0.",
    sourcePath: "03-machine-learning/03-regression/lessons/04-regularization.md",
  },
  {
    id: "q-ml-10",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trong thuật toán phân cụm K-Means, nhược điểm lớn nào khiến DBSCAN trở thành lựa chọn tốt hơn cho dữ liệu có cụm hình vòng cung và nhiều điểm nhiễu?",
    options: [
      { key: "A", text: "K-Means giả định cụm dạng hình cầu quanh tâm, bắt buộc chọn trước số cụm `k` và kéo tâm cụm bị lệch bởi điểm nhiễu (outlier)." },
      { key: "B", text: "K-Means không chạy được trên dữ liệu 2 chiều." },
      { key: "C", text: "DBSCAN không cần bất kỳ tham số nào." },
      { key: "D", text: "K-Means là thuật toán học có giám sát." },
    ],
    correctKeys: ["A"],
    explanation:
      "DBSCAN gom cụm theo mật độ nên tìm được cụm hình dạng bất kỳ và tự đánh dấu điểm cô lập là noise (`-1`).",
    sourcePath: "03-machine-learning/07-unsupervised-learning/lessons/02-dbscan.md",
  },
  {
    id: "q-ml-11",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trước khi chạy PCA (Principal Component Analysis) trên bảng dữ liệu gồm cột `tuổi` (18–65) và `thu nhập` (5.000.000–100.000.000), vì sao BẮT BUỘC phải chuẩn hóa (`StandardScaler`) trước?",
    options: [
      { key: "A", text: "Nếu không chuẩn hóa, cột có đơn vị lớn (`thu nhập`) có phương sai lớn hơn hàng tỷ lần và chiếm trọn thành phần chính thứ nhất (PC1)." },
      { key: "B", text: "PCA không chấp nhận số dương." },
      { key: "C", text: "StandardScaler tự điền nhãn y cho PCA." },
      { key: "D", text: "Chỉ để giảm số dòng dữ liệu." },
    ],
    correctKeys: ["A"],
    explanation:
      "PCA tìm trục tối đa hóa phương sai; thang đo lệch nhau sẽ làm trục chính chỉ phản ánh đơn vị đo chứ không phản ánh cấu trúc thực của dữ liệu.",
    sourcePath: "03-machine-learning/07-unsupervised-learning/lessons/03-pca.md",
  },
  {
    id: "q-ml-12",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trong bài toán Phát hiện bất thường (Anomaly Detection) không có nhãn lỗi (unsupervised), Isolation Forest phát hiện điểm bất thường dựa trên trực giác nào?",
    options: [
      { key: "A", text: "Điểm bất thường ít và nằm tách biệt nên chỉ cần rất ít nhát cắt ngẫu nhiên (đường đi ngắn trên cây) là cô lập được ngay so với điểm bình thường nằm chen chúc." },
      { key: "B", text: "Tính khoảng cách từ mỗi điểm tới mọi nhãn đã gán." },
      { key: "C", text: "Huấn luyện mạng CNN trên từng dòng CSV." },
      { key: "D", text: "Chỉ tìm giá trị nhỏ hơn 0." },
    ],
    correctKeys: ["A"],
    explanation:
      "Độ sâu trung bình ngắn hơn trên rừng cây ngẫu nhiên cho điểm bất thường cao hơn — chạy nhanh, không cần giả định phân phối chuẩn.",
    sourcePath: "03-machine-learning/07-unsupervised-learning/lessons/04-anomaly-detection.md",
  },
  {
    id: "q-ml-13",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Khi một model phân loại báo `predict_proba() = 0.80` cho 100 khách hàng, nhưng thực tế chỉ có 35 người mua hàng (35%), vấn đề này gọi là gì?",
    options: [
      { key: "A", text: "Model bị mất cân bằng chiều tensor." },
      { key: "B", text: "Xác suất chưa được hiệu chỉnh tốt (Poor Calibration); cần kiểm tra Reliability Diagram / Brier Score và áp dụng Platt Scaling hoặc Isotonic Regression trên tập riêng." },
      { key: "C", text: "ROC-AUC chắc chắn bằng 0." },
      { key: "D", text: "Bắt buộc phải đổi sang K-Means." },
    ],
    correctKeys: ["B"],
    explanation:
      "Một model có thể xếp hạng (ROC-AUC) tốt nhưng xác suất thô bị lệch (đặc biệt SVM, Naive Bayes, cây sâu). Calibration rất quan trọng khi tính rủi ro tài chính hoặc chi phí kỳ vọng.",
    sourcePath: "03-machine-learning/04-classification/lessons/05-probability-and-calibration.md",
  },
  {
    id: "q-ml-14",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Khi tinh chỉnh siêu tham số (Hyperparameter Tuning) cho không gian gồm 6 siêu tham số, vì sao RandomizedSearchCV (hoặc Bayesian Optimization như Optuna) thường hiệu quả hơn GridSearchCV?",
    options: [
      { key: "A", text: "GridSearchCV bị bùng nổ tổ hợp theo hàm mũ và lãng phí nhiều lần thử trên các siêu tham số ít quan trọng; Random/Bayesian khám phá nhiều giá trị hơn trên các trục quan trọng trong cùng ngân sách." },
      { key: "B", text: "GridSearchCV không hỗ trợ Cross-Validation." },
      { key: "C", text: "RandomizedSearchCV luôn đảm bảo tìm ra nghiệm toàn cục sau 3 lần thử." },
      { key: "D", text: "GridSearchCV chỉ chạy được với Logistic Regression." },
    ],
    correctKeys: ["A"],
    explanation:
      "Không gian siêu tham số thường có 1–2 chiều quyết định phần lớn hiệu năng; lấy mẫu ngẫu nhiên hoặc Bayesian search tiết kiệm thời gian gấp nhiều lần.",
    sourcePath: "03-machine-learning/06-validation-and-tuning/lessons/03-hyperparameter-search.md",
  },
  {
    id: "q-ml-15",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Những mô hình nào dưới đây NHẠY CẢM mạnh với thang đo đặc trưng (cần chuẩn hóa `StandardScaler` / `RobustScaler` trước khi train)? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "K-Nearest Neighbors (KNN) dùng khoảng cách Euclid." },
      { key: "B", text: "Support Vector Machine (SVM) với kernel RBF và Logistic Regression có Regularization." },
      { key: "C", text: "Decision Tree và Random Forest." },
      { key: "D", text: "K-Means Clustering và PCA." },
    ],
    correctKeys: ["A", "B", "D"],
    explanation:
      "Các thuật toán dựa trên khoảng cách, phương sai hoặc phạt độ lớn trọng số (KNN, SVM, Linear/Logistic có L1/L2, K-Means, PCA) đều nhạy thang đo. Các mô hình cây (C) chia theo ngưỡng từng cột nên bất biến với phép co giãn đơn điệu.",
    sourcePath: "03-machine-learning/05-model-families/lessons/04-nearest-neighbors.md",
  },
  {
    id: "q-ml-16",
    stageId: "03-machine-learning",
    stageLabel: "Chặng 3 · Machine Learning",
    type: "written",
    difficulty: "Trung bình",
    prompt:
      "Tự luận: Khi làm Error Analysis (phân tích lỗi) trên tập Validation của một model phân loại văn bản đạt F1 = 0.78, bạn sẽ làm những bước cụ thể nào để quyết định bước cải thiện tiếp theo mang lại lợi ích cao nhất?",
    sampleAnswer:
      "1) Xem Confusion Matrix để biết lớp nào hay bị nhầm lẫn nhất (False Positive hay False Negative chiếm ưu thế). 2) Rút ngẫu nhiên 50–100 mẫu dự đoán sai (đặc biệt những mẫu model rất tự tin nhưng sai) ra đọc trực tiếp và phân nhóm nguyên nhân: nhãn gốc gán sai (label noise), thiếu đặc trưng phân biệt, văn bản quá ngắn/nhiễu, hay lệch phân phối theo nhóm khách hàng. 3) Thống kê tỷ lệ % mỗi nhóm lỗi và ưu tiên sửa nguyên nhân chiếm tỷ trọng lớn nhất trước thay vì đổi thuật toán ngẫu nhiên.",
    rubric: [
      { label: "Kiểm tra Confusion Matrix / phân tích theo lớp và lát cắt (slice)", keywords: ["confusion", "nham", "lop", "slice", "fp", "fn"] },
      { label: "Đọc trực tiếp mẫu sai (50–100 mẫu) và phân nhóm nguyên nhân", keywords: ["doc", "mau sai", "nguyen nhan", "nhom", "phan loai loi"] },
      { label: "Phát hiện label noise / thiếu feature rồi ưu tiên nhóm lỗi lớn nhất", keywords: ["label", "nhan", "feature", "uu tien", "ty trong"] },
    ],
    explanation:
      "Error Analysis là đòn bẩy tăng chất lượng mạnh nhất trong ML thực tế (Data-Centric AI).",
    sourcePath: "03-machine-learning/06-validation-and-tuning/lessons/05-error-analysis.md",
  },

  // ===== CHẶNG 4: DEEP LEARNING (+10 -> 17 câu) =====
  {
    id: "q-dl-07",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Một tầng tuyến tính `nn.Linear(in_features=128, out_features=64, bias=True)` trong PyTorch có tổng cộng bao nhiêu tham số học được?",
    options: [
      { key: "A", text: "192" },
      { key: "B", text: "8.192" },
      { key: "C", text: "8.256" },
      { key: "D", text: "16.384" },
    ],
    correctKeys: ["C"],
    explanation:
      "Trọng số W có 128 × 64 = 8.192 tham số, cộng thêm vector bias 64 phần tử → tổng cộng 8.256 tham số.",
    sourcePath: "04-deep-learning/01-neurons-and-networks/lessons/04-layers-and-parameter-counts.md",
  },
  {
    id: "q-dl-08",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Cơ bản",
    prompt:
      "Trong PyTorch, tensor ảnh RGB một batch gồm 16 ảnh kích thước 224×224 chuẩn hóa theo định dạng chuẩn NCHW có shape là gì?",
    options: [
      { key: "A", text: "(16, 224, 224, 3)" },
      { key: "B", text: "(16, 3, 224, 224)" },
      { key: "C", text: "(3, 16, 224, 224)" },
      { key: "D", text: "(224, 224, 3, 16)" },
    ],
    correctKeys: ["B"],
    explanation:
      "PyTorch dùng quy ước `(Batch, Channels, Height, Width)` = `(N, C, H, W)` nên là `(16, 3, 224, 224)`.",
    sourcePath: "04-deep-learning/05-images-and-cnn/lessons/01-image-to-tensor.md",
  },
  {
    id: "q-dl-09",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Cho feature map đầu vào kích thước 32×32 đi qua lớp `nn.Conv2d(..., kernel_size=3, stride=2, padding=1)`. Kích thước không gian (H, W) đầu ra là bao nhiêu?",
    options: [
      { key: "A", text: "32 × 32" },
      { key: "B", text: "16 × 16" },
      { key: "C", text: "15 × 15" },
      { key: "D", text: "8 × 8" },
    ],
    correctKeys: ["B"],
    explanation:
      "Công thức `floor((W + 2P − K) / S) + 1 = floor((32 + 2 − 3) / 2) + 1 = floor(15.5) + 1 = 16`.",
    sourcePath: "04-deep-learning/05-images-and-cnn/lessons/03-padding-stride-and-pooling.md",
  },
  {
    id: "q-dl-10",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Vì sao Residual Connection (Skip Connection: `y = F(x) + x`) trong ResNet và Transformer lại cho phép huấn luyện mạng sâu hàng trăm tầng?",
    options: [
      { key: "A", text: "Tạo 'đường cao tốc' cho gradient truyền trực tiếp ngược về các tầng đầu mà không bị triệt tiêu dần (Vanishing Gradient)." },
      { key: "B", text: "Giảm số tham số của mạng xuống 0." },
      { key: "C", text: "Thay thế hoàn toàn hàm kích hoạt phi tuyến." },
      { key: "D", text: "Bỏ qua bước cập nhật trọng số của AdamW." },
    ],
    correctKeys: ["A"],
    explanation:
      "Đạo hàm của `F(x) + x` theo `x` là `F'(x) + 1`; số hạng `+ 1` đảm bảo tín hiệu gradient không bị nhân nhỏ dần về 0 qua nhiều lớp.",
    sourcePath: "04-deep-learning/03-autograd-and-training/lessons/01-chain-rule-by-hand.md",
  },
  {
    id: "q-dl-11",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Trong PyTorch `DataLoader`, sự khác biệt quan trọng giữa tập Train và tập Validation/Test là gì?",
    options: [
      { key: "A", text: "Tập Train bật `shuffle=True` để tránh học thuộc thứ tự batch; tập Validation/Test đặt `shuffle=False` để dễ đối chiếu dự đoán từng mẫu." },
      { key: "B", text: "Tập Validation phải luôn có `batch_size=1`." },
      { key: "C", text: "Tập Train bắt buộc tắt `shuffle`." },
      { key: "D", text: "Không có gì khác nhau." },
    ],
    correctKeys: ["A"],
    explanation:
      "Shuffle ở Train phá vỡ tương quan giữa các mẫu liên tiếp, giúp ước lượng gradient ít lệch hơn; giữ thứ tự ở Val/Test hỗ trợ error analysis và tái lập.",
    sourcePath: "04-deep-learning/02-tensors-and-pytorch/lessons/05-dataset-and-dataloader.md",
  },
  {
    id: "q-dl-12",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Khi lưu checkpoint PyTorch để mang đi phục vụ production an toàn, cách làm chuẩn được khuyến nghị là gì?",
    options: [
      { key: "A", text: "Dùng `torch.save(model, 'full.pt')` (pickle toàn bộ class object)." },
      { key: "B", text: "Lưu `model.state_dict()` (chỉ trọng số) cùng metadata phiên bản/nhãn/tiền xử lý (JSON hoặc dict), và nạp bằng `weights_only=True`." },
      { key: "C", text: "Chỉ in trọng số ra file `.txt`." },
      { key: "D", text: "Không cần lưu ánh xạ `class_names` hay `mean/std` vì code luôn nhớ." },
    ],
    correctKeys: ["B"],
    explanation:
      "Lưu `state_dict()` không bị gãy khi đổi cấu trúc thư mục code và tránh rủi ro thực thi mã độc từ `pickle` khi dùng `weights_only=True`.",
    sourcePath: "04-deep-learning/07-image-project/lessons/05-artifacts-and-reloading.md",
  },
  {
    id: "q-dl-13",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "single",
    difficulty: "Trung bình",
    prompt:
      "Optimizer AdamW khác Adam cổ điển ở điểm mấu chốt nào khiến nó trở thành mặc định cho Transformer và Vision hiện đại?",
    options: [
      { key: "A", text: "Tách Weight Decay ra khỏi bước tính moment thích nghi (decoupled weight decay) giúp regularization hoạt động nhất quán hơn." },
      { key: "B", text: "Không cần chọn learning rate." },
      { key: "C", text: "Không dùng momentum nên tiết kiệm 100% RAM." },
      { key: "D", text: "Chỉ chạy được trên CPU." },
    ],
    correctKeys: ["A"],
    explanation:
      "Trong Adam cũ, L2 penalty bị chia lại bởi căn phương sai gradient làm hiệu ứng regularization méo mó; AdamW tách weight decay trực tiếp vào bước cập nhật trọng số.",
    sourcePath: "04-deep-learning/04-validation-and-debugging/lessons/04-regularization-and-learning-rate.md",
  },
  {
    id: "q-dl-14",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Khi gặp lỗi `CUDA Out of Memory (OOM)` lúc huấn luyện mạng Deep Learning trên GPU, những cách xử lý thực tế nào giúp giải quyết ngay? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Giảm `batch_size` kết hợp Gradient Accumulation để giữ nguyên kích thước batch hiệu dụng." },
      { key: "B", text: "Bật Mixed Precision Training (`torch.amp.autocast` / bf16 / fp16) và Gradient Checkpointing." },
      { key: "C", text: "Kiểm tra xem có giữ nguyên tensor kèm đồ thị tính toán (`losses.append(loss)` thay vì `loss.item()`) gây rò rỉ VRAM không." },
      { key: "D", text: "Tăng `batch_size` gấp 4 lần để GPU làm xong nhanh hơn." },
    ],
    correctKeys: ["A", "B", "C"],
    explanation:
      "Lưu `loss` thay vì `loss.item()` là nguyên nhân rò rỉ VRAM cực phổ biến. Giảm batch + gradient accumulation + AMP là bộ ba tối ưu VRAM chuẩn.",
    sourcePath: "04-deep-learning/04-validation-and-debugging/lessons/05-device-memory-and-reproducibility.md",
  },
  {
    id: "q-dl-15",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "multi",
    difficulty: "Trung bình",
    prompt:
      "Khi đưa model phân loại ảnh PyTorch ra thành API upload ảnh cho người dùng thật, cần kiểm tra và bảo vệ những gì ở tầng đầu vào? (Chọn tất cả đáp án đúng)",
    options: [
      { key: "A", text: "Giới hạn dung lượng file tối đa (ví dụ ≤ 10 MB) và kích thước ảnh (chống bom giải nén Decompression Bomb)." },
      { key: "B", text: "Kiểm tra định dạng file thật (magic bytes / Pillow verify) và ép chuyển về hệ màu RGB (xử lý ảnh RGBA/Grayscale/EXIF xoay)." },
      { key: "C", text: "Dùng chính xác cùng pipeline tiền xử lý (`resize`, `mean/std`) đã dùng lúc validation (Training-Serving Consistency)." },
      { key: "D", text: "Tự động lưu ảnh upload ra đường dẫn do người dùng gửi nguyên văn mà không lọc ký tự `../`." },
    ],
    correctKeys: ["A", "B", "C"],
    explanation:
      "D là lỗ hổng Path Traversal nghiêm trọng. A, B, C đảm bảo API ảnh an toàn và không bị sai lệch kết quả giữa offline và production.",
    sourcePath: "04-deep-learning/08-serving-and-next-steps/lessons/02-input-errors-and-limits.md",
  },
  {
    id: "q-dl-16",
    stageId: "04-deep-learning",
    stageLabel: "Chặng 4 · Deep Learning",
    type: "written",
    difficulty: "Nâng cao",
    prompt:
      "Tự luận: Khi fine-tune mô hình nhận diện ảnh pretrained (như MobileNetV3 / ResNet) cho bài toán kiểm duyệt ảnh 5 lớp, hãy nêu quy trình 2 giai đoạn (Warm-up head → Unfreeze) và vì sao không nên mở băng toàn bộ backbone với learning rate lớn ngay từ epoch 1.",
    sampleAnswer:
      "Giai đoạn 1: Đóng băng toàn bộ backbone pretrained, chỉ train tầng classification head khởi tạo ngẫu nhiên vài epoch để trọng số head ổn định. Nếu mở băng toàn bộ với LR lớn ngay từ đầu, gradient nhiễu rất lớn từ head ngẫu nhiên sẽ phá hỏng các bộ lọc đặc trưng thị giác quý giá mà backbone đã học từ hàng triệu ảnh (catastrophic forgetting). Giai đoạn 2: Mở băng 1–2 block cuối (hoặc toàn bộ) với learning rate nhỏ hơn 10× (discriminative LR) + cosine scheduler và early stopping theo Val F1.",
    rubric: [
      { label: "Giai đoạn 1 đóng băng backbone, chỉ train head mới trước", keywords: ["dong bang", "freeze", "head", "backbone"] },
      { label: "Tránh gradient lớn từ head ngẫu nhiên phá hỏng trọng số pretrained", keywords: ["gradient", "pha hong", "ngau nhien", "forgetting", "pretrained"] },
      { label: "Giai đoạn 2 mở băng một phần với learning rate nhỏ hơn", keywords: ["unfreeze", "mo bang", "learning rate nho", "lr nho", "early stopping"] },
    ],
    explanation:
      "Chiến lược 2 giai đoạn này giúp hội tụ nhanh, ổn định và đạt độ chính xác cao hơn hẳn trên tập dữ liệu thực tế cỡ vừa/nhỏ.",
    sourcePath: "04-deep-learning/06-transfer-learning/lessons/04-fine-tuning-and-unfreezing.md",
  },
];
