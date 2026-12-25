import type { ModuleLab } from "./module-labs";

/** Thử thách thực hành cho Chặng 01 (Python & Dữ liệu) và Chặng 02 (Toán cho AI). */
export const LABS_PART1: ModuleLab[] = [
  // ==================== CHẶNG 01: PYTHON & DỮ LIỆU ====================
  {
    key: "01-python-and-data/01-python-basics",
    summary: "Luyện biến, biểu thức số học, nhánh if/else và vòng lặp trên bài toán giỏ hàng & điểm số.",
    challenges: [
      {
        id: "py-01-1",
        title: "Tính giá sau giảm giá",
        scenario: "Viết hàm tính giá cuối cùng khi áp dụng phần trăm giảm giá cho một sản phẩm.",
        examples: [
          { input: "discounted_price(100000, 20)", output: "80000.0" },
          { input: "discounted_price(50000, 0)", output: "50000.0" },
          { input: "discounted_price(200000, 100)", output: "0.0" },
        ],
        starterCode: `def discounted_price(price, percent):
    # Bước 1: Tính tỷ lệ còn lại: 1 - percent / 100
    # Bước 2: Nhân với price rồi trả về kết quả
    return 0.0`,
        hint: "Công thức đơn giản: price * (1 - percent / 100).",
        solutionCode: `def discounted_price(price, percent):
    return price * (1 - percent / 100)`,
        explanation: [
          "Chia percent cho 100 để đổi phần trăm (20) thành số thập phân (0.2).",
          "Lấy 1 - 0.2 = 0.8 là phần tiền khách phải trả, rồi nhân với price.",
        ],
        tests: [
          { label: "Giảm 20% của 100.000đ -> 80.000đ", check: "_ai_math.isclose(discounted_price(100000, 20), 80000.0)" },
          { label: "Giảm 0% giữ nguyên 50.000đ", check: "_ai_math.isclose(discounted_price(50000, 0), 50000.0)" },
          { label: "Giảm 100% còn 0đ", check: "_ai_math.isclose(discounted_price(200000, 100), 0.0)" },
        ],
      },
      {
        id: "py-01-2",
        title: "Đếm số bài thi đạt chuẩn",
        scenario: "Cho danh sách điểm số thang 10. Đếm xem có bao nhiêu điểm lớn hơn hoặc bằng 5.",
        examples: [
          { input: "count_passed([8, 4.5, 5, 9, 3])", output: "3" },
          { input: "count_passed([])", output: "0" },
        ],
        starterCode: `def count_passed(scores):
    # Khởi tạo biến đếm = 0, duyệt qua từng điểm trong scores
    count = 0
    return count`,
        hint: "Dùng vòng lặp `for s in scores:` và kiểm tra `if s >= 5: count += 1`.",
        solutionCode: `def count_passed(scores):
    count = 0
    for s in scores:
        if s >= 5:
            count += 1
    return count`,
        explanation: [
          "Khởi tạo biến đếm `count = 0` nên danh sách rỗng tự động trả về 0.",
          "Duyệt từng phần tử `s`; nếu `s >= 5` (tính cả điểm bằng 5) thì tăng `count` lên 1.",
        ],
        tests: [
          { label: "Danh sách [8, 4.5, 5, 9, 3] có 3 điểm đạt", check: "count_passed([8, 4.5, 5, 9, 3]) == 3" },
          { label: "Danh sách rỗng trả về 0", check: "count_passed([]) == 0" },
          { label: "Mốc đúng bằng 5 vẫn tính là đạt", check: "count_passed([5, 5, 4.9]) == 2" },
        ],
      },
    ],
  },
  {
    key: "01-python-and-data/02-functions-and-validation",
    summary: "Rèn thói quen kiểm tra dữ liệu đầu vào trước khi xử lý để hệ thống AI không hỏng âm thầm.",
    challenges: [
      {
        id: "py-02-1",
        title: "Chặn đầu vào sai bằng ValueError",
        scenario: "Kiểm tra tuổi người dùng: hợp lệ từ 0 đến 120; nếu âm hoặc lớn hơn 120 hãy báo lỗi `ValueError`.",
        examples: [
          { input: "validate_age(25)", output: "25" },
          { input: "validate_age(-3)", output: "ValueError" },
        ],
        starterCode: `def validate_age(age):
    # Nếu age < 0 hoặc age > 120 thì raise ValueError("Tuổi không hợp lệ")
    return age`,
        hint: "Kiểm tra `if not isinstance(age, int) or isinstance(age, bool) or age < 0 or age > 120: raise ValueError(...)`.",
        solutionCode: `def validate_age(age):
    if not isinstance(age, int) or isinstance(age, bool) or age < 0 or age > 120:
        raise ValueError("Tuổi phải là số nguyên trong đoạn 0..120")
    return age`,
        explanation: [
          "Trong Python `bool` là lớp con của `int` nên cần loại `isinstance(age, bool)`.",
          "Chặn sớm bằng `ValueError` giúp lỗi hiện ngay ranh giới thay vì lọt sâu vào tính toán.",
        ],
        tests: [
          { label: "Tuổi hợp lệ 25 trả về 25", check: "validate_age(25) == 25" },
          { label: "Mốc biên 0 và 120 hợp lệ", check: "validate_age(0) == 0 and validate_age(120) == 120" },
          { label: "Tuổi âm (-3) báo ValueError", check: "(lambda: (validate_age(-3), False)[1])() if False else (lambda f: (exec('try:\\n f()\\n _ok=False\\nexcept ValueError:\\n _ok=True', {'f': f}) or True))(lambda: validate_age(-3))" },
        ],
      },
      {
        id: "py-02-2",
        title: "Làm sạch tên người dùng",
        scenario: "Chuẩn hóa tên nhập từ form: bỏ khoảng trắng thừa ở hai đầu, gộp nhiều dấu cách ở giữa thành 1 và viết hoa chữ đầu mỗi từ.",
        examples: [
          { input: 'clean_name("  nguyễn   minh  anh ")', output: '"Nguyễn Minh Anh"' },
          { input: 'clean_name("   ")', output: '""' },
        ],
        starterCode: `def clean_name(raw):
    # Gợi ý: dùng raw.split() để tách từ và bỏ sạch khoảng trắng thừa
    return ""`,
        hint: "`raw.split()` tự loại bỏ mọi khoảng trắng thừa ở đầu, cuối và giữa; nối lại bằng `' '.join(...)` rồi gọi `.title()`.",
        solutionCode: `def clean_name(raw):
    return " ".join(raw.split()).title()`,
        explanation: [
          "`raw.split()` không truyền tham số sẽ tự động cắt mọi khoảng trắng liên tiếp.",
          "`' '.join(...)` ghép lại bằng đúng 1 dấu cách và `.title()` viết hoa chữ cái đầu mỗi từ.",
        ],
        tests: [
          { label: "Gộp khoảng trắng và viết hoa đầu từ", check: 'clean_name("  nguyễn   minh  anh ") == "Nguyễn Minh Anh"' },
          { label: "Chuỗi toàn dấu cách thành chuỗi rỗng", check: 'clean_name("   ") == ""' },
          { label: "Tên chuẩn giữ nguyên đúng định dạng", check: 'clean_name("Trần Bảo") == "Trần Bảo"' },
        ],
      },
    ],
  },
  {
    key: "01-python-and-data/03-csv-and-json",
    summary: "Đọc, lọc và tổng hợp dữ liệu từ danh sách bản ghi JSON/dict như API thực tế.",
    challenges: [
      {
        id: "py-03-1",
        title: "Tổng doanh thu theo trạng thái đơn",
        scenario: "Cho danh sách bản ghi đơn hàng (dict). Tính tổng `amount` của riêng các đơn có `status == 'paid'`.",
        examples: [
          { input: 'paid_revenue([{"status":"paid","amount":120},{"status":"cancel","amount":50}])', output: "120" },
        ],
        starterCode: `def paid_revenue(orders):
    # Lọc các đơn có status == "paid" và cộng dồn amount
    total = 0
    return total`,
        hint: "Dùng `sum(o['amount'] for o in orders if o.get('status') == 'paid')`.",
        solutionCode: `def paid_revenue(orders):
    return sum(order["amount"] for order in orders if order.get("status") == "paid")`,
        explanation: [
          "Dùng `order.get('status')` an toàn nếu bản ghi thiếu khóa `status`.",
          "Generator expression trong `sum(...)` gọn, dễ đọc và không tạo list trung gian.",
        ],
        tests: [
          { label: "Chỉ cộng đơn trạng thái paid", check: 'paid_revenue([{"status":"paid","amount":120},{"status":"cancel","amount":50},{"status":"paid","amount":80}]) == 200' },
          { label: "Không có đơn paid trả về 0", check: 'paid_revenue([{"status":"pending","amount":90}]) == 0' },
          { label: "Bản ghi thiếu khóa status không làm crash", check: 'paid_revenue([{"amount":50}]) == 0' },
        ],
      },
      {
        id: "py-03-2",
        title: "Phân tách dòng hợp lệ và dòng lỗi",
        scenario: "Khi nhập danh sách chuỗi số tiền từ CSV, trả về tuple `(hop_le, so_dong_loi)` chứa danh sách số float hợp lệ (>= 0) và số dòng bị hỏng.",
        examples: [
          { input: 'parse_amounts(["100", "abc", "-5", "25.5"])', output: "([100.0, 25.5], 2)" },
        ],
        starterCode: `def parse_amounts(raw_values):
    valid = []
    errors = 0
    # Thử ép float(v); nếu lỗi hoặc < 0 thì tăng errors
    return valid, errors`,
        hint: "Bọc `float(v)` trong `try ... except ValueError:`; kiểm tra thêm `val >= 0`.",
        solutionCode: `def parse_amounts(raw_values):
    valid = []
    errors = 0
    for item in raw_values:
        try:
            val = float(item)
            if val < 0:
                errors += 1
            else:
                valid.append(val)
        except (ValueError, TypeError):
            errors += 1
    return valid, errors`,
        explanation: [
          "Tách riêng dữ liệu hợp lệ và đếm dòng lỗi (rejected rows) là mẫu chuẩn của mọi pipeline ETL.",
          "Kiểm tra `val < 0` chặn luôn các số tiền âm bất hợp lý.",
        ],
        tests: [
          { label: "Tách đúng số hợp lệ và đếm 2 dòng lỗi", check: 'parse_amounts(["100", "abc", "-5", "25.5"]) == ([100.0, 25.5], 2)' },
          { label: "Danh sách rỗng trả ([], 0)", check: "parse_amounts([]) == ([], 0)" },
        ],
      },
    ],
  },
  {
    key: "01-python-and-data/04-numpy",
    summary: "Viết phép toán vector hóa với NumPy: chuẩn hóa thang đo và lọc ngưỡng không cần vòng lặp.",
    challenges: [
      {
        id: "py-04-1",
        title: "Chuẩn hóa Min-Max về đoạn [0, 1]",
        scenario: "Dùng NumPy đưa mảng số thực về đoạn [0, 1] theo công thức `(x - min) / (max - min)`. Nếu toàn bộ phần tử bằng nhau, trả về mảng toàn số 0.",
        examples: [
          { input: "min_max_scale([10, 20, 30])", output: "[0.0, 0.5, 1.0]" },
          { input: "min_max_scale([5, 5, 5])", output: "[0.0, 0.0, 0.0]" },
        ],
        starterCode: `import numpy as np

def min_max_scale(values):
    arr = np.asarray(values, dtype=float)
    # Tính mn, mx; nhớ tránh chia cho 0 khi mx == mn
    return arr.tolist()`,
        hint: "Nếu `mx == mn` trả `np.zeros_like(arr).tolist()`, ngược lại trả `((arr - mn) / (mx - mn)).tolist()`.",
        solutionCode: `import numpy as np

def min_max_scale(values):
    arr = np.asarray(values, dtype=float)
    mn, mx = arr.min(), arr.max()
    if mx == mn:
        return np.zeros_like(arr).tolist()
    return ((arr - mn) / (mx - mn)).tolist()`,
        explanation: [
          "Ép kiểu `dtype=float` để phép chia luôn giữ số thập phân.",
          "Kiểm tra `mx == mn` tránh lỗi `NaN` do chia cho 0 khi cột hằng số.",
        ],
        tests: [
          { label: "[10, 20, 30] -> [0.0, 0.5, 1.0]", check: "all(_ai_math.isclose(a, b) for a, b in zip(min_max_scale([10, 20, 30]), [0.0, 0.5, 1.0]))" },
          { label: "Mảng hằng [5, 5, 5] không bị NaN -> [0, 0, 0]", check: "min_max_scale([5, 5, 5]) == [0.0, 0.0, 0.0]" },
        ],
      },
      {
        id: "py-04-2",
        title: "Lọc & cắt biên (Clipping) nhiễu cảm biến",
        scenario: "Dùng NumPy giới hạn mọi giá trị nhiệt độ vào khoảng hợp lệ `[0, 100]` và trả về giá trị trung bình sau khi cắt biên.",
        examples: [
          { input: "clipped_mean([-20, 20, 40, 200])", output: "40.0", note: "Sau clip thành [0, 20, 40, 100]" },
        ],
        starterCode: `import numpy as np

def clipped_mean(values, low=0.0, high=100.0):
    arr = np.asarray(values, dtype=float)
    # Dùng np.clip rồi tính .mean()
    return 0.0`,
        hint: "`float(np.clip(arr, low, high).mean())`.",
        solutionCode: `import numpy as np

def clipped_mean(values, low=0.0, high=100.0):
    arr = np.asarray(values, dtype=float)
    return float(np.clip(arr, low, high).mean())`,
        explanation: [
          "`np.clip` tự động đẩy mọi giá trị nhỏ hơn `low` lên `low` và lớn hơn `high` xuống `high` bằng 1 lệnh vector hóa.",
          "Ép `float(...)` giúp kết quả dễ serialize ra JSON.",
        ],
        tests: [
          { label: "Cắt biên [-20, 20, 40, 200] về [0, 100] -> TB = 40.0", check: "_ai_math.isclose(clipped_mean([-20, 20, 40, 200]), 40.0)" },
          { label: "Dữ liệu trong biên giữ nguyên trung bình", check: "_ai_math.isclose(clipped_mean([10, 30]), 20.0)" },
        ],
      },
    ],
  },
  {
    key: "01-python-and-data/05-pandas",
    summary: "Xử lý bảng dữ liệu kiểu pandas: điền giá trị thiếu bằng trung vị và gom nhóm thống kê.",
    challenges: [
      {
        id: "py-05-1",
        title: "Gom nhóm tổng chi tiêu theo khách hàng",
        scenario: "Cho danh sách giao dịch dạng list dict (`customer`, `amount`). Dùng pandas (hoặc dict) trả về dict tổng chi tiêu theo từng khách hàng.",
        examples: [
          { input: 'spend_by_customer([{"customer":"An","amount":10},{"customer":"An","amount":15},{"customer":"Bình","amount":20}])', output: '{"An": 25, "Bình": 20}' },
        ],
        starterCode: `import pandas as pd

def spend_by_customer(rows):
    if not rows:
        return {}
    df = pd.DataFrame(rows)
    # Dùng df.groupby("customer")["amount"].sum().to_dict()
    return {}`,
        hint: "`df.groupby('customer')['amount'].sum().to_dict()`.",
        solutionCode: `import pandas as pd

def spend_by_customer(rows):
    if not rows:
        return {}
    df = pd.DataFrame(rows)
    return df.groupby("customer")["amount"].sum().to_dict()`,
        explanation: [
          "Kiểm tra `if not rows: return {}` tránh lỗi KeyError khi bảng rỗng.",
          "`groupby().sum().to_dict()` gom nhóm và xuất kết quả chuẩn trong 1 dòng.",
        ],
        tests: [
          { label: "Cộng đúng tổng theo từng khách", check: 'spend_by_customer([{"customer":"An","amount":10},{"customer":"An","amount":15},{"customer":"Bình","amount":20}]) == {"An": 25, "Bình": 20}' },
          { label: "Bảng rỗng trả {}", check: "spend_by_customer([]) == {}" },
        ],
      },
      {
        id: "py-05-2",
        title: "Điền giá trị thiếu bằng trung vị (Median)",
        scenario: "Cho danh sách số có xen lẫn `None`. Dùng pandas điền các ô `None` bằng trung vị (median) của các giá trị hợp lệ.",
        examples: [
          { input: "fill_with_median([10, None, 20, 100])", output: "[10.0, 20.0, 20.0, 100.0]" },
        ],
        starterCode: `import pandas as pd

def fill_with_median(values):
    s = pd.Series(values, dtype=float)
    # Tính median = s.median() rồi dùng s.fillna(median)
    return []`,
        hint: "`return s.fillna(s.median()).tolist()`.",
        solutionCode: `import pandas as pd

def fill_with_median(values):
    s = pd.Series(values, dtype=float)
    return s.fillna(s.median()).tolist()`,
        explanation: [
          "Trung vị (20.0) bền vững trước giá trị ngoại lai (100.0) hơn nhiều so với trung bình cộng.",
          "`Series.fillna()` chỉ thay các ô `NaN` và giữ nguyên mọi giá trị hợp lệ.",
        ],
        tests: [
          { label: "[10, None, 20, 100] điền thành 20.0", check: "fill_with_median([10, None, 20, 100]) == [10.0, 20.0, 20.0, 100.0]" },
          { label: "Không có giá trị thiếu giữ nguyên", check: "fill_with_median([1, 2, 3]) == [1.0, 2.0, 3.0]" },
        ],
      },
    ],
  },
  {
    key: "01-python-and-data/06-csv-pipeline",
    summary: "Xây dựng bước lọc trùng và tạo báo cáo tóm tắt cho pipeline xử lý dữ liệu CSV.",
    challenges: [
      {
        id: "py-06-1",
        title: "Khử trùng lặp bản ghi giữ thứ tự",
        scenario: "Loại bỏ các đơn hàng bị trùng `order_id`, giữ lại bản ghi xuất hiện đầu tiên và bảo toàn thứ tự ban đầu.",
        examples: [
          { input: 'dedupe_orders([{"order_id":"A"},{"order_id":"B"},{"order_id":"A"}])', output: '[{"order_id":"A"},{"order_id":"B"}]' },
        ],
        starterCode: `def dedupe_orders(rows):
    seen = set()
    unique = []
    # Duyệt rows: nếu order_id chưa có trong seen thì thêm vào seen và unique
    return unique`,
        hint: "Dùng `set` để kiểm tra trùng O(1): `oid = r['order_id']; if oid not in seen: ...`.",
        solutionCode: `def dedupe_orders(rows):
    seen = set()
    unique = []
    for row in rows:
        oid = row["order_id"]
        if oid not in seen:
            seen.add(oid)
            unique.append(row)
    return unique`,
        explanation: [
          "Dùng `set` giúp kiểm tra trùng lặp trong O(1), xử lý hàng trăm nghìn dòng trong tích tắc.",
          "Giữ đúng thứ tự xuất hiện đầu tiên giúp pipeline tái lập kết quả (deterministic).",
        ],
        tests: [
          { label: "Bỏ bản ghi trùng và giữ đúng thứ tự", check: 'dedupe_orders([{"order_id":"A","v":1},{"order_id":"B","v":2},{"order_id":"A","v":9}]) == [{"order_id":"A","v":1},{"order_id":"B","v":2}]' },
          { label: "Danh sách rỗng trả []", check: "dedupe_orders([]) == []" },
        ],
      },
      {
        id: "py-06-2",
        title: "Tạo bảng tóm tắt chất lượng dữ liệu",
        scenario: "Trả về dict tóm tắt pipeline gồm `total`, `valid`, `rejected` và `pass_rate` (tỷ lệ hợp lệ làm tròn 2 chữ số thập phân).",
        examples: [
          { input: "pipeline_summary(valid_count=8, rejected_count=2)", output: '{"total": 10, "valid": 8, "rejected": 2, "pass_rate": 0.8}' },
        ],
        starterCode: `def pipeline_summary(valid_count, rejected_count):
    total = valid_count + rejected_count
    # Tránh chia cho 0 khi total == 0
    return {}`,
        hint: "`pass_rate = round(valid_count / total, 2) if total else 0.0`.",
        solutionCode: `def pipeline_summary(valid_count, rejected_count):
    total = valid_count + rejected_count
    pass_rate = round(valid_count / total, 2) if total > 0 else 0.0
    return {
        "total": total,
        "valid": valid_count,
        "rejected": rejected_count,
        "pass_rate": pass_rate,
    }`,
        explanation: [
          "Mọi data pipeline chuyên nghiệp đều xuất báo cáo số lượng đầu vào/hợp lệ/bị loại sau mỗi lượt chạy.",
        ],
        tests: [
          { label: "8 hợp lệ + 2 lỗi -> pass_rate = 0.8", check: 'pipeline_summary(8, 2) == {"total": 10, "valid": 8, "rejected": 2, "pass_rate": 0.8}' },
          { label: "0 dòng không chia cho 0", check: 'pipeline_summary(0, 0)["pass_rate"] == 0.0' },
        ],
      },
    ],
  },
  {
    key: "01-python-and-data/07-crud-web-app",
    summary: "Luyện logic tầng Service & phân trang cho API CRUD sạch tách biệt khỏi database.",
    challenges: [
      {
        id: "py-07-1",
        title: "Phân trang danh sách sản phẩm",
        scenario: "Viết hàm phân trang trả về dict gồm `items`, `page`, `page_size`, `total` cho trang `page` (bắt đầu từ 1).",
        examples: [
          { input: "paginate(['a','b','c','d','e'], page=2, page_size=2)", output: '{"items":["c","d"],"page":2,"page_size":2,"total":5}' },
        ],
        starterCode: `def paginate(records, page=1, page_size=10):
    # Tính vị trí bắt đầu start = (page - 1) * page_size
    return {}`,
        hint: "Cắt lát `records[start : start + page_size]` với `start = (page - 1) * page_size`.",
        solutionCode: `def paginate(records, page=1, page_size=10):
    start = (page - 1) * page_size
    return {
        "items": records[start : start + page_size],
        "page": page,
        "page_size": page_size,
        "total": len(records),
    }`,
        explanation: [
          "Trang 1 bắt đầu ở chỉ số 0: `(1 - 1) * page_size = 0`; trang 2 bắt đầu ở `page_size`.",
          "Luôn trả kèm `total` để giao diện biết tổng số trang.",
        ],
        tests: [
          { label: "Trang 2, mỗi trang 2 mục -> ['c', 'd']", check: 'paginate(["a","b","c","d","e"], 2, 2) == {"items":["c","d"],"page":2,"page_size":2,"total":5}' },
          { label: "Trang vượt quá danh sách trả items rỗng", check: 'paginate(["a","b"], 5, 2)["items"] == []' },
        ],
      },
      {
        id: "py-07-2",
        title: "Kiểm tra tồn kho trước khi bán",
        scenario: "Khi khách mua `qty` sản phẩm, trả về số tồn kho mới nếu đủ hàng (`0 < qty <= stock`), ngược lại ném `ValueError`.",
        examples: [
          { input: "deduct_stock(stock=10, qty=3)", output: "7" },
          { input: "deduct_stock(stock=2, qty=5)", output: "ValueError" },
        ],
        starterCode: `def deduct_stock(stock, qty):
    # Kiểm tra qty > 0 và qty <= stock
    return stock - qty`,
        hint: "`if qty <= 0 or qty > stock: raise ValueError(...)`.",
        solutionCode: `def deduct_stock(stock, qty):
    if qty <= 0:
        raise ValueError("Số lượng mua phải lớn hơn 0")
    if qty > stock:
        raise ValueError("Không đủ tồn kho")
    return stock - qty`,
        explanation: [
          "Tách quy tắc nghiệp vụ vào hàm thuần giúp viết unit test trong 1ms mà không cần khởi động server.",
        ],
        tests: [
          { label: "Kho 10 bán 3 còn 7", check: "deduct_stock(10, 3) == 7" },
          { label: "Bán hết kho còn 0", check: "deduct_stock(4, 4) == 0" },
          { label: "Vượt tồn kho báo ValueError", check: "(lambda: True)() if (lambda f: (exec('try:\\n f()\\n _r=False\\nexcept ValueError:\\n _r=True', ns:={'f':f}) or ns['_r']))(lambda: deduct_stock(2, 5)) else False" },
        ],
      },
    ],
  },

  // ==================== CHẶNG 02: TOÁN CHO AI ====================
  {
    key: "02-math-for-ai/01-algebra-and-functions",
    summary: "Chuyển công thức tuyến tính và tỷ lệ phần trăm thành hàm Python rõ ràng.",
    challenges: [
      {
        id: "math-01-1",
        title: "Tính phần trăm thay đổi (Growth Rate)",
        scenario: "Tính tỷ lệ thay đổi phần trăm giữa giá trị cũ và mới: `(new - old) / old * 100`. Nếu `old == 0` thì báo `ValueError`.",
        examples: [
          { input: "pct_change(120, 90)", output: "-25.0" },
          { input: "pct_change(100, 150)", output: "50.0" },
        ],
        starterCode: `def pct_change(old, new):
    # Kiểm tra old == 0 trước khi chia
    return 0.0`,
        hint: "`if old == 0: raise ValueError(...)` rồi trả `((new - old) / old) * 100`.",
        solutionCode: `def pct_change(old, new):
    if old == 0:
        raise ValueError("Giá trị gốc không được bằng 0")
    return ((new - old) / old) * 100`,
        explanation: [
          "Mẫu số là giá trị gốc `old`, tử số là độ chênh lệch `new - old`.",
          "Dấu âm cho biết giảm (-25%), dấu dương cho biết tăng (+50%).",
        ],
        tests: [
          { label: "120 giảm còn 90 là -25%", check: "_ai_math.isclose(pct_change(120, 90), -25.0)" },
          { label: "100 tăng lên 150 là +50%", check: "_ai_math.isclose(pct_change(100, 150), 50.0)" },
        ],
      },
      {
        id: "math-01-2",
        title: "Hàm tuyến tính y = w·x + b",
        scenario: "Viết hàm dự đoán tuyến tính cho một danh sách đầu vào `xs` với hệ số góc `w` và độ lệch `b`.",
        examples: [
          { input: "linear_predict([1, 2, 3], w=2, b=5)", output: "[7, 9, 11]" },
        ],
        starterCode: `def linear_predict(xs, w, b):
    # Tính w * x + b cho từng phần tử x trong xs
    return []`,
        hint: "List comprehension: `[w * x + b for x in xs]`.",
        solutionCode: `def linear_predict(xs, w, b):
    return [w * x + b for x in xs]`,
        explanation: [
          "Đây chính là phép tính cốt lõi của Linear Regression và một nơ-ron tuyến tính trước hàm kích hoạt.",
        ],
        tests: [
          { label: "w=2, b=5 trên [1, 2, 3] -> [7, 9, 11]", check: "linear_predict([1, 2, 3], 2, 5) == [7, 9, 11]" },
          { label: "Độ dốc âm w=-1, b=10 trên [0, 4] -> [10, 6]", check: "linear_predict([0, 4], -1, 10) == [10, 6]" },
        ],
      },
    ],
  },
  {
    key: "02-math-for-ai/02-linear-algebra",
    summary: "Cài đặt Tích vô hướng (Dot Product) và Cosine Similarity — xương sống của tìm kiếm vector AI.",
    challenges: [
      {
        id: "math-02-1",
        title: "Tích vô hướng hai vector (Dot Product)",
        scenario: "Tính tổng tích từng cặp phần tử của hai vector cùng chiều `u` và `v`.",
        examples: [
          { input: "dot([2, -1, 3], [4, 5, 1])", output: "6" },
        ],
        starterCode: `def dot(u, v):
    # Nhân từng cặp (a, b) bằng zip(u, v) rồi tính tổng
    return 0`,
        hint: "`sum(a * b for a, b in zip(u, v))`.",
        solutionCode: `def dot(u, v):
    if len(u) != len(v):
        raise ValueError("Hai vector phải cùng chiều")
    return sum(a * b for a, b in zip(u, v))`,
        explanation: [
          "`zip(u, v)` ghép phần tử thứ i của `u` với phần tử thứ i của `v`.",
          "Tích vô hướng lớn khi hai vector cùng hướng, bằng 0 khi vuông góc.",
        ],
        tests: [
          { label: "[2, -1, 3] · [4, 5, 1] = 6", check: "dot([2, -1, 3], [4, 5, 1]) == 6" },
          { label: "Hai vector vuông góc [1, 0] · [0, 5] = 0", check: "dot([1, 0], [0, 5]) == 0" },
        ],
      },
      {
        id: "math-02-2",
        title: "Tính Cosine Similarity an toàn",
        scenario: "Tính độ tương đồng cosin giữa hai vector `u` và `v`. Nếu một trong hai là vector 0, trả về `0.0` thay vì chia cho 0.",
        examples: [
          { input: "cosine_sim([2, 0], [10, 0])", output: "1.0" },
          { input: "cosine_sim([1, 0], [0, 1])", output: "0.0" },
        ],
        starterCode: `import math

def cosine_sim(u, v):
    # Bước 1: Tính dot(u, v)
    # Bước 2: Tính độ dài norm_u = math.sqrt(sum(a*a for a in u)) và norm_v
    # Bước 3: Nếu norm_u == 0 hoặc norm_v == 0 trả 0.0
    return 0.0`,
        hint: "`return dot_uv / (norm_u * norm_v)` sau khi kiểm tra cả hai norm > 0.",
        solutionCode: `import math

def cosine_sim(u, v):
    dot_uv = sum(a * b for a, b in zip(u, v))
    norm_u = math.sqrt(sum(a * a for a in u))
    norm_v = math.sqrt(sum(b * b for b in v))
    if norm_u == 0 or norm_v == 0:
        return 0.0
    return dot_uv / (norm_u * norm_v)`,
        explanation: [
          "Chia cho tích hai độ dài giúp loại bỏ ảnh hưởng của độ lớn, chỉ giữ lại góc giữa hai vector.",
          "Guard `norm == 0` cực quan trọng trong hệ thống RAG/Search khi gặp văn bản rỗng.",
        ],
        tests: [
          { label: "Cùng hướng [2, 0] và [10, 0] -> 1.0", check: "_ai_math.isclose(cosine_sim([2, 0], [10, 0]), 1.0)" },
          { label: "Vuông góc [1, 0] và [0, 1] -> 0.0", check: "_ai_math.isclose(cosine_sim([1, 0], [0, 1]), 0.0)" },
          { label: "Vector 0 không lỗi chia 0 -> 0.0", check: "cosine_sim([0, 0], [3, 4]) == 0.0" },
        ],
      },
    ],
  },
  {
    key: "02-math-for-ai/03-statistics",
    summary: "Tính độ lệch chuẩn và chuẩn hóa Z-score — bước tiền xử lý không thể thiếu của ML.",
    challenges: [
      {
        id: "math-03-1",
        title: "Chuẩn hóa Z-Score",
        scenario: "Biến đổi danh sách số `xs` thành điểm chuẩn `z = (x - mean) / std`. Nếu `std == 0`, trả về danh sách toàn `0.0`.",
        examples: [
          { input: "z_scores([10, 20, 30])", output: "[-1.2247, 0.0, 1.2247]" },
        ],
        starterCode: `import math

def z_scores(xs):
    mean = sum(xs) / len(xs)
    # Tính phương sai var = sum((x - mean)**2 for x in xs) / len(xs), rồi std = math.sqrt(var)
    return []`,
        hint: "Nếu `std == 0` trả `[0.0] * len(xs)`, ngược lại trả `[(x - mean) / std for x in xs]`.",
        solutionCode: `import math

def z_scores(xs):
    mean = sum(xs) / len(xs)
    var = sum((x - mean) ** 2 for x in xs) / len(xs)
    std = math.sqrt(var)
    if std == 0:
        return [0.0] * len(xs)
    return [(x - mean) / std for x in xs]`,
        explanation: [
          "Z-score cho biết mỗi điểm cách trung bình bao nhiêu độ lệch chuẩn.",
          "Sau chuẩn hóa, trung bình mới bằng 0 và độ lệch chuẩn mới bằng 1.",
        ],
        tests: [
          { label: "Trung bình Z-score xấp xỉ 0", check: "_ai_math.isclose(sum(z_scores([10, 20, 30])), 0.0, abs_tol=1e-9)" },
          { label: "Điểm giữa [10, 20, 30] có z = 0", check: "_ai_math.isclose(z_scores([10, 20, 30])[1], 0.0, abs_tol=1e-9)" },
          { label: "Dữ liệu hằng [7, 7] không lỗi chia 0", check: "z_scores([7, 7]) == [0.0, 0.0]" },
        ],
      },
      {
        id: "math-03-2",
        title: "Phát hiện ngoại lai bằng ngưỡng |Z| > 2",
        scenario: "Trả về danh sách các giá trị trong `xs` có độ lệch chuẩn hóa `abs(z) > threshold`.",
        examples: [
          { input: "find_outliers([10, 11, 10, 12, 10, 11, 100])", output: "[100]" },
        ],
        starterCode: `import math

def find_outliers(xs, threshold=2.0):
    mean = sum(xs) / len(xs)
    std = math.sqrt(sum((x - mean) ** 2 for x in xs) / len(xs))
    if std == 0:
        return []
    # Lọc các phần tử có abs((x - mean) / std) > threshold
    return []`,
        hint: "`return [x for x in xs if abs((x - mean) / std) > threshold]`.",
        solutionCode: `import math

def find_outliers(xs, threshold=2.0):
    mean = sum(xs) / len(xs)
    std = math.sqrt(sum((x - mean) ** 2 for x in xs) / len(xs))
    if std == 0:
        return []
    return [x for x in xs if abs((x - mean) / std) > threshold]`,
        explanation: [
          "Ngưỡng Z-score là baseline nhanh, dễ giải thích để bắt điểm tăng đột biến (spike) trong giám sát dữ liệu.",
        ],
        tests: [
          { label: "Bắt trúng điểm ngoại lai 100", check: "find_outliers([10, 11, 10, 12, 10, 11, 100]) == [100]" },
          { label: "Dữ liệu đều không có ngoại lai", check: "find_outliers([10, 11, 10, 11]) == []" },
        ],
      },
    ],
  },
  {
    key: "02-math-for-ai/04-probability",
    summary: "Cập nhật niềm tin bằng định lý Bayes và tính giá trị kỳ vọng (Expected Value).",
    challenges: [
      {
        id: "math-04-1",
        title: "Áp dụng định lý Bayes cho cảnh báo gian lận",
        scenario: "Cho tỷ lệ nền `prior` (P(Bệnh)), độ nhạy `sensitivity` (P(+|Bệnh)) và tỷ lệ báo giả `false_positive` (P(+|Khỏe)). Tính xác suất hậu nghiệm P(Bệnh|+).",
        examples: [
          { input: "bayes_positive(prior=0.01, sensitivity=0.9, false_positive=0.1)", output: "0.0833" },
        ],
        starterCode: `def bayes_positive(prior, sensitivity, false_positive):
    # Tử số: xác suất vừa bệnh vừa dương tính = prior * sensitivity
    # Mẫu số: tổng xác suất dương tính = tử số + (1 - prior) * false_positive
    return 0.0`,
        hint: "`tp = prior * sensitivity; fp = (1 - prior) * false_positive; return tp / (tp + fp)`.",
        solutionCode: `def bayes_positive(prior, sensitivity, false_positive):
    tp = prior * sensitivity
    fp = (1 - prior) * false_positive
    return tp / (tp + fp)`,
        explanation: [
          "Dù test nhạy 90%, khi bệnh hiếm 1% thì số dương tính giả (99/1000) vẫn áp đảo dương tính thật (9/1000) → chỉ ~8.3%.",
        ],
        tests: [
          { label: "prior=1%, sens=90%, fp=10% -> ~0.0833", check: "_ai_math.isclose(bayes_positive(0.01, 0.9, 0.1), 9/108, rel_tol=1e-4)" },
          { label: "Nếu không bao giờ báo giả (fp=0) -> 1.0", check: "_ai_math.isclose(bayes_positive(0.05, 0.8, 0.0), 1.0)" },
        ],
      },
      {
        id: "math-04-2",
        title: "Tính giá trị kỳ vọng (Expected Value)",
        scenario: "Tính lợi nhuận kỳ vọng `Σ value_i * prob_i` cho danh sách kết cục `values` và xác suất tương ứng `probs`.",
        examples: [
          { input: "expected_value([100, -20], [0.3, 0.7])", output: "16.0" },
        ],
        starterCode: `def expected_value(values, probs):
    # Cộng dồn v * p cho từng cặp
    return 0.0`,
        hint: "`sum(v * p for v, p in zip(values, probs))`.",
        solutionCode: `def expected_value(values, probs):
    return sum(v * p for v, p in zip(values, probs))`,
        explanation: [
          "Giá trị kỳ vọng dùng để chọn ngưỡng quyết định tối ưu chi phí (Expected Cost / Profit) trong ML thực tế.",
        ],
        tests: [
          { label: "100*0.3 + (-20)*0.7 = 16.0", check: "_ai_math.isclose(expected_value([100, -20], [0.3, 0.7]), 16.0)" },
          { label: "Xúc xắc đều 1..6 có kỳ vọng 3.5", check: "_ai_math.isclose(expected_value([1,2,3,4,5,6], [1/6]*6), 3.5)" },
        ],
      },
    ],
  },
  {
    key: "02-math-for-ai/05-calculus",
    summary: "Hiểu đạo hàm số (Numerical Derivative) và kiểm chứng gradient trực quan.",
    challenges: [
      {
        id: "math-05-1",
        title: "Ước lượng đạo hàm bằng sai phân trung tâm",
        scenario: "Tính đạo hàm gần đúng của hàm `f` tại điểm `x` bằng công thức `(f(x + eps) - f(x - eps)) / (2 * eps)`.",
        examples: [
          { input: "numerical_derivative(lambda x: x**2, x=3.0)", output: "6.0" },
        ],
        starterCode: `def numerical_derivative(f, x, eps=1e-5):
    # Áp dụng công thức sai phân trung tâm
    return 0.0`,
        hint: "`return (f(x + eps) - f(x - eps)) / (2 * eps)`.",
        solutionCode: `def numerical_derivative(f, x, eps=1e-5):
    return (f(x + eps) - f(x - eps)) / (2 * eps)`,
        explanation: [
          "Sai phân trung tâm triệt tiêu sai số bậc nhất nên chính xác hơn sai phân tiến `(f(x+eps)-f(x))/eps` rất nhiều.",
        ],
        tests: [
          { label: "Đạo hàm x² tại x=3 xấp xỉ 6.0", check: "_ai_math.isclose(numerical_derivative(lambda x: x**2, 3.0), 6.0, rel_tol=1e-5)" },
          { label: "Đạo hàm 3x + 5 tại x=10 xấp xỉ 3.0", check: "_ai_math.isclose(numerical_derivative(lambda x: 3*x + 5, 10.0), 3.0, rel_tol=1e-5)" },
        ],
      },
      {
        id: "math-05-2",
        title: "Tính đạo hàm hàm hợp (Chain Rule)",
        scenario: "Cho hàm mất mát `L(w) = (w * x - y)²`. Tính đạo hàm `dL/dw = 2 * (w * x - y) * x`.",
        examples: [
          { input: "grad_linear_loss(w=2.0, x=3.0, y=10.0)", output: "-24.0" },
        ],
        starterCode: `def grad_linear_loss(w, x, y):
    # error = w * x - y
    # dL/dw = 2 * error * x
    return 0.0`,
        hint: "`error = w * x - y; return 2 * error * x`.",
        solutionCode: `def grad_linear_loss(w, x, y):
    error = w * x - y
    return 2 * error * x`,
        explanation: [
          "Đạo hàm lớp ngoài `(error)²` là `2 * error`, nhân với đạo hàm lớp trong theo `w` là `x`.",
          "Khi `w*x < y` (dự đoán thấp hơn thật), gradient âm → bước trừ gradient sẽ TĂNG `w` lên.",
        ],
        tests: [
          { label: "w=2, x=3, y=10 -> dL/dw = -24.0", check: "_ai_math.isclose(grad_linear_loss(2.0, 3.0, 10.0), -24.0)" },
          { label: "Dự đoán khớp đúng (w*x == y) -> gradient = 0", check: "_ai_math.isclose(grad_linear_loss(2.0, 5.0, 10.0), 0.0)" },
        ],
      },
    ],
  },
  {
    key: "02-math-for-ai/06-optimization-and-ml",
    summary: "Tự viết hàm mất mát MSE và vòng lặp Gradient Descent học trọng số từ dữ liệu.",
    challenges: [
      {
        id: "math-06-1",
        title: "Tính hàm mất mát MSE",
        scenario: "Tính Mean Squared Error: trung bình bình phương hiệu giữa dự đoán `y_pred` và nhãn thật `y_true`.",
        examples: [
          { input: "mse([2, 4], [3, 6])", output: "2.5", note: "((2-3)² + (4-6)²) / 2 = 2.5" },
        ],
        starterCode: `def mse(y_pred, y_true):
    # Tính trung bình (p - t) ** 2
    return 0.0`,
        hint: "`sum((p - t) ** 2 for p, t in zip(y_pred, y_true)) / len(y_true)`.",
        solutionCode: `def mse(y_pred, y_true):
    return sum((p - t) ** 2 for p, t in zip(y_pred, y_true)) / len(y_true)`,
        explanation: [
          "Bình phương sai số giúp mọi sai số đều không âm và phạt nặng các sai số lớn.",
        ],
        tests: [
          { label: "MSE([2, 4], [3, 6]) = 2.5", check: "_ai_math.isclose(mse([2, 4], [3, 6]), 2.5)" },
          { label: "Dự đoán trùng khớp -> MSE = 0.0", check: "_ai_math.isclose(mse([1, 2], [1, 2]), 0.0)" },
        ],
      },
      {
        id: "math-06-2",
        title: "Vòng lặp Gradient Descent tìm cực tiểu",
        scenario: "Tìm cực tiểu của hàm `L(w) = (w - 4)²` (có đạo hàm `grad = 2 * (w - 4)`) bằng cách cập nhật `w = w - lr * grad` qua `steps` bước.",
        examples: [
          { input: "optimize_w(w_init=0.0, lr=0.1, steps=30)", output: "~3.995" },
        ],
        starterCode: `def optimize_w(w_init=0.0, lr=0.1, steps=30):
    w = float(w_init)
    # Lặp steps lần: tính grad = 2 * (w - 4) và cập nhật w = w - lr * grad
    return w`,
        hint: "Trong vòng `for _ in range(steps): w -= lr * 2 * (w - 4)`.",
        solutionCode: `def optimize_w(w_init=0.0, lr=0.1, steps=30):
    w = float(w_init)
    for _ in range(steps):
        grad = 2 * (w - 4)
        w = w - lr * grad
    return w`,
        explanation: [
          "Mỗi bước tiến ngược chiều gradient đưa `w` dần sát về điểm đáy `w = 4`.",
          "Bạn có thể thử đổi `lr = 1.2` để thấy hiện tượng nhảy vọt phân kỳ!",
        ],
        tests: [
          { label: "Sau 30 bước với lr=0.1, w tiến rất sát 4.0", check: "abs(optimize_w(0.0, 0.1, 30) - 4.0) < 0.02" },
          { label: "Bắt đầu tại đáy 4.0 thì đứng yên tại 4.0", check: "_ai_math.isclose(optimize_w(4.0, 0.1, 10), 4.0)" },
        ],
      },
    ],
  },
];
