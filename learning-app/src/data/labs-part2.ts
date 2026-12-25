import type { ModuleLab } from "./module-labs";

/** Thử thách thực hành cho Chặng 03 (Machine Learning) và Chặng 04 (Deep Learning). */
export const LABS_PART2: ModuleLab[] = [
  // ==================== CHẶNG 03: MACHINE LEARNING ====================
  {
    key: "03-machine-learning/01-foundations",
    summary: "Hiểu cấu trúc đặc trưng X, nhãn y và kiểm tra độ chính xác của mô hình dự đoán đầu tiên.",
    challenges: [
      {
        id: "ml-01-1",
        title: "Tách cột đặc trưng X và nhãn y",
        scenario: "Từ danh sách bản ghi dict, tách riêng danh sách đặc trưng `X` (bỏ cột `target` và `id`) và danh sách nhãn `y`.",
        examples: [
          { input: 'split_xy([{"id":1,"age":20,"score":8,"pass":1}], "pass")', output: "([[20, 8]], [1])" },
        ],
        starterCode: `def split_xy(rows, target_col):
    X, y = [], []
    # Với mỗi bản ghi, bỏ khóa "id" và target_col khi gom vào X
    return X, y`,
        hint: "`feats = [v for k, v in row.items() if k not in ('id', target_col)]`.",
        solutionCode: `def split_xy(rows, target_col):
    X, y = [], []
    for row in rows:
        X.append([v for k, v in row.items() if k not in ("id", target_col)])
        y.append(row[target_col])
    return X, y`,
        explanation: [
          "Luôn loại bỏ cột định danh (`id`) khỏi tập đặc trưng `X` để model không học thuộc mã số vô nghĩa.",
        ],
        tests: [
          { label: "Tách đúng X (bỏ id & target) và y", check: 'split_xy([{"id":1,"age":20,"score":8,"pass":1}], "pass") == ([[20, 8]], [1])' },
          { label: "Nhiều dòng giữ đúng số lượng mẫu", check: 'len(split_xy([{"id":1,"a":2,"y":0},{"id":2,"a":5,"y":1}], "y")[1]) == 2' },
        ],
      },
      {
        id: "ml-01-2",
        title: "Tính Accuracy cơ bản",
        scenario: "Tính tỷ lệ dự đoán đúng giữa `y_true` và `y_pred`.",
        examples: [
          { input: "accuracy([1, 0, 1, 1], [1, 0, 0, 1])", output: "0.75" },
        ],
        starterCode: `def accuracy(y_true, y_pred):
    # Đếm số vị trí a == b rồi chia cho tổng số phần tử
    return 0.0`,
        hint: "`sum(a == b for a, b in zip(y_true, y_pred)) / len(y_true)`.",
        solutionCode: `def accuracy(y_true, y_pred):
    if not y_true:
        return 0.0
    correct = sum(1 for a, b in zip(y_true, y_pred) if a == b)
    return correct / len(y_true)`,
        explanation: [
          "Accuracy dễ hiểu nhất cho tập cân bằng, nhưng nhớ luôn kiểm tra thêm Precision/Recall khi lệch lớp.",
        ],
        tests: [
          { label: "Đúng 3/4 mẫu -> 0.75", check: "_ai_math.isclose(accuracy([1, 0, 1, 1], [1, 0, 0, 1]), 0.75)" },
          { label: "Đúng toàn bộ -> 1.0", check: "_ai_math.isclose(accuracy([0, 1], [0, 1]), 1.0)" },
        ],
      },
    ],
  },
  {
    key: "03-machine-learning/02-data-and-splitting",
    summary: "Chia dữ liệu theo mốc thời gian và chuẩn hóa không rò rỉ (Zero Data Leakage).",
    challenges: [
      {
        id: "ml-02-1",
        title: "Chia tập theo thời gian (Time Split)",
        scenario: "Sắp xếp các bản ghi theo trường `day` tăng dần rồi chia thành `(train, test)` theo tỷ lệ `train_ratio` (không trộn ngẫu nhiên).",
        examples: [
          { input: 'time_split([{"day":3},{"day":1},{"day":2},{"day":4}], 0.75)', output: '([{"day":1},{"day":2},{"day":3}], [{"day":4}])' },
        ],
        starterCode: `def time_split(rows, train_ratio=0.8):
    # Sắp xếp theo r["day"], cắt tại chỉ số int(len(ordered) * train_ratio)
    return [], []`,
        hint: "`ordered = sorted(rows, key=lambda r: r['day']); cut = int(len(ordered) * train_ratio); return ordered[:cut], ordered[cut:]`.",
        solutionCode: `def time_split(rows, train_ratio=0.8):
    ordered = sorted(rows, key=lambda r: r["day"])
    cut = int(len(ordered) * train_ratio)
    return ordered[:cut], ordered[cut:]`,
        explanation: [
          "Dữ liệu thời gian luôn phải train trên quá khứ và test trên tương lai để tránh rò rỉ thông tin (temporal leakage).",
        ],
        tests: [
          { label: "Sắp xếp ngày tăng dần và chia 3 train / 1 test", check: 'time_split([{"day":3},{"day":1},{"day":2},{"day":4}], 0.75) == ([{"day":1},{"day":2},{"day":3}], [{"day":4}])' },
          { label: "Ngày lớn nhất ở train nhỏ hơn ngày nhỏ nhất ở test", check: '(lambda tr, te: tr[-1]["day"] < te[0]["day"])(*time_split([{"day":5},{"day":1},{"day":3},{"day":2}], 0.5))' },
        ],
      },
      {
        id: "ml-02-2",
        title: "Chuẩn hóa không Leakage (Fit trên Train)",
        scenario: "Tính `mean` và `std` CHỈ trên `train_vals`, rồi dùng đúng cặp thông số đó chuẩn hóa cả `train_vals` lẫn `test_vals`.",
        examples: [
          { input: "scale_without_leakage([10, 20], [30])", output: "([-1.0, 1.0], [3.0])" },
        ],
        starterCode: `import math

def scale_without_leakage(train_vals, test_vals):
    # Bước 1: Tính mean, std CHỈ từ train_vals
    # Bước 2: Biến đổi cả train_vals và test_vals theo (mean, std) đó
    return [], []`,
        hint: "Tính `mean`, `std` từ `train_vals`; nếu `std == 0` trả toàn 0.0.",
        solutionCode: `import math

def scale_without_leakage(train_vals, test_vals):
    mean = sum(train_vals) / len(train_vals)
    std = math.sqrt(sum((x - mean) ** 2 for x in train_vals) / len(train_vals))
    if std == 0:
        return [0.0] * len(train_vals), [0.0] * len(test_vals)
    tr = [(x - mean) / std for x in train_vals]
    te = [(x - mean) / std for x in test_vals]
    return tr, te`,
        explanation: [
          "Tuyệt đối không gộp `test_vals` vào tính `mean`/`std`, vì lúc chạy thật hệ thống không bao giờ biết trước tương lai.",
        ],
        tests: [
          { label: "Fit trên [10, 20] -> test [30] thành [3.0]", check: "all(_ai_math.isclose(a,b) for a,b in zip(scale_without_leakage([10, 20], [30])[1], [3.0]))" },
          { label: "Train [10, 20] thành [-1.0, 1.0]", check: "all(_ai_math.isclose(a,b) for a,b in zip(scale_without_leakage([10, 20], [30])[0], [-1.0, 1.0]))" },
        ],
      },
    ],
  },
  {
    key: "03-machine-learning/03-regression",
    summary: "Đo sai số hồi quy (MAE, RMSE, R²) và so sánh với Baseline trung bình.",
    challenges: [
      {
        id: "ml-03-1",
        title: "Tính MAE và RMSE cho bài toán dự đoán giá",
        scenario: "Trả về tuple `(mae, rmse)` giữa `y_true` và `y_pred`.",
        examples: [
          { input: "regression_errors([10, 20], [12, 16])", output: "(3.0, 3.1623)" },
        ],
        starterCode: `import math

def regression_errors(y_true, y_pred):
    # MAE = trung bình |y - p|
    # RMSE = căn bậc hai của trung bình (y - p)^2
    return 0.0, 0.0`,
        hint: "`mae = sum(abs(y-p) ...)/n`, `rmse = math.sqrt(sum((y-p)**2 ...)/n)`.",
        solutionCode: `import math

def regression_errors(y_true, y_pred):
    n = len(y_true)
    mae = sum(abs(y - p) for y, p in zip(y_true, y_pred)) / n
    rmse = math.sqrt(sum((y - p) ** 2 for y, p in zip(y_true, y_pred)) / n)
    return mae, rmse`,
        explanation: [
          "RMSE luôn lớn hơn hoặc bằng MAE; khoảng cách giữa RMSE và MAE càng lớn chứng tỏ có vài dự đoán sai rất nặng.",
        ],
        tests: [
          { label: "MAE([10, 20], [12, 16]) = 3.0", check: "_ai_math.isclose(regression_errors([10, 20], [12, 16])[0], 3.0)" },
          { label: "RMSE([10, 20], [12, 16]) = sqrt(10)", check: "_ai_math.isclose(regression_errors([10, 20], [12, 16])[1], _ai_math.sqrt(10))" },
        ],
      },
      {
        id: "ml-03-2",
        title: "Tính hệ số R² so với Baseline trung bình",
        scenario: "Tính `R² = 1 - SS_res / SS_tot`, trong đó `SS_res = Σ(y - p)²` và `SS_tot = Σ(y - mean(y))²`.",
        examples: [
          { input: "r2_score([1, 2, 3], [1, 2, 3])", output: "1.0" },
          { input: "r2_score([1, 2, 3], [2, 2, 2])", output: "0.0", note: "Bằng đúng baseline trung bình" },
        ],
        starterCode: `def r2_score(y_true, y_pred):
    mean_y = sum(y_true) / len(y_true)
    # Tính ss_res và ss_tot
    return 0.0`,
        hint: "`return 1 - ss_res / ss_tot` (nếu `ss_tot == 0` trả 0.0).",
        solutionCode: `def r2_score(y_true, y_pred):
    mean_y = sum(y_true) / len(y_true)
    ss_res = sum((y - p) ** 2 for y, p in zip(y_true, y_pred))
    ss_tot = sum((y - mean_y) ** 2 for y in y_true)
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0`,
        explanation: [
          "R² = 0 nghĩa là model chỉ ngang đoán giá trị trung bình; R² < 0 nghĩa là còn tệ hơn cả đoán trung bình!",
        ],
        tests: [
          { label: "Dự đoán hoàn hảo -> R² = 1.0", check: "_ai_math.isclose(r2_score([1, 2, 3], [1, 2, 3]), 1.0)" },
          { label: "Đoán trung bình [2, 2, 2] -> R² = 0.0", check: "_ai_math.isclose(r2_score([1, 2, 3], [2, 2, 2]), 0.0)" },
        ],
      },
    ],
  },
  {
    key: "03-machine-learning/04-classification",
    summary: "Tính Precision, Recall, F1 và áp dụng ngưỡng quyết định (Threshold Tuning).",
    challenges: [
      {
        id: "ml-04-1",
        title: "Tính Precision, Recall và F1",
        scenario: "Từ nhãn nhị phân `y_true` và `y_pred` (0/1), trả về dict `{'precision', 'recall', 'f1'}` cho lớp dương `1`.",
        examples: [
          { input: "prf1([1, 1, 0, 0], [1, 0, 1, 0])", output: '{"precision": 0.5, "recall": 0.5, "f1": 0.5}' },
        ],
        starterCode: `def prf1(y_true, y_pred):
    # Đếm tp, fp, fn rồi tính precision, recall, f1 (tránh chia 0)
    return {"precision": 0.0, "recall": 0.0, "f1": 0.0}`,
        hint: "`tp = sum(y==1 and p==1 ...)`; `precision = tp/(tp+fp)` nếu mẫu > 0.",
        solutionCode: `def prf1(y_true, y_pred):
    tp = sum(1 for y, p in zip(y_true, y_pred) if y == 1 and p == 1)
    fp = sum(1 for y, p in zip(y_true, y_pred) if y == 0 and p == 1)
    fn = sum(1 for y, p in zip(y_true, y_pred) if y == 1 and p == 0)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}`,
        explanation: [
          "Precision = độ chính xác trong số báo dương; Recall = tỷ lệ bắt trúng ca dương thật; F1 = trung bình điều hòa hai chỉ số.",
        ],
        tests: [
          { label: "TP=1, FP=1, FN=1 -> P=R=F1=0.5", check: 'prf1([1, 1, 0, 0], [1, 0, 1, 0]) == {"precision": 0.5, "recall": 0.5, "f1": 0.5}' },
          { label: "Không báo dương nào -> không chia cho 0", check: 'prf1([1, 0], [0, 0])["f1"] == 0.0' },
        ],
      },
      {
        id: "ml-04-2",
        title: "Áp ngưỡng xác suất (Threshold)",
        scenario: "Chuyển danh sách xác suất `probs` thành nhãn `1` nếu `p >= threshold`, ngược lại `0`.",
        examples: [
          { input: "apply_threshold([0.2, 0.7, 0.85], 0.7)", output: "[0, 1, 1]" },
        ],
        starterCode: `def apply_threshold(probs, threshold=0.5):
    # Trả về list 0/1 theo điều kiện p >= threshold
    return []`,
        hint: "`return [1 if p >= threshold else 0 for p in probs]`.",
        solutionCode: `def apply_threshold(probs, threshold=0.5):
    return [1 if p >= threshold else 0 for p in probs]`,
        explanation: [
          "Đổi ngưỡng từ 0.5 sang 0.75 (ưu tiên Precision) hay 0.25 (ưu tiên Recall) là cách tối ưu trực tiếp cho nghiệp vụ.",
        ],
        tests: [
          { label: "Ngưỡng 0.7 trên [0.2, 0.7, 0.85] -> [0, 1, 1]", check: "apply_threshold([0.2, 0.7, 0.85], 0.7) == [0, 1, 1]" },
          { label: "Ngưỡng 0.9 -> [0, 0, 0]", check: "apply_threshold([0.2, 0.7, 0.85], 0.9) == [0, 0, 0]" },
        ],
      },
    ],
  },
  {
    key: "03-machine-learning/05-model-families",
    summary: "Hiểu bản chất biểu quyết đa số (Random Forest / Ensemble) và láng giềng gần nhất (KNN).",
    challenges: [
      {
        id: "ml-05-1",
        title: "Biểu quyết đa số (Majority Voting)",
        scenario: "Cho dự đoán của nhiều cây quyết định cho cùng một mẫu (ví dụ `[1, 0, 1, 1, 0]`). Trả về nhãn xuất hiện nhiều nhất.",
        examples: [
          { input: "majority_vote([1, 0, 1, 1, 0])", output: "1" },
        ],
        starterCode: `from collections import Counter

def majority_vote(predictions):
    # Dùng Counter(predictions).most_common(1)
    return None`,
        hint: "`Counter(predictions).most_common(1)[0][0]`.",
        solutionCode: `from collections import Counter

def majority_vote(predictions):
    return Counter(predictions).most_common(1)[0][0]`,
        explanation: [
          "Random Forest kết hợp dự đoán của hàng trăm cây độc lập bằng biểu quyết đa số để giảm phương sai (variance).",
        ],
        tests: [
          { label: "[1, 0, 1, 1, 0] -> 1", check: "majority_vote([1, 0, 1, 1, 0]) == 1" },
          { label: "Nhãn chuỗi ['spam','ham','ham'] -> 'ham'", check: 'majority_vote(["spam", "ham", "ham"]) == "ham"' },
        ],
      },
      {
        id: "ml-05-2",
        title: "Dự đoán 1-NN (Láng giềng gần nhất)",
        scenario: "Cho danh sách mẫu huấn luyện `[(x_i, label_i), ...]` trên trục 1D và điểm mới `q`. Trả về nhãn của điểm gần `q` nhất.",
        examples: [
          { input: 'nearest_label([(10, "thấp"), (50, "cao")], 42)', output: '"cao"' },
        ],
        starterCode: `def nearest_label(train_points, query):
    # Tìm phần tử (x, label) có abs(x - query) nhỏ nhất
    return None`,
        hint: "`min(train_points, key=lambda item: abs(item[0] - query))[1]`.",
        solutionCode: `def nearest_label(train_points, query):
    best = min(train_points, key=lambda item: abs(item[0] - query))
    return best[1]`,
        explanation: [
          "KNN không học công thức trước mà dự đoán trực tiếp dựa trên khoảng cách tới các mẫu lân cận.",
        ],
        tests: [
          { label: "42 gần 50 hơn 10 -> 'cao'", check: 'nearest_label([(10, "thấp"), (50, "cao")], 42) == "cao"' },
          { label: "15 gần 10 hơn 50 -> 'thấp'", check: 'nearest_label([(10, "thấp"), (50, "cao")], 15) == "thấp"' },
        ],
      },
    ],
  },
  {
    key: "03-machine-learning/06-validation-and-tuning",
    summary: "Chẩn đoán Overfit/Underfit tự động từ điểm Train/Val và chọn cấu hình tốt nhất.",
    challenges: [
      {
        id: "ml-06-1",
        title: "Chẩn đoán Underfit / Overfit / Tốt",
        scenario: "Nếu `train_score < 0.7` trả `'underfit'`; nếu `train_score - val_score > 0.15` trả `'overfit'`; ngược lại trả `'balanced'`.",
        examples: [
          { input: "diagnose_fit(0.98, 0.65)", output: '"overfit"' },
          { input: "diagnose_fit(0.55, 0.52)", output: '"underfit"' },
        ],
        starterCode: `def diagnose_fit(train_score, val_score):
    # Viết 3 nhánh kiểm tra theo đề bài
    return "balanced"`,
        hint: "Kiểm tra `train_score < 0.7` trước, sau đó `train_score - val_score > 0.15`.",
        solutionCode: `def diagnose_fit(train_score, val_score):
    if train_score < 0.7:
        return "underfit"
    if train_score - val_score > 0.15:
        return "overfit"
    return "balanced"`,
        explanation: [
          "Đọc nhanh khoảng cách giữa Train và Validation giúp chọn đúng cách sửa (tăng sức mạnh vs tăng regularization).",
        ],
        tests: [
          { label: "Train 0.98, Val 0.65 -> overfit", check: 'diagnose_fit(0.98, 0.65) == "overfit"' },
          { label: "Train 0.55, Val 0.52 -> underfit", check: 'diagnose_fit(0.55, 0.52) == "underfit"' },
          { label: "Train 0.88, Val 0.84 -> balanced", check: 'diagnose_fit(0.88, 0.84) == "balanced"' },
        ],
      },
      {
        id: "ml-06-2",
        title: "Chọn mô hình tốt nhất theo điểm CV trung bình",
        scenario: "Cho dict `{tên_model: [điểm_các_fold]}`. Trả về tên model có điểm trung bình cao nhất.",
        examples: [
          { input: 'best_cv_model({"lr":[0.8,0.82],"rf":[0.85,0.87]})', output: '"rf"' },
        ],
        starterCode: `def best_cv_model(cv_results):
    # Tìm key có sum(scores) / len(scores) lớn nhất
    return ""`,
        hint: "`max(cv_results, key=lambda k: sum(cv_results[k]) / len(cv_results[k]))`.",
        solutionCode: `def best_cv_model(cv_results):
    return max(cv_results, key=lambda name: sum(cv_results[name]) / len(cv_results[name]))`,
        explanation: [
          "Đánh giá trung bình qua nhiều fold (K-Fold CV) tránh may rủi do một lần chia ngẫu nhiên.",
        ],
        tests: [
          { label: "Chọn 'rf' (0.86 > 0.81)", check: 'best_cv_model({"lr":[0.8,0.82],"rf":[0.85,0.87]}) == "rf"' },
          { label: "Chọn 'gbdt' khi điểm cao nhất", check: 'best_cv_model({"a":[0.7],"gbdt":[0.91,0.89]}) == "gbdt"' },
        ],
      },
    ],
  },
  {
    key: "03-machine-learning/07-unsupervised-learning",
    summary: "Thực hành gán cụm gần tâm nhất (bước cốt lõi của K-Means) và tính tỷ lệ phương sai PCA.",
    challenges: [
      {
        id: "ml-07-1",
        title: "Gán mỗi điểm về tâm cụm gần nhất (K-Means Step)",
        scenario: "Cho 1 điểm `point = (x, y)` và danh sách các tâm cụm `centroids`. Trả về chỉ số `0, 1, ...` của tâm cụm gần nhất.",
        examples: [
          { input: "assign_cluster((1, 1), [(0, 0), (10, 10)])", output: "0" },
        ],
        starterCode: `def assign_cluster(point, centroids):
    # Tính khoảng cách bình phương (px-cx)^2 + (py-cy)^2 và trả index nhỏ nhất
    return 0`,
        hint: "`min(range(len(centroids)), key=lambda i: (point[0]-centroids[i][0])**2 + (point[1]-centroids[i][1])**2)`.",
        solutionCode: `def assign_cluster(point, centroids):
    return min(
        range(len(centroids)),
        key=lambda i: (point[0] - centroids[i][0]) ** 2 + (point[1] - centroids[i][1]) ** 2,
    )`,
        explanation: [
          "Không cần lấy căn bậc hai khi chỉ so sánh khoảng cách — vừa nhanh hơn vừa cho cùng kết quả.",
        ],
        tests: [
          { label: "(1, 1) gần tâm 0 (0,0)", check: "assign_cluster((1, 1), [(0, 0), (10, 10)]) == 0" },
          { label: "(9, 8) gần tâm 1 (10,10)", check: "assign_cluster((9, 8), [(0, 0), (10, 10)]) == 1" },
        ],
      },
      {
        id: "ml-07-2",
        title: "Chọn số chiều PCA đạt 95% phương sai",
        scenario: "Cho danh sách tỷ lệ phương sai giải thích giảm dần `ratios` (tổng = 1.0). Trả về số thành phần tối thiểu để tổng tích lũy `>= target`.",
        examples: [
          { input: "pca_components_needed([0.6, 0.25, 0.1, 0.05], 0.9)", output: "3" },
        ],
        starterCode: `def pca_components_needed(ratios, target=0.95):
    # Cộng dồn từng tỷ lệ cho tới khi >= target
    return len(ratios)`,
        hint: "Duyệt `enumerate(ratios, 1)`, cộng dồn `acc += r`, nếu `acc >= target` thì `return k`.",
        solutionCode: `def pca_components_needed(ratios, target=0.95):
    acc = 0.0
    for k, r in enumerate(ratios, 1):
        acc += r
        if acc >= target:
            return k
    return len(ratios)`,
        explanation: [
          "Đây là cách thực tế chọn `n_components` trong PCA để giảm chiều mà vẫn giữ 90–95% thông tin.",
        ],
        tests: [
          { label: "[0.6, 0.25, 0.1, 0.05] đạt 90% ở k=3", check: "pca_components_needed([0.6, 0.25, 0.1, 0.05], 0.9) == 3" },
          { label: "Đạt 50% ngay ở thành phần đầu k=1", check: "pca_components_needed([0.6, 0.4], 0.5) == 1" },
        ],
      },
    ],
  },
  {
    key: "03-machine-learning/08-project-and-api",
    summary: "Kiểm tra tương thích schema đầu vào của API phục vụ mô hình ML.",
    challenges: [
      {
        id: "ml-08-1",
        title: "Kiểm tra thiếu cột trước khi gọi model.predict",
        scenario: "Cho payload dict từ client và danh sách cột bắt buộc `required_cols`. Trả về danh sách các cột bị thiếu (đã sắp xếp).",
        examples: [
          { input: 'missing_features({"age":25}, ["age","income","city"])', output: '["city", "income"]' },
        ],
        starterCode: `def missing_features(payload, required_cols):
    # Tìm các cột trong required_cols không có trong payload hoặc có giá trị None
    return []`,
        hint: "`sorted(c for c in required_cols if c not in payload or payload[c] is None)`.",
        solutionCode: `def missing_features(payload, required_cols):
    return sorted(c for c in required_cols if c not in payload or payload[c] is None)`,
        explanation: [
          "Kiểm tra thiếu trường rõ ràng giúp API trả HTTP 422 kèm tên cột thiếu thay vì crash 500 trong scikit-learn.",
        ],
        tests: [
          { label: "Bắt đủ 2 cột thiếu", check: 'missing_features({"age":25}, ["age","income","city"]) == ["city", "income"]' },
          { label: "Đủ cột hợp lệ -> []", check: 'missing_features({"a":1,"b":2}, ["a","b"]) == []' },
        ],
      },
      {
        id: "ml-08-2",
        title: "Tạo Model Card tóm tắt phiên bản",
        scenario: "Kiểm tra xem `metrics['f1'] >= min_f1` để gắn trường `approved: True/False` vào dict model card.",
        examples: [
          { input: 'build_model_card("v1.2", {"f1": 0.86}, 0.8)', output: '{"version":"v1.2","f1":0.86,"approved":True}' },
        ],
        starterCode: `def build_model_card(version, metrics, min_f1=0.8):
    # Trả về dict gồm version, f1, approved
    return {}`,
        hint: "`f1 = metrics.get('f1', 0.0); return {'version': version, 'f1': f1, 'approved': f1 >= min_f1}`.",
        solutionCode: `def build_model_card(version, metrics, min_f1=0.8):
    f1 = metrics.get("f1", 0.0)
    return {"version": version, "f1": f1, "approved": f1 >= min_f1}`,
        explanation: [
          "Đóng dấu phiên bản + ngưỡng duyệt tự động giúp không bao giờ đưa nhầm model kém lên production.",
        ],
        tests: [
          { label: "F1 0.86 >= 0.8 -> approved=True", check: 'build_model_card("v1.2", {"f1": 0.86}, 0.8)["approved"] is True' },
          { label: "F1 0.72 < 0.8 -> approved=False", check: 'build_model_card("v1.3", {"f1": 0.72}, 0.8)["approved"] is False' },
        ],
      },
    ],
  },

  // ==================== CHẶNG 04: DEEP LEARNING ====================
  {
    key: "04-deep-learning/01-neurons-and-networks",
    summary: "Cài đặt hàm kích hoạt ReLU/Sigmoid và đếm số tham số tầng Linear.",
    challenges: [
      {
        id: "dl-01-1",
        title: "Cài đặt hàm kích hoạt ReLU & Sigmoid",
        scenario: "Viết hàm `relu(x)` trả `max(0.0, x)` và `sigmoid(x)` trả `1 / (1 + e^(-x))`.",
        examples: [
          { input: "relu(-3.5), relu(2.0)", output: "(0.0, 2.0)" },
          { input: "sigmoid(0.0)", output: "0.5" },
        ],
        starterCode: `import math

def relu(x):
    return 0.0

def sigmoid(x):
    return 0.0`,
        hint: "`relu(x) = max(0.0, float(x))`, `sigmoid(x) = 1.0 / (1.0 + math.exp(-x))`.",
        solutionCode: `import math

def relu(x):
    return max(0.0, float(x))

def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))`,
        explanation: [
          "ReLU giữ nguyên miền dương (tránh bão hòa gradient), còn Sigmoid ép mọi số thực vào xác suất (0, 1).",
        ],
        tests: [
          { label: "ReLU(-3.5)=0 và ReLU(2.0)=2.0", check: "relu(-3.5) == 0.0 and relu(2.0) == 2.0" },
          { label: "Sigmoid(0.0) = 0.5", check: "_ai_math.isclose(sigmoid(0.0), 0.5)" },
          { label: "Sigmoid(10) gần 1.0", check: "sigmoid(10) > 0.999" },
        ],
      },
      {
        id: "dl-01-2",
        title: "Đếm số tham số tầng nn.Linear",
        scenario: "Tính tổng số tham số học được của tầng tuyến tính `(in_features, out_features)` có hoặc không có `bias`.",
        examples: [
          { input: "linear_params(128, 64, bias=True)", output: "8256" },
          { input: "linear_params(128, 64, bias=False)", output: "8192" },
        ],
        starterCode: `def linear_params(in_features, out_features, bias=True):
    # Số trọng số W + số phần tử bias (nếu bias=True)
    return 0`,
        hint: "`in_features * out_features + (out_features if bias else 0)`.",
        solutionCode: `def linear_params(in_features, out_features, bias=True):
    return in_features * out_features + (out_features if bias else 0)`,
        explanation: [
          "Biết tính nhanh số tham số giúp bạn ước lượng chính xác RAM/VRAM mô hình trước khi train.",
        ],
        tests: [
          { label: "128 -> 64 có bias = 8.256", check: "linear_params(128, 64, True) == 8256" },
          { label: "128 -> 64 không bias = 8.192", check: "linear_params(128, 64, False) == 8192" },
        ],
      },
    ],
  },
  {
    key: "04-deep-learning/02-tensors-and-pytorch",
    summary: "Thao tác shape tensor và phép nhân ma trận batch — kỹ năng tránh 90% lỗi runtime PyTorch.",
    challenges: [
      {
        id: "dl-02-1",
        title: "Kiểm tra shape đầu ra phép nhân ma trận",
        scenario: "Cho shape hai ma trận `shape_a = (m, k1)` và `shape_b = (k2, n)`. Trả về tuple `(m, n)` nếu nhân được, ngược lại ném `ValueError`.",
        examples: [
          { input: "matmul_shape((32, 128), (128, 64))", output: "(32, 64)" },
        ],
        starterCode: `def matmul_shape(shape_a, shape_b):
    m, k1 = shape_a
    k2, n = shape_b
    # Nếu k1 != k2 thì raise ValueError
    return (m, n)`,
        hint: "`if k1 != k2: raise ValueError(...)` rồi trả `(m, n)`.",
        solutionCode: `def matmul_shape(shape_a, shape_b):
    m, k1 = shape_a
    k2, n = shape_b
    if k1 != k2:
        raise ValueError(f"Lệch chiều trong: {k1} != {k2}")
    return (m, n)`,
        explanation: [
          "Chiều cột của ma trận trái phải khớp chiều hàng của ma trận phải — quy tắc vàng khi đọc kiến trúc neural.",
        ],
        tests: [
          { label: "(32, 128) @ (128, 64) -> (32, 64)", check: "matmul_shape((32, 128), (128, 64)) == (32, 64)" },
          { label: "Lệch chiều báo ValueError", check: "(lambda f: (exec('try:\\n f()\\n _r=False\\nexcept ValueError:\\n _r=True', ns:={'f':f}) or ns['_r']))(lambda: matmul_shape((32, 64), (128, 10)))" },
        ],
      },
      {
        id: "dl-02-2",
        title: "Chia dữ liệu thành các Mini-Batch",
        scenario: "Chia danh sách `items` thành các batch con kích thước `batch_size` (batch cuối có thể nhỏ hơn nếu không chia hết).",
        examples: [
          { input: "make_batches([1, 2, 3, 4, 5], 2)", output: "[[1, 2], [3, 4], [5]]" },
        ],
        starterCode: `def make_batches(items, batch_size):
    # Dùng range(0, len(items), batch_size) để cắt từng lát
    return []`,
        hint: "`[items[i : i + batch_size] for i in range(0, len(items), batch_size)]`.",
        solutionCode: `def make_batches(items, batch_size):
    return [items[i : i + batch_size] for i in range(0, len(items), batch_size)]`,
        explanation: [
          "Đây chính là cơ chế cốt lõi bên trong `torch.utils.data.DataLoader`.",
        ],
        tests: [
          { label: "5 mẫu, batch_size=2 -> [[1,2],[3,4],[5]]", check: "make_batches([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]" },
          { label: "Danh sách rỗng -> []", check: "make_batches([], 4) == []" },
        ],
      },
    ],
  },
  {
    key: "04-deep-learning/03-autograd-and-training",
    summary: "Cài đặt Softmax ổn định số học (chống tràn số exp) và Cross-Entropy Loss.",
    challenges: [
      {
        id: "dl-03-1",
        title: "Softmax ổn định số học (Safe Softmax)",
        scenario: "Chuyển vector logits thành phân phối xác suất tổng bằng 1. Nhớ trừ `max(logits)` trước khi tính `exp` để tránh tràn số khi logits lớn (ví dụ `[1000, 1001]`).",
        examples: [
          { input: "safe_softmax([1000.0, 1000.0])", output: "[0.5, 0.5]" },
        ],
        starterCode: `import math

def safe_softmax(logits):
    # Bước 1: m = max(logits)
    # Bước 2: exps = [math.exp(x - m) for x in logits]
    # Bước 3: chia từng phần tử cho tổng exps
    return []`,
        hint: "`m = max(logits); exps = [math.exp(x - m) for x in logits]; s = sum(exps); return [e / s for e in exps]`.",
        solutionCode: `import math

def safe_softmax(logits):
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    total = sum(exps)
    return [e / total for e in exps]`,
        explanation: [
          "Trừ `max(logits)` không làm đổi kết quả toán học của Softmax nhưng chặn đứng lỗi `OverflowError` của `exp(1000)`.",
        ],
        tests: [
          { label: "Logits lớn [1000, 1000] không overflow -> [0.5, 0.5]", check: "all(_ai_math.isclose(a, 0.5) for a in safe_softmax([1000.0, 1000.0]))" },
          { label: "Tổng xác suất luôn bằng 1.0", check: "_ai_math.isclose(sum(safe_softmax([1.0, 2.0, 3.0])), 1.0)" },
        ],
      },
      {
        id: "dl-03-2",
        title: "Tính Cross-Entropy Loss cho 1 mẫu",
        scenario: "Cho vector xác suất `probs` và chỉ số lớp đúng `target_idx`. Tính `-math.log(max(probs[target_idx], 1e-12))`.",
        examples: [
          { input: "cross_entropy([0.1, 0.8, 0.1], 1)", output: "~0.2231" },
        ],
        starterCode: `import math

def cross_entropy(probs, target_idx):
    # Lấy xác suất của lớp đúng (chặn dưới 1e-12 để không log(0))
    return 0.0`,
        hint: "`return -math.log(max(probs[target_idx], 1e-12))`.",
        solutionCode: `import math

def cross_entropy(probs, target_idx):
    p = max(probs[target_idx], 1e-12)
    return -math.log(p)`,
        explanation: [
          "Xác suất lớp đúng càng gần 1 → Loss càng gần 0; xác suất càng gần 0 → Loss phạt càng lớn.",
        ],
        tests: [
          { label: "p=0.8 -> loss ≈ 0.2231", check: "_ai_math.isclose(cross_entropy([0.1, 0.8, 0.1], 1), -_ai_math.log(0.8))" },
          { label: "p=0.0 không bị lỗi math domain error", check: "cross_entropy([0.0, 1.0], 0) > 20" },
        ],
      },
    ],
  },
  {
    key: "04-deep-learning/04-validation-and-debugging",
    summary: "Viết cơ chế Early Stopping và Gradient Clipping để giữ quá trình huấn luyện luôn ổn định.",
    challenges: [
      {
        id: "dl-04-1",
        title: "Cơ chế Early Stopping theo Val Loss",
        scenario: "Cho chuỗi `val_losses` qua từng epoch và `patience`. Trả về chỉ số epoch (0-based) dừng sớm nếu loss không cải thiện sau `patience` epoch liên tiếp (hoặc epoch cuối nếu không dừng sớm).",
        examples: [
          { input: "early_stop_epoch([0.9, 0.7, 0.72, 0.75], patience=2)", output: "3" },
        ],
        starterCode: `def early_stop_epoch(val_losses, patience=2):
    best = float("inf")
    bad_epochs = 0
    # Duyệt từng epoch: nếu loss < best thì reset bad_epochs, ngược lại tăng bad_epochs
    return len(val_losses) - 1`,
        hint: "Khi `bad_epochs >= patience` thì `return epoch` ngay.",
        solutionCode: `def early_stop_epoch(val_losses, patience=2):
    best = float("inf")
    bad_epochs = 0
    for epoch, loss in enumerate(val_losses):
        if loss < best:
            best = loss
            bad_epochs = 0
        else:
            bad_epochs += 1
            if bad_epochs >= patience:
                return epoch
    return len(val_losses) - 1`,
        explanation: [
          "Early Stopping ngăn model tiếp tục overfit khi validation loss đã ngừng giảm và tiết kiệm mạnh thời gian GPU.",
        ],
        tests: [
          { label: "[0.9, 0.7, 0.72, 0.75] với patience=2 dừng ở epoch 3", check: "early_stop_epoch([0.9, 0.7, 0.72, 0.75], 2) == 3" },
          { label: "Loss giảm liên tục chạy hết tới epoch cuối", check: "early_stop_epoch([0.9, 0.7, 0.5], 2) == 2" },
        ],
      },
      {
        id: "dl-04-2",
        title: "Cắt chuẩn Gradient (Gradient Norm Clipping)",
        scenario: "Nếu độ dài L2 của vector gradient `grads` lớn hơn `max_norm`, thu nhỏ toàn bộ vector theo tỷ lệ `max_norm / norm` để giữ nguyên hướng.",
        examples: [
          { input: "clip_grad([3.0, 4.0], max_norm=2.5)", output: "[1.5, 2.0]" },
        ],
        starterCode: `import math

def clip_grad(grads, max_norm=1.0):
    norm = math.sqrt(sum(g * g for g in grads))
    # Nếu norm > max_norm thì nhân từng phần tử với (max_norm / norm)
    return list(grads)`,
        hint: "`scale = max_norm / norm; return [g * scale for g in grads]` khi `norm > max_norm`.",
        solutionCode: `import math

def clip_grad(grads, max_norm=1.0):
    norm = math.sqrt(sum(g * g for g in grads))
    if norm > max_norm and norm > 0:
        scale = max_norm / norm
        return [g * scale for g in grads]
    return list(grads)`,
        explanation: [
          "Đây chính là toán học bên trong `torch.nn.utils.clip_grad_norm_` giúp chống nổ gradient (NaN).",
        ],
        tests: [
          { label: "[3, 4] (norm=5) cắt về max_norm=2.5 -> [1.5, 2.0]", check: "all(_ai_math.isclose(a,b) for a,b in zip(clip_grad([3.0, 4.0], 2.5), [1.5, 2.0]))" },
          { label: "Norm nhỏ hơn ngưỡng giữ nguyên", check: "clip_grad([0.3, 0.4], 1.0) == [0.3, 0.4]" },
        ],
      },
    ],
  },
  {
    key: "04-deep-learning/05-images-and-cnn",
    summary: "Tính kích thước đầu ra của tầng Conv2d và chuẩn hóa pixel ảnh về [0, 1].",
    challenges: [
      {
        id: "dl-05-1",
        title: "Tính kích thước đầu ra tầng Conv2d",
        scenario: "Viết công thức tính chiều không gian đầu ra của phép tích chập 2D: `floor((size + 2*padding - kernel) / stride) + 1`.",
        examples: [
          { input: "conv_out_size(32, kernel=3, stride=2, padding=1)", output: "16" },
        ],
        starterCode: `def conv_out_size(size, kernel=3, stride=1, padding=0):
    # Áp dụng công thức chia lấy nguyên //
    return 0`,
        hint: "`return (size + 2 * padding - kernel) // stride + 1`.",
        solutionCode: `def conv_out_size(size, kernel=3, stride=1, padding=0):
    return (size + 2 * padding - kernel) // stride + 1`,
        explanation: [
          "Với `kernel=3, padding=1, stride=1` kích thước giữ nguyên; tăng `stride=2` giảm một nửa chiều ngang và dọc.",
        ],
        tests: [
          { label: "32x32, k=3, s=2, p=1 -> 16", check: "conv_out_size(32, 3, 2, 1) == 16" },
          { label: "28x28, k=3, s=1, p=1 -> giữ nguyên 28", check: "conv_out_size(28, 3, 1, 1) == 28" },
        ],
      },
      {
        id: "dl-05-2",
        title: "Tính IoU giữa hai Bounding Box",
        scenario: "Tính chỉ số chồng lấn IoU (Intersection over Union) của hai hộp `(x1, y1, x2, y2)` — cốt lõi của YOLO và ByteTrack.",
        examples: [
          { input: "box_iou((0,0,10,10), (5,0,15,10))", output: "0.3333" },
        ],
        starterCode: `def box_iou(a, b):
    # Tính vùng giao inter_w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    # Tương tự cho inter_h -> inter_area, rồi chia cho union_area
    return 0.0`,
        hint: "`union = area_a + area_b - inter`; nếu `union == 0` trả 0.0.",
        solutionCode: `def box_iou(a, b):
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = iw * ih
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0`,
        explanation: [
          "IoU dùng trong NMS để xóa khung trùng và trong ByteTrack để ghép đối tượng giữa hai khung hình liên tiếp.",
        ],
        tests: [
          { label: "Chồng 50/150 -> IoU = 1/3", check: "_ai_math.isclose(box_iou((0,0,10,10), (5,0,15,10)), 1/3)" },
          { label: "Hai hộp rời nhau -> IoU = 0.0", check: "box_iou((0,0,5,5), (10,10,15,15)) == 0.0" },
        ],
      },
    ],
  },
  {
    key: "04-deep-learning/06-transfer-learning",
    summary: "Thiết lập lịch đóng băng/mở băng tầng và tỷ lệ learning rate phân tầng cho Transfer Learning.",
    challenges: [
      {
        id: "dl-06-1",
        title: "Chọn tham số được huấn luyện khi đóng băng Backbone",
        scenario: "Cho danh sách tên tầng `layer_names`. Trả về danh sách các tầng được mở khóa (`trainable`) nếu tên bắt đầu bằng `'head.'` hoặc `unfreeze_all=True`.",
        examples: [
          { input: 'trainable_layers(["backbone.conv1", "head.fc"], False)', output: '["head.fc"]' },
        ],
        starterCode: `def trainable_layers(layer_names, unfreeze_all=False):
    # Nếu unfreeze_all trả toàn bộ, ngược lại chỉ lấy tầng bắt đầu bằng "head."
    return []`,
        hint: "`list(layer_names) if unfreeze_all else [n for n in layer_names if n.startswith('head.')]`.",
        solutionCode: `def trainable_layers(layer_names, unfreeze_all=False):
    if unfreeze_all:
        return list(layer_names)
    return [name for name in layer_names if name.startswith("head.")]`,
        explanation: [
          "Giai đoạn 1 chỉ mở `head.*` để học lớp phân loại mới mà không phá hỏng đặc trưng thị giác của backbone.",
        ],
        tests: [
          { label: "Đóng băng backbone chỉ giữ head.fc", check: 'trainable_layers(["backbone.conv1", "head.fc"], False) == ["head.fc"]' },
          { label: "unfreeze_all=True mở toàn bộ tầng", check: 'trainable_layers(["backbone.conv1", "head.fc"], True) == ["backbone.conv1", "head.fc"]' },
        ],
      },
      {
        id: "dl-06-2",
        title: "Tính số tham số tiết kiệm được nhờ LoRA",
        scenario: "Tầng ma trận `d × d` có `d²` tham số; LoRA rank `r` chỉ có `2 * d * r` tham số. Trả về tỷ lệ % tham số giảm được (làm tròn 1 chữ số thập phân).",
        examples: [
          { input: "lora_savings_pct(d=4096, r=16)", output: "99.2" },
        ],
        starterCode: `def lora_savings_pct(d, r):
    full = d * d
    lora = 2 * d * r
    # Tính (1 - lora / full) * 100 làm tròn 1 chữ số thập phân
    return 0.0`,
        hint: "`round((1 - (2 * d * r) / (d * d)) * 100, 1)`.",
        solutionCode: `def lora_savings_pct(d, r):
    return round((1 - (2 * d * r) / (d * d)) * 100, 1)`,
        explanation: [
          "Với chiều ẩn 4096 và rank 16, LoRA cắt giảm tới 99.2% số tham số cần cập nhật trong mỗi lớp chiếu!",
        ],
        tests: [
          { label: "d=4096, r=16 tiết kiệm 99.2%", check: "_ai_math.isclose(lora_savings_pct(4096, 16), 99.2)" },
          { label: "d=100, r=5 tiết kiệm 90.0%", check: "_ai_math.isclose(lora_savings_pct(100, 5), 90.0)" },
        ],
      },
    ],
  },
  {
    key: "04-deep-learning/07-image-project",
    summary: "Trích nhãn dự đoán Top-k và phát hiện ca độ tin cậy thấp cần duyệt tay.",
    challenges: [
      {
        id: "dl-07-1",
        title: "Lấy Top-k lớp có xác suất cao nhất",
        scenario: "Cho `labels` và `probs`, trả về danh sách `k` tuple `(label, prob)` sắp xếp theo xác suất giảm dần.",
        examples: [
          { input: 'top_k_predictions(["cat","dog","car"], [0.2, 0.7, 0.1], 2)', output: '[("dog", 0.7), ("cat", 0.2)]' },
        ],
        starterCode: `def top_k_predictions(labels, probs, k=2):
    # Ghép zip(labels, probs), sắp xếp giảm dần theo prob và lấy k phần tử đầu
    return []`,
        hint: "`sorted(zip(labels, probs), key=lambda x: x[1], reverse=True)[:k]`.",
        solutionCode: `def top_k_predictions(labels, probs, k=2):
    return sorted(zip(labels, probs), key=lambda item: item[1], reverse=True)[:k]`,
        explanation: [
          "Trả về Top-k kèm xác suất giúp người kiểm duyệt thấy nhanh mô hình đang phân vân giữa 2 lớp nào.",
        ],
        tests: [
          { label: "Top-2 là dog (0.7) rồi cat (0.2)", check: 'top_k_predictions(["cat","dog","car"], [0.2, 0.7, 0.1], 2) == [("dog", 0.7), ("cat", 0.2)]' },
          { label: "k=1 chỉ trả lớp cao nhất", check: 'top_k_predictions(["a","b"], [0.3, 0.7], 1) == [("b", 0.7)]' },
        ],
      },
      {
        id: "dl-07-2",
        title: "Định tuyến duyệt tay khi độ tin cậy thấp",
        scenario: "Nếu xác suất cao nhất `< min_conf` trả `'manual_review'`, ngược lại trả `'auto_approve'`.",
        examples: [
          { input: "route_moderation([0.45, 0.55], 0.8)", output: '"manual_review"' },
        ],
        starterCode: `def route_moderation(probs, min_conf=0.8):
    # Kiểm tra max(probs) so với min_conf
    return "manual_review"`,
        hint: "`'auto_approve' if probs and max(probs) >= min_conf else 'manual_review'`.",
        solutionCode: `def route_moderation(probs, min_conf=0.8):
    return "auto_approve" if probs and max(probs) >= min_conf else "manual_review"`,
        explanation: [
          "Hệ thống AI an toàn luôn đẩy các trường hợp mập mờ sang con người thay vì ép ra quyết định tự động.",
        ],
        tests: [
          { label: "Max 0.55 < 0.8 -> manual_review", check: 'route_moderation([0.45, 0.55], 0.8) == "manual_review"' },
          { label: "Max 0.92 >= 0.8 -> auto_approve", check: 'route_moderation([0.08, 0.92], 0.8) == "auto_approve"' },
        ],
      },
    ],
  },
  {
    key: "04-deep-learning/08-serving-and-next-steps",
    summary: "Bảo vệ API upload ảnh trước file quá lớn hoặc định dạng không hợp lệ.",
    challenges: [
      {
        id: "dl-08-1",
        title: "Kiểm tra file ảnh upload an toàn",
        scenario: "Trả về `(True, 'ok')` nếu phần mở rộng thuộc `{'jpg','jpeg','png','webp'}` và `size_bytes <= max_mb * 1024 * 1024`; ngược lại trả `(False, lý_do)`.",
        examples: [
          { input: 'validate_upload("photo.PNG", 500_000, max_mb=5)', output: '(True, "ok")' },
        ],
        starterCode: `def validate_upload(filename, size_bytes, max_mb=5):
    allowed = {"jpg", "jpeg", "png", "webp"}
    # Kiểm tra đuôi file (không phân biệt hoa/thường) và kích thước
    return True, "ok"`,
        hint: "Lấy đuôi file sau dấu `.` cuối cùng (`filename.rsplit('.', 1)[-1].lower()`).",
        solutionCode: `def validate_upload(filename, size_bytes, max_mb=5):
    allowed = {"jpg", "jpeg", "png", "webp"}
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in allowed:
        return False, "Định dạng ảnh không được hỗ trợ"
    if size_bytes <= 0 or size_bytes > max_mb * 1024 * 1024:
        return False, "Dung lượng ảnh vượt giới hạn"
    return True, "ok"`,
        explanation: [
          "Kiểm tra dung lượng và phần mở rộng ngay ở cổng API chặn file rác trước khi tốn CPU giải mã ảnh.",
        ],
        tests: [
          { label: "photo.PNG 500KB hợp lệ", check: 'validate_upload("photo.PNG", 500_000, 5)[0] is True' },
          { label: "File .exe bị chặn", check: 'validate_upload("virus.exe", 1000, 5)[0] is False' },
          { label: "File 10MB vượt ngưỡng 5MB bị chặn", check: 'validate_upload("big.jpg", 10_000_000, 5)[0] is False' },
        ],
      },
      {
        id: "dl-08-2",
        title: "Chuẩn hóa tên file chống Path Traversal",
        scenario: "Loại bỏ mọi thư mục cha (`../`, `/`, `\\`) và chỉ giữ tên file gốc an toàn.",
        examples: [
          { input: 'safe_filename("../../etc/passwd")', output: '"passwd"' },
        ],
        starterCode: `def safe_filename(raw_name):
    # Thay \\ thành / rồi lấy phần cuối cùng sau dấu /
    return ""`,
        hint: "`raw_name.replace('\\\\', '/').split('/')[-1]`.",
        solutionCode: `def safe_filename(raw_name):
    return raw_name.replace("\\\\", "/").split("/")[-1]`,
        explanation: [
          "Không bao giờ nối trực tiếp tên file người dùng gửi lên vào đường dẫn ổ đĩa để tránh lỗ hổng Path Traversal.",
        ],
        tests: [
          { label: "Chặn ../../etc/passwd -> passwd", check: 'safe_filename("../../etc/passwd") == "passwd"' },
          { label: "Chặn đường dẫn Windows C:\\a\\b.png -> b.png", check: 'safe_filename("C:\\\\temp\\\\b.png") == "b.png"' },
        ],
      },
    ],
  },
];
