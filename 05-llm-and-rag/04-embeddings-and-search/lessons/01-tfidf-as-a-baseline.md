# Bài 04.01 — Baseline lexical TF-IDF

## 1. Tại sao mọi hệ thống tìm kiếm RAG đều nên bắt đầu từ Baseline TF-IDF?

Trước khi dựng vector database hay gọi mô hình embedding nặng hàng trăm MB, một kỹ sư thực chiến luôn dựng một **baseline tìm kiếm theo từ khóa (lexical)** bằng **TF-IDF**:

- Nhanh tức thì trên CPU, chạy offline 100%, không cần API key,
- Rất mạnh khi truy vấn chứa **mã sản phẩm (`ORD-901`), mã lỗi, tên riêng, hoặc cụm từ khóa chính xác** (như `"phí thẻ"`).

Công thức **Smooth IDF** mặc định của `scikit-learn`:

$$\text{idf}(t) = \ln\!\left(\frac{1 + n}{1 + \text{df}(t)}\right) + 1$$

trong đó $n$ là tổng số tài liệu (chunk) trong kho và $\text{df}(t)$ là số tài liệu chứa từ $t$:
- Nếu một từ xuất hiện ở **tất cả các tài liệu ($\text{df} = n$)**:
  $$\text{idf} = \ln\!\left(\frac{1 + n}{1 + n}\right) + 1 = \ln(1) + 1 = 0 + 1 = \mathbf{1}$$
  (Từ xuất hiện khắp nơi có trọng số phân biệt thấp nhất!).
- Nếu $n = 3$ và từ hiếm chỉ xuất hiện ở $\text{df} = 1$ tài liệu: $\text{idf} = \ln(4/2) + 1 = \ln(2) + 1 \approx 1.693$.

## 2. Luật sống còn & Điểm yếu tự nhiên của TF-IDF

- **KHÔNG BAO GIỜ `fit` lại vectorizer trên từng câu hỏi (`query`)!**
  - `TfidfVectorizer` chỉ được `fit` **một lần trên tập chunk khi lập index** để khóa cố định bộ từ vựng (`vocabulary_`) và trọng số `idf_`.
  - Khi có câu hỏi mới đến, chỉ được gọi **`vectorizer.transform([query])`**. Nếu từ trong query không có trong từ điển, vector trả về là vector 0 (báo không tìm thấy hit dương) — tuyệt đối không `fit` lại để che giấu hiện tượng đó vì sẽ phá hỏng không gian vector của toàn bộ index!
- **Giới hạn lexical:** Nếu tài liệu viết *"Phí thẻ thành viên"* còn người dùng hỏi *"Chi phí làm thành viên"* (khác từ khóa nhưng cùng ý nghĩa), TF-IDF sẽ chấm điểm rất thấp.

> **Thử tận mắt ở Phòng thí nghiệm LLM & RAG bên trên:** mở tab **TF-IDF & Cosine**, chọn câu hỏi **`"Chi phí làm thành viên"`** và đối chiếu giữa nút **Lexical TF-IDF** (tụt xuống `0.14`) với **Semantic Cosine** (`0.86`)!

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng công thức Smooth IDF (`df = n` → `idf = 1.0`) và thử chạy `TfidfVectorizer` đúng chuẩn (`fit` trên kho tài liệu, chỉ `transform` trên query):

```python
import math
from sklearn.feature_extraction.text import TfidfVectorizer

# 1. Kiểm chứng Smooth IDF khi df = n
for n in [3, 10, 100]:
    idf_all = math.log((1 + n) / (1 + n)) + 1.0
    print(f"n={n:3d}, df={n:3d} -> smooth idf = {idf_all:.4f}")

# 2. Fit trên corpus 1 lần, chỉ transform() trên query
corpus = [
    "Phi the thanh vien moi nam la 120000 dong",
    "Ban doc duoc muon toi da 5 cuon sach trong 14 ngay",
    "Thu vien mo cua tu 8 gio den 20 gio",
]
vec = TfidfVectorizer()
doc_matrix = vec.fit_transform(corpus)

q_exact = vec.transform(["phi the thanh vien"])
q_oov = vec.transform(["gia ve gui xe may"])  # hoàn toàn ngoài từ điển -> vector 0

print("\nCosine scores cho query khớp từ khóa:", (doc_matrix @ q_exact.T).toarray().ravel().round(3))
print("Cosine scores cho query ngoài miền:  ", (doc_matrix @ q_oov.T).toarray().ravel().round(3))
```

## 4. Tự kiểm tra

**04.01A.** df=n thì smooth idf theo công thức nêu bằng bao nhiêu?

**04.01B.** Có nên fit vectorizer bằng mỗi query không?

---

**Đáp án ngắn:**

- **04.01A:** Bằng **`1`** (vì $\ln((1+n)/(1+n)) + 1 = \ln(1) + 1 = 1$).
- **04.01B:** **Không.** Vectorizer chỉ được `fit` lúc lập index trên tập tài liệu; mỗi query mới chỉ gọi `transform` để giữ nguyên cùng bộ từ vựng và cùng không gian vector với index đã lưu.

[Mục lục phần](../README.md) · [Bài trước](../../03-model-calls-and-prompts/lessons/04-timeouts-cost-and-logs.md) · [Bài tiếp](../../04-embeddings-and-search/lessons/02-cosine-and-zero-vectors.md)
