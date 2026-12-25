import type { ModuleLab } from "./module-labs";

/** Thử thách thực hành cho Chặng 05 (LLM & RAG), Chặng 06 (Tools & Workflows) và Chặng 07 (Triển khai & MLOps). */
export const LABS_PART3: ModuleLab[] = [
  // ==================== CHẶNG 05: LLM & RAG ====================
  {
    key: "05-llm-and-rag/01-language-model-basics",
    summary: "Hiểu mã hóa byte/token và quản lý ngân sách Context Window cho ứng dụng LLM.",
    challenges: [
      {
        id: "llm-01-1",
        title: "Tính ngân sách Token còn lại cho ngữ cảnh RAG",
        scenario: "Cho `context_limit`, `reserved_output` và `instruction_tokens`. Trả về số token còn lại có thể nhét tài liệu RAG (không âm; nếu tham số âm thì báo `ValueError`).",
        examples: [
          { input: "context_budget(8192, 1024, 500)", output: "6668" },
          { input: "context_budget(1000, 800, 500)", output: "0" },
        ],
        starterCode: `def context_budget(context_limit, reserved_output, instruction_tokens):
    # Kiểm tra đầu vào >= 0 và trả max(0, context_limit - reserved_output - instruction_tokens)
    return 0`,
        hint: "Kiểm tra số âm rồi trả `max(0, context_limit - reserved_output - instruction_tokens)`.",
        solutionCode: `def context_budget(context_limit, reserved_output, instruction_tokens):
    if context_limit <= 0 or reserved_output < 0 or instruction_tokens < 0:
        raise ValueError("Ngân sách token không hợp lệ")
    return max(0, context_limit - reserved_output - instruction_tokens)`,
        explanation: [
          "Luôn trừ trước `reserved_output` và `instruction_tokens` để câu trả lời không bị cắt cụt giữa chừng.",
        ],
        tests: [
          { label: "8192 - 1024 - 500 = 6668", check: "context_budget(8192, 1024, 500) == 6668" },
          { label: "Vượt giới hạn chặn về 0 (không âm)", check: "context_budget(1000, 800, 500) == 0" },
        ],
      },
      {
        id: "llm-01-2",
        title: "Ước tính chi phí lượt gọi API LLM",
        scenario: "Cho `in_tokens`, `out_tokens` và giá theo 1 triệu token (`price_in_1m`, `price_out_1m`). Trả về chi phí USD của lượt gọi đó.",
        examples: [
          { input: "call_cost_usd(2000, 500, 0.5, 1.5)", output: "0.00175" },
        ],
        starterCode: `def call_cost_usd(in_tokens, out_tokens, price_in_1m, price_out_1m):
    # Tính (in_tokens / 1e6) * price_in_1m + (out_tokens / 1e6) * price_out_1m
    return 0.0`,
        hint: "`(in_tokens * price_in_1m + out_tokens * price_out_1m) / 1_000_000`.",
        solutionCode: `def call_cost_usd(in_tokens, out_tokens, price_in_1m, price_out_1m):
    return (in_tokens * price_in_1m + out_tokens * price_out_1m) / 1_000_000`,
        explanation: [
          "Output token thường đắt gấp 3–5 lần input token — luôn theo dõi cả hai để kiểm soát hóa đơn AI.",
        ],
        tests: [
          { label: "2000 in + 500 out -> $0.00175", check: "_ai_math.isclose(call_cost_usd(2000, 500, 0.5, 1.5), 0.00175)" },
          { label: "0 token -> $0.0", check: "call_cost_usd(0, 0, 1.0, 3.0) == 0.0" },
        ],
      },
    ],
  },
  {
    key: "05-llm-and-rag/02-transformer-and-generation",
    summary: "Mô phỏng Causal Mask trong Self-Attention và điều chỉnh Temperature trước Softmax.",
    challenges: [
      {
        id: "llm-02-1",
        title: "Áp dụng Mặt nạ nhân quả (Causal Mask)",
        scenario: "Cho ma trận điểm Attention vuông `n × n`. Đặt mọi vị trí tương lai (`j > i`) thành `-1e9` để token không nhìn lén token sau.",
        examples: [
          { input: "apply_causal_mask([[1, 2], [3, 4]])", output: "[[1, -1e9], [3, 4]]" },
        ],
        starterCode: `def apply_causal_mask(scores):
    # Với mỗi hàng i, cột j: nếu j > i gán -1e9, ngược lại giữ scores[i][j]
    return []`,
        hint: "`[[-1e9 if j > i else val for j, val in enumerate(row)] for i, row in enumerate(scores)]`.",
        solutionCode: `def apply_causal_mask(scores):
    return [
        [-1e9 if j > i else val for j, val in enumerate(row)]
        for i, row in enumerate(scores)
    ]`,
        explanation: [
          "Khi đưa `-1e9` qua Softmax, trọng số chú ý tới token tương lai bằng đúng 0 — đó là nguyên lý GPT/Llama.",
        ],
        tests: [
          { label: "Che tam giác trên j > i bằng -1e9", check: "apply_causal_mask([[1, 2], [3, 4]]) == [[1, -1e9], [3, 4]]" },
          { label: "Đường chéo và tam giác dưới giữ nguyên", check: "apply_causal_mask([[5]]) == [[5]]" },
        ],
      },
      {
        id: "llm-02-2",
        title: "Chia Temperature trước Softmax",
        scenario: "Chia từng logit cho `temperature` (> 0) rồi tính phân phối xác suất Softmax ổn định số học.",
        examples: [
          { input: "temp_softmax([2.0, 1.0], temperature=0.5)", output: "[0.8808, 0.1192]", note: "Nhọn hơn so với T=1" },
        ],
        starterCode: `import math

def temp_softmax(logits, temperature=1.0):
    scaled = [x / temperature for x in logits]
    # Trừ max(scaled) rồi tính exp và chia tổng
    return []`,
        hint: "`m = max(scaled); exps = [math.exp(x - m) for x in scaled]; s = sum(exps); return [e / s for e in exps]`.",
        solutionCode: `import math

def temp_softmax(logits, temperature=1.0):
    scaled = [x / temperature for x in logits]
    m = max(scaled)
    exps = [math.exp(x - m) for x in scaled]
    total = sum(exps)
    return [e / total for e in exps]`,
        explanation: [
          "Temperature càng thấp, xác suất dồn càng mạnh vào token điểm cao nhất (ít ngẫu nhiên, ít bịa hơn).",
        ],
        tests: [
          { label: "T=0.5 cho xác suất token đầu cao hơn T=2.0", check: "temp_softmax([2.0, 1.0], 0.5)[0] > temp_softmax([2.0, 1.0], 2.0)[0]" },
          { label: "Tổng xác suất luôn bằng 1", check: "_ai_math.isclose(sum(temp_softmax([3.0, 1.0, 0.5], 0.7)), 1.0)" },
        ],
      },
    ],
  },
  {
    key: "05-llm-and-rag/03-model-calls-and-prompts",
    summary: "Bóc tách JSON an toàn từ phản hồi LLM và xác thực các mã trích dẫn hợp lệ.",
    challenges: [
      {
        id: "llm-03-1",
        title: "Parse JSON an toàn từ phản hồi có bọc ```json",
        scenario: "LLM hay trả JSON bọc trong khối Markdown ```json ... ```. Viết hàm bóc sạch vỏ và trả về dict Python (nếu lỗi trả `None`).",
        examples: [
          { input: 'extract_json("```json\\n{\\"ok\\": true}\\n```")', output: '{"ok": True}' },
        ],
        starterCode: `import json, re

def extract_json(text):
    # Tìm đoạn từ { đầu tiên tới } cuối cùng rồi gọi json.loads
    return None`,
        hint: "Tìm `start = text.find('{')`, `end = text.rfind('}')`; bọc `json.loads` trong `try/except`.",
        solutionCode: `import json

def extract_json(text):
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None`,
        explanation: [
          "Bóc giữa `{` và `}` kết hợp `try/except` cứu rất nhiều trường hợp LLM viết thêm lời chào quanh JSON.",
        ],
        tests: [
          { label: "Bóc JSON từ khối Markdown fence", check: 'extract_json("Đây là kết quả:\\n```json\\n{\\"ok\\": true}\\n```") == {"ok": True}' },
          { label: "Chuỗi hỏng trả về None không crash", check: 'extract_json("không phải json") is None' },
        ],
      },
      {
        id: "llm-03-2",
        title: "Kiểm tra trích dẫn không bịa mã nguồn",
        scenario: "Tìm mọi mã trích dẫn `[C1]`, `[C2]` trong câu trả lời và trả về `True` CHỈ KHI tất cả đều nằm trong tập nguồn hợp lệ `valid_ids`.",
        examples: [
          { input: 'citations_valid("Theo [C1] và [C2].", {"C1", "C2"})', output: "True" },
          { input: 'citations_valid("Theo [C9].", {"C1", "C2"})', output: "False" },
        ],
        starterCode: `import re

def citations_valid(answer, valid_ids):
    found = re.findall(r"\\[([A-Za-z0-9_-]+)\\]", answer)
    # Kiểm tra có ít nhất 1 citation và mọi citation đều thuộc valid_ids
    return False`,
        hint: "`bool(found) and all(cid in valid_ids for cid in found)`.",
        solutionCode: `import re

def citations_valid(answer, valid_ids):
    found = re.findall(r"\\[([A-Za-z0-9_-]+)\\]", answer)
    return bool(found) and all(cid in valid_ids for cid in found)`,
        explanation: [
          "Xác minh citation bằng code ngăn LLM bịa mã nguồn `[C99]` không hề có trong tài liệu đã truy xuất.",
        ],
        tests: [
          { label: "Citation khớp hoàn toàn -> True", check: 'citations_valid("Theo [C1] và [C2].", {"C1", "C2"}) is True' },
          { label: "Bịa mã [C9] -> False", check: 'citations_valid("Theo [C9].", {"C1", "C2"}) is False' },
          { label: "Không có trích dẫn nào -> False", check: 'citations_valid("Trả lời chay.", {"C1"}) is False' },
        ],
      },
    ],
  },
  {
    key: "05-llm-and-rag/04-embeddings-and-search",
    summary: "Cài đặt Reciprocal Rank Fusion (RRF) hợp nhất kết quả BM25 + Vector Search.",
    challenges: [
      {
        id: "llm-04-1",
        title: "Hợp nhất xếp hạng Hybrid bằng RRF",
        scenario: "Cho 2 danh sách `doc_id` theo thứ hạng từ BM25 và Vector. Tính điểm `1 / (k + rank)` (rank bắt đầu từ 1), cộng điểm các tài liệu trùng và trả danh sách `doc_id` sắp xếp giảm dần.",
        examples: [
          { input: 'rrf_merge(["d1","d2"], ["d2","d3"], k=60)', output: '["d2", "d1", "d3"]' },
        ],
        starterCode: `def rrf_merge(bm25_ids, vec_ids, k=60):
    scores = {}
    # Cộng 1 / (k + rank) cho từng danh sách rồi sort giảm dần theo điểm
    return []`,
        hint: "Duyệt `for ranked in (bm25_ids, vec_ids): for rank, doc in enumerate(ranked, 1): scores[doc] = scores.get(doc, 0.0) + 1 / (k + rank)`.",
        solutionCode: `def rrf_merge(bm25_ids, vec_ids, k=60):
    scores = {}
    for ranked in (bm25_ids, vec_ids):
        for rank, doc_id in enumerate(ranked, 1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda d: (-scores[d], d))`,
        explanation: [
          "Tài liệu `d2` xuất hiện ở cả hai danh sách nên nhận tổng điểm cao nhất và vươn lên hạng 1 mà không cần chuẩn hóa thang điểm!",
        ],
        tests: [
          { label: "d2 xuất hiện ở cả hai -> đứng đầu", check: 'rrf_merge(["d1","d2"], ["d2","d3"], 60)[0] == "d2"' },
          { label: "Gồm đủ 3 tài liệu duy nhất", check: 'set(rrf_merge(["d1","d2"], ["d2","d3"], 60)) == {"d1","d2","d3"}' },
        ],
      },
      {
        id: "llm-04-2",
        title: "Tìm Top-k đoạn văn theo từ khóa giao nhau",
        scenario: "Đếm số từ khóa chung giữa câu hỏi `query` và mỗi đoạn trong `chunks` (không phân biệt hoa/thường), trả về `k` đoạn khớp cao nhất.",
        examples: [
          { input: 'keyword_top_k("hoàn tiền đơn", ["Chính sách bảo hành", "Quy định hoàn tiền đơn hàng"], 1)', output: '["Quy định hoàn tiền đơn hàng"]' },
        ],
        starterCode: `def keyword_top_k(query, chunks, k=1):
    q_words = set(query.lower().split())
    # Sắp xếp chunks theo số từ giao nhau len(q_words & set(c.lower().split())) giảm dần
    return []`,
        hint: "`sorted(chunks, key=lambda c: len(q_words & set(c.lower().split())), reverse=True)[:k]`.",
        solutionCode: `def keyword_top_k(query, chunks, k=1):
    q_words = set(query.lower().split())
    return sorted(
        chunks,
        key=lambda c: len(q_words & set(c.lower().split())),
        reverse=True,
    )[:k]`,
        explanation: [
          "Baseline từ khóa đơn giản cực hữu ích để kiểm chứng xem Embedding search có thực sự tốt hơn không.",
        ],
        tests: [
          { label: "Chọn đúng đoạn chứa 'hoàn tiền đơn'", check: 'keyword_top_k("hoàn tiền đơn", ["Chính sách bảo hành", "Quy định hoàn tiền đơn hàng"], 1) == ["Quy định hoàn tiền đơn hàng"]' },
        ],
      },
    ],
  },
  {
    key: "05-llm-and-rag/05-documents-and-indexing",
    summary: "Cài đặt Chunking có chồng lấn (Overlap) và lọc quyền truy cập RBAC trước truy xuất.",
    challenges: [
      {
        id: "llm-05-1",
        title: "Chia văn bản thành Chunk có Overlap",
        scenario: "Chia chuỗi `text` theo từng đoạn dài `chunk_size` ký tự với bước trượt `step = chunk_size - overlap`.",
        examples: [
          { input: 'chunk_text("abcdefgh", chunk_size=4, overlap=1)', output: '["abcd", "defg", "gh"]' },
        ],
        starterCode: `def chunk_text(text, chunk_size=4, overlap=1):
    step = chunk_size - overlap
    # Duyệt i = 0, step, 2*step... và cắt text[i : i + chunk_size]
    return []`,
        hint: "Nếu `not text` trả `[]`; dùng `range(0, len(text), step)`.",
        solutionCode: `def chunk_text(text, chunk_size=4, overlap=1):
    if not text:
        return []
    step = max(1, chunk_size - overlap)
    return [text[i : i + chunk_size] for i in range(0, len(text), step)]`,
        explanation: [
          "Overlap giữ mạch câu ở ranh giới hai chunk để câu trả lời không bị đứt gãy ngữ nghĩa.",
        ],
        tests: [
          { label: '"abcdefgh" (size=4, overlap=1) -> ["abcd","defg","gh"]', check: 'chunk_text("abcdefgh", 4, 1) == ["abcd", "defg", "gh"]' },
          { label: "Văn bản rỗng -> []", check: 'chunk_text("", 4, 1) == []' },
        ],
      },
      {
        id: "llm-05-2",
        title: "Lọc tài liệu theo quyền phòng ban (RBAC Pre-Filter)",
        scenario: "Chỉ giữ lại các chunk có `chunk['dept'] == 'public'` hoặc thuộc tập quyền `user_depts` của nhân viên.",
        examples: [
          { input: 'filter_by_acl([{"id":1,"dept":"hr"},{"id":2,"dept":"public"}], {"sales"})', output: '[{"id":2,"dept":"public"}]' },
        ],
        starterCode: `def filter_by_acl(chunks, user_depts):
    # Giữ chunk nếu dept == "public" hoặc dept nằm trong user_depts
    return []`,
        hint: "`[c for c in chunks if c['dept'] == 'public' or c['dept'] in user_depts]`.",
        solutionCode: `def filter_by_acl(chunks, user_depts):
    return [c for c in chunks if c.get("dept") == "public" or c.get("dept") in user_depts]`,
        explanation: [
          "Lọc quyền ngay ở tầng truy xuất đảm bảo dữ liệu phòng ban khác không bao giờ lọt vào prompt của LLM.",
        ],
        tests: [
          { label: "Nhân viên sales chỉ thấy public, không thấy hr", check: 'filter_by_acl([{"id":1,"dept":"hr"},{"id":2,"dept":"public"}], {"sales"}) == [{"id":2,"dept":"public"}]' },
          { label: "Nhân viên hr thấy cả hr và public", check: 'len(filter_by_acl([{"id":1,"dept":"hr"},{"id":2,"dept":"public"}], {"hr"})) == 2' },
        ],
      },
    ],
  },
  {
    key: "05-llm-and-rag/06-rag-and-grounding",
    summary: "Cài đặt chốt Abstention (từ chối khi thiếu bằng chứng) và đóng gói Context theo ngân sách.",
    challenges: [
      {
        id: "llm-06-1",
        title: "Quyết định trả lời hay Từ chối (Abstention Gate)",
        scenario: "Cho danh sách điểm liên quan của các chunk đã truy xuất. Trả về `True` (từ chối trả lời) nếu rỗng hoặc điểm cao nhất `< threshold`.",
        examples: [
          { input: "should_abstain([0.22, 0.18], 0.45)", output: "True" },
          { input: "should_abstain([0.78, 0.51], 0.45)", output: "False" },
        ],
        starterCode: `def should_abstain(scores, threshold=0.45):
    # Trả True nếu scores rỗng hoặc max(scores) < threshold
    return True`,
        hint: "`return not scores or max(scores) < threshold`.",
        solutionCode: `def should_abstain(scores, threshold=0.45):
    return not scores or max(scores) < threshold`,
        explanation: [
          "Chủ động từ chối khi điểm truy xuất thấp là lá chắn mạnh nhất chống bịa đặt (hallucination).",
        ],
        tests: [
          { label: "Điểm cao nhất 0.22 < 0.45 -> từ chối (True)", check: "should_abstain([0.22, 0.18], 0.45) is True" },
          { label: "Điểm 0.78 >= 0.45 -> được trả lời (False)", check: "should_abstain([0.78, 0.51], 0.45) is False" },
          { label: "Danh sách rỗng -> từ chối (True)", check: "should_abstain([], 0.45) is True" },
        ],
      },
      {
        id: "llm-06-2",
        title: "Đóng gói Context theo giới hạn ký tự",
        scenario: "Gom lần lượt các đoạn văn trong `chunks` cho tới khi tổng độ dài chạm `max_chars` (không thêm đoạn làm vượt ngân sách).",
        examples: [
          { input: 'pack_context(["aaa", "bbbb", "ccc"], max_chars=7)', output: '["aaa", "bbbb"]' },
        ],
        starterCode: `def pack_context(chunks, max_chars=200):
    packed = []
    used = 0
    # Duyệt từng đoạn: nếu used + len(c) <= max_chars thì thêm vào packed
    return packed`,
        hint: "Kiểm tra `if used + len(c) <= max_chars: packed.append(c); used += len(c)`.",
        solutionCode: `def pack_context(chunks, max_chars=200):
    packed = []
    used = 0
    for c in chunks:
        if used + len(c) <= max_chars:
            packed.append(c)
            used += len(c)
    return packed`,
        explanation: [
          "Đóng gói theo ngân sách ưu tiên chunk xếp hạng cao nhất và tránh cắt ngang giữa câu.",
        ],
        tests: [
          { label: "Gom vừa khít 7 ký tự -> ['aaa', 'bbbb']", check: 'pack_context(["aaa", "bbbb", "ccc"], 7) == ["aaa", "bbbb"]' },
          { label: "Ngân sách nhỏ hơn mọi đoạn -> []", check: 'pack_context(["abcdef"], 3) == []' },
        ],
      },
    ],
  },
  {
    key: "05-llm-and-rag/07-evaluation-and-improvement",
    summary: "Tự tính hai chỉ số vàng đánh giá RAG: Recall@k và MRR (Mean Reciprocal Rank).",
    challenges: [
      {
        id: "llm-07-1",
        title: "Tính Recall@k cho tập câu hỏi RAG",
        scenario: "Cho danh sách kết quả `retrieved_lists` và nhãn đúng `gold_ids`. Tính tỷ lệ câu hỏi mà `gold_id` xuất hiện trong `k` kết quả đầu.",
        examples: [
          { input: 'recall_at_k([["a","b"], ["c","d"]], ["b", "x"], k=2)', output: "0.5" },
        ],
        starterCode: `def recall_at_k(retrieved_lists, gold_ids, k=5):
    # Đếm số câu có gold in retrieved[:k] rồi chia tổng số câu
    return 0.0`,
        hint: "`hits = sum(1 for r, g in zip(retrieved_lists, gold_ids) if g in r[:k]); return hits / len(gold_ids)`.",
        solutionCode: `def recall_at_k(retrieved_lists, gold_ids, k=5):
    if not gold_ids:
        return 0.0
    hits = sum(1 for retrieved, gold in zip(retrieved_lists, gold_ids) if gold in retrieved[:k])
    return hits / len(gold_ids)`,
        explanation: [
          "Recall@k đo bộ tìm kiếm có kéo đúng tài liệu chứa câu trả lời lên Top-k hay không trước khi đưa cho LLM.",
        ],
        tests: [
          { label: "Trúng 1/2 câu ở Top-2 -> 0.5", check: '_ai_math.isclose(recall_at_k([["a","b"], ["c","d"]], ["b", "x"], 2), 0.5)' },
          { label: "Ở Top-1 trượt 'b' -> 0.0", check: '_ai_math.isclose(recall_at_k([["a","b"], ["c","d"]], ["b", "x"], 1), 0.0)' },
        ],
      },
      {
        id: "llm-07-2",
        title: "Tính MRR (Mean Reciprocal Rank)",
        scenario: "Với mỗi câu hỏi, nếu `gold` đứng ở vị trí `rank` (1-based) thì ghi điểm `1 / rank`, không thấy thì `0`. Trả về điểm trung bình.",
        examples: [
          { input: 'mrr([["a","b"], ["x","y","z"]], ["a", "z"])', output: "0.6667", note: "(1/1 + 1/3) / 2" },
        ],
        starterCode: `def mrr(retrieved_lists, gold_ids):
    total = 0.0
    # Với mỗi cặp (retrieved, gold): nếu gold in retrieved thì cộng 1 / (retrieved.index(gold) + 1)
    return 0.0`,
        hint: "`total += 1.0 / (r.index(g) + 1)` nếu `g in r`, cuối cùng chia `len(gold_ids)`.",
        solutionCode: `def mrr(retrieved_lists, gold_ids):
    if not gold_ids:
        return 0.0
    total = 0.0
    for retrieved, gold in zip(retrieved_lists, gold_ids):
        if gold in retrieved:
            total += 1.0 / (retrieved.index(gold) + 1)
    return total / len(gold_ids)`,
        explanation: [
          "MRR thưởng cao hơn hẳn khi tài liệu đúng được Reranker đẩy lên hạng #1 thay vì hạng #4.",
        ],
        tests: [
          { label: "Hạng #1 và #3 -> (1 + 1/3)/2 = 2/3", check: '_ai_math.isclose(mrr([["a","b"], ["x","y","z"]], ["a", "z"]), 2/3)' },
          { label: "Không tìm thấy gì -> 0.0", check: '_ai_math.isclose(mrr([["a"]], ["z"]), 0.0)' },
        ],
      },
    ],
  },
  {
    key: "05-llm-and-rag/08-rag-project-and-api",
    summary: "Định dạng payload API RAG chuẩn có câu trả lời, nguồn trích dẫn và cờ `grounded`.",
    challenges: [
      {
        id: "llm-08-1",
        title: "Dựng phản hồi RAG API có cấu trúc",
        scenario: "Nếu `citations` rỗng, trả về câu từ chối chuẩn với `grounded: False`; ngược lại trả câu trả lời kèm `grounded: True`.",
        examples: [
          { input: 'build_rag_response("Được đổi trong 7 ngày.", ["C1"])', output: '{"answer":"Được đổi trong 7 ngày.","citations":["C1"],"grounded":True}' },
        ],
        starterCode: `def build_rag_response(answer, citations):
    # Nếu citations rỗng -> grounded=False và thông báo chưa đủ căn cứ
    return {}`,
        hint: "Kiểm tra `if not citations:` trả thông báo từ chối chuẩn.",
        solutionCode: `def build_rag_response(answer, citations):
    if not citations:
        return {
            "answer": "Hiện chưa đủ căn cứ trong tài liệu để trả lời chính xác.",
            "citations": [],
            "grounded": False,
        }
    return {"answer": answer, "citations": list(citations), "grounded": True}`,
        explanation: [
          "Contract rõ ràng giúp frontend hiển thị huy hiệu 'Có nguồn đối chiếu' hoặc cảnh báo 'Thiếu tài liệu'.",
        ],
        tests: [
          { label: "Có nguồn -> grounded=True", check: 'build_rag_response("OK", ["C1"])["grounded"] is True' },
          { label: "Không nguồn -> grounded=False", check: 'build_rag_response("Đoán bừa", [])["grounded"] is False' },
        ],
      },
      {
        id: "llm-08-2",
        title: "Khử trùng nguồn trích dẫn giữ thứ tự",
        scenario: "Giữ danh sách mã nguồn trích dẫn duy nhất theo thứ tự xuất hiện đầu tiên.",
        examples: [
          { input: 'unique_citations(["C2", "C1", "C2", "C3"])', output: '["C2", "C1", "C3"]' },
        ],
        starterCode: `def unique_citations(ids):
    # Dùng dict.fromkeys(ids) để khử trùng giữ thứ tự
    return []`,
        hint: "`list(dict.fromkeys(ids))`.",
        solutionCode: `def unique_citations(ids):
    return list(dict.fromkeys(ids))`,
        explanation: [
          "`dict.fromkeys` trong Python 3.7+ giữ nguyên thứ tự chèn, gọn đúng 1 dòng.",
        ],
        tests: [
          { label: "['C2','C1','C2','C3'] -> ['C2','C1','C3']", check: 'unique_citations(["C2", "C1", "C2", "C3"]) == ["C2", "C1", "C3"]' },
        ],
      },
    ],
  },

  // ==================== CHẶNG 06: TOOLS & WORKFLOWS ====================
  {
    key: "06-tools-and-workflows/01-tools-and-workflows",
    summary: "Phân tách đề xuất của LLM với bộ thực thi công cụ (Tool Dispatcher) có kiểm soát ở server.",
    challenges: [
      {
        id: "wf-01-1",
        title: "Bộ điều phối Tool an toàn (Tool Dispatcher)",
        scenario: "Chỉ gọi hàm nằm trong dict `registry` đã đăng ký; nếu tên tool lạ trả `{'ok': False, 'error': 'unknown_tool'}`.",
        examples: [
          { input: 'dispatch_tool({"add": lambda a, b: a + b}, "add", {"a": 2, "b": 3})', output: '{"ok": True, "result": 5}' },
        ],
        starterCode: `def dispatch_tool(registry, tool_name, args):
    # Kiểm tra tool_name in registry trước khi gọi registry[tool_name](**args)
    return {"ok": False, "error": "unknown_tool"}`,
        hint: "Nếu `tool_name not in registry` trả lỗi; ngược lại gọi `registry[tool_name](**args)`.",
        solutionCode: `def dispatch_tool(registry, tool_name, args):
    fn = registry.get(tool_name)
    if fn is None:
        return {"ok": False, "error": "unknown_tool"}
    return {"ok": True, "result": fn(**args)}`,
        explanation: [
          "Server chỉ cho phép chạy đúng hàm đã khai báo trong `registry`, không bao giờ dùng `eval()` lên tên hàm từ LLM.",
        ],
        tests: [
          { label: "Gọi đúng tool 'add' -> ok=True, result=5", check: 'dispatch_tool({"add": lambda a, b: a + b}, "add", {"a": 2, "b": 3}) == {"ok": True, "result": 5}' },
          { label: "Tool lạ bị chặn an toàn", check: 'dispatch_tool({}, "drop_db", {}) == {"ok": False, "error": "unknown_tool"}' },
        ],
      },
      {
        id: "wf-01-2",
        title: "Phân loại công cụ Đọc vs Ghi tác động ngoài",
        scenario: "Trả về `True` nếu `tool_name` nằm trong nhóm cần duyệt tay (`write_tools`), ngược lại `False`.",
        examples: [
          { input: 'needs_approval("create_refund", {"create_refund", "send_email"})', output: "True" },
        ],
        starterCode: `def needs_approval(tool_name, write_tools):
    return False`,
        hint: "`return tool_name in write_tools`.",
        solutionCode: `def needs_approval(tool_name, write_tools):
    return tool_name in write_tools`,
        explanation: [
          "Phân tầng quyền đọc tự động vs ghi cần duyệt tay là nền tảng của Human-in-the-Loop.",
        ],
        tests: [
          { label: "create_refund cần duyệt", check: 'needs_approval("create_refund", {"create_refund", "send_email"}) is True' },
          { label: "lookup_order chạy tự động", check: 'needs_approval("lookup_order", {"create_refund", "send_email"}) is False' },
        ],
      },
    ],
  },
  {
    key: "06-tools-and-workflows/02-contracts-and-permissions",
    summary: "Cưỡng chế Allowlist theo bước và tiêm Trusted Context chống leo thang quyền (IDOR).",
    challenges: [
      {
        id: "wf-02-1",
        title: "Tiêm Trusted Context đè tham số từ LLM",
        scenario: "Ghi đè khóa `user_id` trong `llm_args` bằng `session_user_id` đã xác thực từ server (không sửa trực tiếp dict đầu vào).",
        examples: [
          { input: 'inject_trusted_user({"order_id":"ORD-1","user_id":"victim"}, "real_u1")', output: '{"order_id":"ORD-1","user_id":"real_u1"}' },
        ],
        starterCode: `def inject_trusted_user(llm_args, session_user_id):
    # Tạo bản sao dict(llm_args) và gán user_id = session_user_id
    return {}`,
        hint: "`return {**llm_args, 'user_id': session_user_id}`.",
        solutionCode: `def inject_trusted_user(llm_args, session_user_id):
    return {**llm_args, "user_id": session_user_id}`,
        explanation: [
          "Kể cả khi kẻ tấn công prompt-inject lừa LLM gửi `user_id='victim'`, server vẫn ghi đè bằng danh tính phiên thật.",
        ],
        tests: [
          { label: "Đè user_id từ LLM bằng session_user_id", check: 'inject_trusted_user({"order_id":"1","user_id":"victim"}, "u1") == {"order_id":"1","user_id":"u1"}' },
          { label: "Thêm user_id ngay cả khi LLM chưa truyền", check: 'inject_trusted_user({"order_id":"1"}, "u2")["user_id"] == "u2"' },
        ],
      },
      {
        id: "wf-02-2",
        title: "Kiểm tra Allowlist theo trạng thái",
        scenario: "Kiểm tra xem `tool_name` có được phép chạy ở bước `step` dựa trên bảng `step_allowlist` hay không.",
        examples: [
          { input: 'is_allowed("draft", "lookup", {"draft": {"lookup"}, "publish": {"send"}})', output: "True" },
        ],
        starterCode: `def is_allowed(step, tool_name, step_allowlist):
    return False`,
        hint: "`return tool_name in step_allowlist.get(step, set())`.",
        solutionCode: `def is_allowed(step, tool_name, step_allowlist):
    return tool_name in step_allowlist.get(step, set())`,
        explanation: [
          "Allowlist theo từng bước đảm bảo bước soạn nháp không bao giờ gọi nhầm công cụ gửi/thanh toán.",
        ],
        tests: [
          { label: "Đúng bước cho phép -> True", check: 'is_allowed("draft", "lookup", {"draft": {"lookup"}}) is True' },
          { label: "Gọi send ở bước draft bị chặn -> False", check: 'is_allowed("draft", "send", {"draft": {"lookup"}, "publish": {"send"}}) is False' },
        ],
      },
    ],
  },
  {
    key: "06-tools-and-workflows/03-workflow-and-state",
    summary: "Chuyển trạng thái hợp lệ (State Machine) và khóa đúng bản nháp đã duyệt (Hash Check).",
    challenges: [
      {
        id: "wf-03-1",
        title: "Kiểm tra chuyển trạng thái hợp lệ",
        scenario: "Chỉ cho phép chuyển trạng thái theo bảng `transitions`: `draft -> pending_approval -> approved/rejected`. Trả `True/False`.",
        examples: [
          { input: 'can_transition("draft", "pending_approval")', output: "True" },
          { input: 'can_transition("draft", "approved")', output: "False" },
        ],
        starterCode: `def can_transition(current, nxt):
    allowed = {
        "draft": {"pending_approval"},
        "pending_approval": {"approved", "rejected"},
    }
    return False`,
        hint: "`return nxt in allowed.get(current, set())`.",
        solutionCode: `def can_transition(current, nxt):
    allowed = {
        "draft": {"pending_approval"},
        "pending_approval": {"approved", "rejected"},
    }
    return nxt in allowed.get(current, set())`,
        explanation: [
          "State machine chặn nhảy cóc từ `draft` thẳng sang `approved` mà bỏ qua bước duyệt.",
        ],
        tests: [
          { label: "draft -> pending_approval hợp lệ", check: 'can_transition("draft", "pending_approval") is True' },
          { label: "Nhảy cóc draft -> approved bị chặn", check: 'can_transition("draft", "approved") is False' },
        ],
      },
      {
        id: "wf-03-2",
        title: "Xác minh bản nháp không bị sửa sau khi duyệt",
        scenario: "Băm SHA-256 chuỗi nội dung bản nháp và so khớp với `approved_hash` đã lưu lúc người duyệt bấm nút.",
        examples: [
          { input: 'draft_matches("Hoàn 100k", sha256("Hoàn 100k"))', output: "True" },
        ],
        starterCode: `import hashlib

def draft_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def draft_matches(text, approved_hash):
    # So sánh draft_hash(text) với approved_hash
    return False`,
        hint: "`return draft_hash(text) == approved_hash`.",
        solutionCode: `import hashlib

def draft_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def draft_matches(text, approved_hash):
    return draft_hash(text) == approved_hash`,
        explanation: [
          "Đảm bảo hành động thực thi khớp từng ký tự với bản nháp người duyệt đã xem.",
        ],
        tests: [
          { label: "Nội dung giữ nguyên -> khớp True", check: 'draft_matches("Hoàn 100k", draft_hash("Hoàn 100k")) is True' },
          { label: "Bị sửa thành Hoàn 900k -> False", check: 'draft_matches("Hoàn 900k", draft_hash("Hoàn 100k")) is False' },
        ],
      },
    ],
  },
  {
    key: "06-tools-and-workflows/04-errors-and-recovery",
    summary: "Phân loại lỗi tạm thời (Retryable) và tính thời gian chờ Exponential Backoff.",
    challenges: [
      {
        id: "wf-04-1",
        title: "Phân loại mã HTTP nên Retry hay Dừng ngay",
        scenario: "Trả về `True` cho lỗi tạm thời (`429`, `502`, `503`, `504`), trả về `False` cho lỗi phía client (`400`, `401`, `403`, `404`).",
        examples: [
          { input: "is_retryable_status(429)", output: "True" },
          { input: "is_retryable_status(401)", output: "False" },
        ],
        starterCode: `def is_retryable_status(code):
    return False`,
        hint: "`return code in {429, 502, 503, 504}`.",
        solutionCode: `def is_retryable_status(code):
    return code in {429, 502, 503, 504}`,
        explanation: [
          "Retry lỗi 401/400 chỉ tốn tài nguyên và dễ bị khóa tài khoản; chỉ retry lỗi nghẽn/mạng tạm thời.",
        ],
        tests: [
          { label: "429 và 503 nên retry", check: "is_retryable_status(429) and is_retryable_status(503)" },
          { label: "400 và 401 không retry", check: "not is_retryable_status(400) and not is_retryable_status(401)" },
        ],
      },
      {
        id: "wf-04-2",
        title: "Tính thời gian chờ Exponential Backoff có trần",
        scenario: "Tính `min(max_delay, base * (2 ** attempt))` cho lần thử `attempt` (0, 1, 2...).",
        examples: [
          { input: "backoff_delay(attempt=3, base=0.5, max_delay=3.0)", output: "3.0" },
        ],
        starterCode: `def backoff_delay(attempt, base=0.5, max_delay=10.0):
    return 0.0`,
        hint: "`return min(max_delay, base * (2 ** attempt))`.",
        solutionCode: `def backoff_delay(attempt, base=0.5, max_delay=10.0):
    return min(max_delay, base * (2 ** attempt))`,
        explanation: [
          "Tăng lũy thừa giúp server đích có thời gian thở, còn `max_delay` đảm bảo không chờ quá lâu.",
        ],
        tests: [
          { label: "attempt=0 -> 0.5s, attempt=2 -> 2.0s", check: "backoff_delay(0, 0.5, 10.0) == 0.5 and backoff_delay(2, 0.5, 10.0) == 2.0" },
          { label: "Bị chặn bởi max_delay=3.0", check: "backoff_delay(5, 0.5, 3.0) == 3.0" },
        ],
      },
    ],
  },
  {
    key: "06-tools-and-workflows/05-idempotency-and-transactions",
    summary: "Cài đặt Idempotency-Key chống tạo trùng khi retry và Optimistic Locking chống ghi đè.",
    challenges: [
      {
        id: "wf-05-1",
        title: "Chống hoàn tiền trùng bằng Idempotency Ledger",
        scenario: "Nếu `key` đã có trong dict `ledger`, trả lại ngay kết quả cũ mà KHÔNG tăng `counter`. Ngược lại tạo biên nhận mới và lưu vào `ledger`.",
        examples: [
          { input: 'execute_idempotent({}, "k1", 100)', output: '{"key":"k1","amount":100,"replayed":False}' },
        ],
        starterCode: `def execute_idempotent(ledger, key, amount):
    # Nếu key in ledger -> trả bản cũ kèm replayed=True
    # Ngược lại lưu vào ledger và trả replayed=False
    return {}`,
        hint: "Lưu `ledger[key] = {'key': key, 'amount': amount}` rồi trả `{**ledger[key], 'replayed': ...}`.",
        solutionCode: `def execute_idempotent(ledger, key, amount):
    if key in ledger:
        return {**ledger[key], "replayed": True}
    record = {"key": key, "amount": amount}
    ledger[key] = record
    return {**record, "replayed": False}`,
        explanation: [
          "Nhờ lưu kết quả theo `Idempotency-Key`, mạng bị rớt và retry 3 lần vẫn chỉ tạo đúng 1 giao dịch duy nhất.",
        ],
        tests: [
          { label: "Lần đầu tạo mới (replayed=False)", check: '(lambda l: execute_idempotent(l, "k1", 100)["replayed"] is False)({})' },
          { label: "Lần hai trùng khóa trả lại bản cũ (replayed=True)", check: '(lambda l: (execute_idempotent(l, "k1", 100), execute_idempotent(l, "k1", 999))[1] == {"key":"k1","amount":100,"replayed":True})({})' },
        ],
      },
      {
        id: "wf-05-2",
        title: "Kiểm tra phiên bản chống ghi đè (409 Conflict)",
        scenario: "Cập nhật `record['status'] = new_status` và tăng `version += 1` CHỈ KHI `record['version'] == expected_version`; ngược lại trả `(409, record)`.",
        examples: [
          { input: 'update_with_version({"version":2,"status":"draft"}, 2, "done")', output: '(200, {"version":3,"status":"done"})' },
        ],
        starterCode: `def update_with_version(record, expected_version, new_status):
    # Nếu record["version"] != expected_version trả (409, record)
    return 200, record`,
        hint: "Tạo bản mới `{**record, 'status': new_status, 'version': record['version'] + 1}` khi khớp version.",
        solutionCode: `def update_with_version(record, expected_version, new_status):
    if record["version"] != expected_version:
        return 409, record
    updated = {**record, "status": new_status, "version": record["version"] + 1}
    return 200, updated`,
        explanation: [
          "Optimistic Locking bảo vệ dữ liệu khi 2 nhân viên cùng mở và bấm duyệt trên cùng một phiếu.",
        ],
        tests: [
          { label: "Khớp version 2 -> trả 200 và tăng lên 3", check: 'update_with_version({"version":2,"status":"draft"}, 2, "done") == (200, {"version":3,"status":"done"})' },
          { label: "Lệch version -> trả 409 Conflict", check: 'update_with_version({"version":3,"status":"done"}, 2, "cancel")[0] == 409' },
        ],
      },
    ],
  },
  {
    key: "06-tools-and-workflows/06-bounded-agents",
    summary: "Giới hạn ngân sách bước chạy (Budget Guard) cho Agent tránh vòng lặp vô hạn đốt tiền.",
    challenges: [
      {
        id: "wf-06-1",
        title: "Bộ kiểm soát ngân sách Agent",
        scenario: "Trả về `(True, 'ok')` nếu `steps < max_steps` VÀ `tokens < max_tokens`; ngược lại trả `(False, lý_do)`.",
        examples: [
          { input: "can_continue(steps=2, tokens=1500, max_steps=5, max_tokens=4000)", output: '(True, "ok")' },
        ],
        starterCode: `def can_continue(steps, tokens, max_steps=5, max_tokens=4000):
    # Kiểm tra cả hai giới hạn
    return True, "ok"`,
        hint: "Kiểm tra `steps >= max_steps` và `tokens >= max_tokens`.",
        solutionCode: `def can_continue(steps, tokens, max_steps=5, max_tokens=4000):
    if steps >= max_steps:
        return False, "step_limit"
    if tokens >= max_tokens:
        return False, "token_limit"
    return True, "ok"`,
        explanation: [
          "Không bao giờ thả vòng lặp `while True` cho Agent mà không có trần số bước và trần token.",
        ],
        tests: [
          { label: "Trong ngân sách -> được chạy tiếp", check: 'can_continue(2, 1500, 5, 4000)[0] is True' },
          { label: "Chạm trần bước -> dừng ngay", check: 'can_continue(5, 1000, 5, 4000) == (False, "step_limit")' },
          { label: "Chạm trần token -> dừng ngay", check: 'can_continue(2, 4500, 5, 4000) == (False, "token_limit")' },
        ],
      },
      {
        id: "wf-06-2",
        title: "Phát hiện Agent bị lặp vô ích",
        scenario: "Cho lịch sử các lần gọi `(tool_name, args_key)`. Trả về `True` nếu 2 lần gọi gần nhất giống hệt nhau (dấu hiệu kẹt vòng lặp).",
        examples: [
          { input: 'is_stuck_loop([("search","a"), ("search","a")])', output: "True" },
        ],
        starterCode: `def is_stuck_loop(history):
    # Kiểm tra len(history) >= 2 và history[-1] == history[-2]
    return False`,
        hint: "`return len(history) >= 2 and history[-1] == history[-2]`.",
        solutionCode: `def is_stuck_loop(history):
    return len(history) >= 2 and history[-1] == history[-2]`,
        explanation: [
          "Phát hiện gọi trùng tham số liên tiếp giúp ngắt vòng lặp sớm thay vì đợi cháy hết ngân sách bước.",
        ],
        tests: [
          { label: "Gọi lặp hệt nhau -> True", check: 'is_stuck_loop([("search","a"), ("search","a")]) is True' },
          { label: "Gọi khác tham số -> False", check: 'is_stuck_loop([("search","a"), ("search","b")]) is False' },
        ],
      },
    ],
  },
  {
    key: "06-tools-and-workflows/07-tracing-and-evaluation",
    summary: "Chấm quỹ đạo gọi Tool (Trajectory) và ẩn dữ liệu nhạy cảm trong Audit Log.",
    challenges: [
      {
        id: "wf-07-1",
        title: "Ẩn khóa bí mật trước khi ghi Audit Log",
        scenario: "Trả về bản sao của dict `payload`, thay giá trị mọi khóa chứa `'key'`, `'token'` hoặc `'password'` (không phân biệt hoa thường) thành `'***'`.",
        examples: [
          { input: 'redact_log({"user":"An","api_key":"secret123"})', output: '{"user":"An","api_key":"***"}' },
        ],
        starterCode: `def redact_log(payload):
    sensitive = ("key", "token", "password")
    # Tạo dict mới, che "***" nếu khóa chứa từ nhạy cảm
    return {}`,
        hint: "`{k: ('***' if any(s in k.lower() for s in sensitive) else v) for k, v in payload.items()}`.",
        solutionCode: `def redact_log(payload):
    sensitive = ("key", "token", "password")
    return {
        k: ("***" if any(s in k.lower() for s in sensitive) else v)
        for k, v in payload.items()
    }`,
        explanation: [
          "Ghi log rất cần để debug Agent, nhưng phải luôn có lớp redaction chặn rò rỉ secret/PII.",
        ],
        tests: [
          { label: "Che api_key và giữ nguyên user", check: 'redact_log({"user":"An","api_key":"secret"}) == {"user":"An","api_key":"***"}' },
          { label: "Che cả auth_TOKEN viết hoa", check: 'redact_log({"auth_TOKEN":"xyz"})["auth_TOKEN"] == "***"' },
        ],
      },
      {
        id: "wf-07-2",
        title: "Đánh giá quỹ đạo gọi Tool (Trajectory Match)",
        scenario: "Trả về `True` nếu mọi tool bắt buộc trong `expected_tools` đều xuất hiện đúng thứ tự tương đối bên trong `actual_tools`.",
        examples: [
          { input: 'trajectory_ok(["lookup", "check_policy", "refund"], ["lookup", "refund"])', output: "True" },
        ],
        starterCode: `def trajectory_ok(actual_tools, expected_tools):
    # Dùng iterator trên actual_tools: all(t in it for t in expected_tools)
    return False`,
        hint: "`it = iter(actual_tools); return all(tool in it for tool in expected_tools)`.",
        solutionCode: `def trajectory_ok(actual_tools, expected_tools):
    it = iter(actual_tools)
    return all(tool in it for tool in expected_tools)`,
        explanation: [
          "Kỹ thuật `iter()` kiểm tra dãy con có thứ tự cực gọn, xác minh Agent đã tra đơn TRƯỚC khi hoàn tiền.",
        ],
        tests: [
          { label: "Đúng thứ tự lookup -> refund -> True", check: 'trajectory_ok(["lookup", "policy", "refund"], ["lookup", "refund"]) is True' },
          { label: "Ngược thứ tự refund -> lookup -> False", check: 'trajectory_ok(["refund", "lookup"], ["lookup", "refund"]) is False' },
        ],
      },
    ],
  },
  {
    key: "06-tools-and-workflows/08-report-project-and-api",
    summary: "Tổng hợp trạng thái nhiều tác vụ và gắn mã truy vết `trace_id` cho API báo cáo.",
    challenges: [
      {
        id: "wf-08-1",
        title: "Tổng hợp trạng thái đợt chạy Workflow",
        scenario: "Cho danh sách trạng thái các bước (`'ok'`, `'failed'`, `'pending'`). Trả `'failed'` nếu có bất kỳ bước lỗi, `'pending'` nếu còn bước chờ, ngược lại `'completed'`.",
        examples: [
          { input: 'aggregate_status(["ok", "ok", "pending"])', output: '"pending"' },
        ],
        starterCode: `def aggregate_status(step_statuses):
    # Ưu tiên kiểm tra "failed" trước, rồi "pending"
    return "completed"`,
        hint: "`if 'failed' in step_statuses: return 'failed'`...",
        solutionCode: `def aggregate_status(step_statuses):
    if "failed" in step_statuses:
        return "failed"
    if "pending" in step_statuses:
        return "pending"
    return "completed"`,
        explanation: [
          "Thứ tự ưu tiên rõ ràng đảm bảo một bước lỗi không bao giờ bị che lấp bởi các bước thành công khác.",
        ],
        tests: [
          { label: "Có 1 failed -> failed", check: 'aggregate_status(["ok", "failed", "pending"]) == "failed"' },
          { label: "Còn pending -> pending", check: 'aggregate_status(["ok", "pending"]) == "pending"' },
          { label: "Tất cả ok -> completed", check: 'aggregate_status(["ok", "ok"]) == "completed"' },
        ],
      },
      {
        id: "wf-08-2",
        title: "Tính tổng độ trễ từng chặng (Span Latency)",
        scenario: "Cho danh sách `spans` (`name`, `ms`), trả về dict `{'total_ms', 'slowest'}` gồm tổng mili-giây và tên bước chậm nhất.",
        examples: [
          { input: 'latency_summary([{"name":"stt","ms":200},{"name":"llm","ms":850}])', output: '{"total_ms":1050,"slowest":"llm"}' },
        ],
        starterCode: `def latency_summary(spans):
    # Tính tổng ms và tìm span có ms lớn nhất
    return {}`,
        hint: "`total = sum(s['ms'] for s in spans); slowest = max(spans, key=lambda s: s['ms'])['name']`.",
        solutionCode: `def latency_summary(spans):
    if not spans:
        return {"total_ms": 0, "slowest": None}
    total = sum(s["ms"] for s in spans)
    slowest = max(spans, key=lambda s: s["ms"])["name"]
    return {"total_ms": total, "slowest": slowest}`,
        explanation: [
          "Đo độ trễ theo từng chặng (STT / Retrieval / LLM / TTS) cho biết ngay nút thắt cổ chai thực sự nằm ở đâu.",
        ],
        tests: [
          { label: "Xác định đúng nút thắt 'llm' (850ms)", check: 'latency_summary([{"name":"stt","ms":200},{"name":"llm","ms":850}]) == {"total_ms": 1050, "slowest": "llm"}' },
        ],
      },
    ],
  },

  // ==================== CHẶNG 07: TRIỂN KHAI & MLOPS ====================
  {
    key: "07-deployment-and-mlops/01-packaging-and-docker",
    summary: "Kiểm tra cấu hình Dockerfile an toàn và phát hiện secret lọt trong cấu hình.",
    challenges: [
      {
        id: "ops-01-1",
        title: "Kiểm toán nhanh Dockerfile chuẩn Production",
        scenario: "Cho nội dung chuỗi `dockerfile`. Trả về danh sách các cảnh báo thiếu: thiếu multi-stage (`AS `), chạy root (không có `USER `), hoặc copy `.env`.",
        examples: [
          { input: 'audit_dockerfile("FROM python:3.11-slim\\nCOPY .env .")', output: '["missing_multistage", "missing_non_root_user", "copied_env_file"]' },
        ],
        starterCode: `def audit_dockerfile(content):
    issues = []
    # Kiểm tra "AS " (multi-stage), "USER " (non-root) và ".env"
    return issues`,
        hint: "Kiểm tra lần lượt 3 điều kiện trên chuỗi `content`.",
        solutionCode: `def audit_dockerfile(content):
    issues = []
    if " AS " not in content and " as " not in content:
        issues.append("missing_multistage")
    if not any(line.strip().startswith("USER ") for line in content.splitlines()):
        issues.append("missing_non_root_user")
    if ".env" in content:
        issues.append("copied_env_file")
    return issues`,
        explanation: [
          "Tự động hóa kiểm tra Dockerfile trong CI giúp chặn lỗi bảo mật phổ biến ngay trước khi build image.",
        ],
        tests: [
          { label: "Bắt đủ 3 lỗi trên Dockerfile sơ sài", check: 'audit_dockerfile("FROM python:3.11-slim\\nCOPY .env .") == ["missing_multistage", "missing_non_root_user", "copied_env_file"]' },
          { label: "Dockerfile chuẩn sạch -> []", check: 'audit_dockerfile("FROM python:3.11 AS builder\\nFROM python:3.11-slim\\nUSER appuser") == []' },
        ],
      },
      {
        id: "ops-01-2",
        title: "Kiểm tra đủ biến môi trường lúc khởi động",
        scenario: "Nhận dict `env` và danh sách khóa bắt buộc `required`. Trả về danh sách khóa bị thiếu hoặc rỗng.",
        examples: [
          { input: 'missing_env({"PORT":"8000","API_KEY":""}, ["PORT","API_KEY"])', output: '["API_KEY"]' },
        ],
        starterCode: `def missing_env(env, required):
    return []`,
        hint: "`[k for k in required if not str(env.get(k, '')).strip()]`.",
        solutionCode: `def missing_env(env, required):
    return [k for k in required if not str(env.get(k, "")).strip()]`,
        explanation: [
          "Fail-fast ngay lúc khởi động khi thiếu biến môi trường giúp tránh lỗi âm thầm giữa lúc phục vụ khách.",
        ],
        tests: [
          { label: "Bắt API_KEY bị rỗng", check: 'missing_env({"PORT":"8000","API_KEY":""}, ["PORT","API_KEY"]) == ["API_KEY"]' },
          { label: "Đủ biến hợp lệ -> []", check: 'missing_env({"PORT":"8000"}, ["PORT"]) == []' },
        ],
      },
    ],
  },
  {
    key: "07-deployment-and-mlops/02-ci-cd-and-testing",
    summary: "Cài đặt Cổng đánh giá chất lượng (CI Eval Gate) chặn release khi model tụt chất lượng.",
    challenges: [
      {
        id: "ops-02-1",
        title: "Cổng đánh giá CI Eval Gate",
        scenario: "So sánh `candidate` với `baseline`: chỉ cho `pass_gate = True` nếu `recall >= baseline['recall'] - 0.02` VÀ `p95_ms <= max_p95_ms`.",
        examples: [
          { input: 'eval_gate({"recall":0.91,"p95_ms":600}, {"recall":0.92}, 800)', output: "True" },
          { input: 'eval_gate({"recall":0.85,"p95_ms":600}, {"recall":0.92}, 800)', output: "False" },
        ],
        starterCode: `def eval_gate(candidate, baseline, max_p95_ms=800):
    # Kiểm tra đồng thời recall và p95_ms
    return False`,
        hint: "`candidate['recall'] >= baseline['recall'] - 0.02 and candidate['p95_ms'] <= max_p95_ms`.",
        solutionCode: `def eval_gate(candidate, baseline, max_p95_ms=800):
    recall_ok = candidate["recall"] >= baseline["recall"] - 0.02
    latency_ok = candidate["p95_ms"] <= max_p95_ms
    return recall_ok and latency_ok`,
        explanation: [
          "Eval Gate biến việc kiểm soát chất lượng AI thành điều kiện số hóa tự động trong GitHub Actions.",
        ],
        tests: [
          { label: "Recall giảm nhẹ 0.01 và P95=600ms -> Đạt", check: 'eval_gate({"recall":0.91,"p95_ms":600}, {"recall":0.92}, 800) is True' },
          { label: "Recall tụt sâu 0.85 -> Bị chặn", check: 'eval_gate({"recall":0.85,"p95_ms":600}, {"recall":0.92}, 800) is False' },
          { label: "P95 vượt ngưỡng 1200ms -> Bị chặn", check: 'eval_gate({"recall":0.95,"p95_ms":1200}, {"recall":0.92}, 800) is False' },
        ],
      },
      {
        id: "ops-02-2",
        title: "Kiểm tra Smoke Test sau deploy",
        scenario: "Trả về `True` nếu endpoint `/health` trả 200, `/ready` trả 200 và `latency_ms < 1000`.",
        examples: [
          { input: "smoke_passed(200, 200, 120)", output: "True" },
        ],
        starterCode: `def smoke_passed(health_status, ready_status, latency_ms):
    return False`,
        hint: "`return health_status == 200 and ready_status == 200 and latency_ms < 1000`.",
        solutionCode: `def smoke_passed(health_status, ready_status, latency_ms):
    return health_status == 200 and ready_status == 200 and latency_ms < 1000`,
        explanation: [
          "Smoke test chạy ngay sau khi triển khai giúp phát hiện lỗi nạp model hoặc thiếu secret trước khi mở traffic thật.",
        ],
        tests: [
          { label: "200 / 200 / 120ms -> True", check: "smoke_passed(200, 200, 120) is True" },
          { label: "Ready trả 503 -> False", check: "smoke_passed(200, 503, 120) is False" },
        ],
      },
    ],
  },
  {
    key: "07-deployment-and-mlops/03-serving-and-scaling",
    summary: "Tính số Worker FastAPI an toàn chống OOM và tối ưu chi phí bằng Model Routing.",
    challenges: [
      {
        id: "ops-03-1",
        title: "Tính số Uvicorn Worker tối đa không bị OOM",
        scenario: "Cho `container_ram_gb`, `model_ram_gb` và `overhead_gb`. Chỉ sử dụng tối đa 80% RAM container; trả về số worker an toàn tối thiểu là 1.",
        examples: [
          { input: "safe_workers(container_ram_gb=8, model_ram_gb=1.8, overhead_gb=0.3)", output: "3" },
        ],
        starterCode: `def safe_workers(container_ram_gb, model_ram_gb, overhead_gb=0.3):
    # usable = container_ram_gb * 0.8
    # chia lấy nguyên cho (model_ram_gb + overhead_gb), tối thiểu 1
    return 1`,
        hint: "`max(1, int((container_ram_gb * 0.8) // (model_ram_gb + overhead_gb)))`.",
        solutionCode: `def safe_workers(container_ram_gb, model_ram_gb, overhead_gb=0.3):
    usable = container_ram_gb * 0.8
    per_worker = model_ram_gb + overhead_gb
    return max(1, int(usable // per_worker))`,
        explanation: [
          "Mỗi worker là một process riêng nạp 1 bản sao model — tính trước giới hạn giúp tránh container chết OOMKilled liên tục.",
        ],
        tests: [
          { label: "8GB RAM, model 1.8GB + 0.3GB -> 3 worker an toàn", check: "safe_workers(8, 1.8, 0.3) == 3" },
          { label: "4GB RAM, model 3.5GB -> tối thiểu 1 worker", check: "safe_workers(4, 3.5, 0.3) == 1" },
        ],
      },
      {
        id: "ops-03-2",
        title: "Tính tiền tiết kiệm nhờ Model Routing + Cache",
        scenario: "Cho tổng `requests`, tỷ lệ `cache_hit` (chi phí 0), tỷ lệ `small_ratio` (chạy model nhỏ giá `c_small`), phần còn lại chạy model lớn giá `c_large`. Trả về tổng chi phí USD.",
        examples: [
          { input: "routed_cost(1000, cache_hit=0.3, small_ratio=0.5, c_small=0.001, c_large=0.01)", output: "2.5" },
        ],
        starterCode: `def routed_cost(requests, cache_hit, small_ratio, c_small, c_large):
    # large_ratio = max(0.0, 1.0 - cache_hit - small_ratio)
    return 0.0`,
        hint: "`large_ratio = max(0.0, 1.0 - cache_hit - small_ratio); return requests * (small_ratio * c_small + large_ratio * c_large)`.",
        solutionCode: `def routed_cost(requests, cache_hit, small_ratio, c_small, c_large):
    large_ratio = max(0.0, 1.0 - cache_hit - small_ratio)
    return requests * (small_ratio * c_small + large_ratio * c_large)`,
        explanation: [
          "Kết hợp 30% cache + 50% model nhỏ giúp giảm hóa đơn từ $10 xuống chỉ còn $2.5 (tiết kiệm 75%)!",
        ],
        tests: [
          { label: "1000 req (30% cache, 50% nhỏ, 20% lớn) -> $2.5", check: "_ai_math.isclose(routed_cost(1000, 0.3, 0.5, 0.001, 0.01), 2.5)" },
          { label: "100% cache hit -> $0.0", check: "_ai_math.isclose(routed_cost(1000, 1.0, 0.0, 0.001, 0.01), 0.0)" },
        ],
      },
    ],
  },
  {
    key: "07-deployment-and-mlops/04-observability-and-portfolio",
    summary: "Tính phân vị P95 Latency và phát hiện Data Drift bằng chỉ số PSI.",
    challenges: [
      {
        id: "ops-04-1",
        title: "Tính P95 Latency từ danh sách thời gian phản hồi",
        scenario: "Sắp xếp danh sách `latencies_ms` tăng dần và trả về phần tử ở phân vị `p` (mặc định 0.95) bằng chỉ số `math.ceil(p * n) - 1`.",
        examples: [
          { input: "percentile([100, 200, 300, 400, 5000], 0.8)", output: "400" },
        ],
        starterCode: `import math

def percentile(values, p=0.95):
    ordered = sorted(values)
    # idx = max(0, min(len(ordered) - 1, math.ceil(p * len(ordered)) - 1))
    return ordered[0]`,
        hint: "`idx = max(0, min(len(ordered) - 1, math.ceil(p * len(ordered)) - 1)); return ordered[idx]`.",
        solutionCode: `import math

def percentile(values, p=0.95):
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(p * len(ordered)) - 1))
    return ordered[idx]`,
        explanation: [
          "P95/P99 phản ánh chính xác trải nghiệm đuôi dài (tail latency) mà giá trị trung bình thường che giấu.",
        ],
        tests: [
          { label: "P80 của [100, 200, 300, 400, 5000] = 400", check: "percentile([100, 200, 300, 400, 5000], 0.8) == 400" },
          { label: "P95 của 20 phần tử 1..20 = 19", check: "percentile(list(range(1, 21)), 0.95) == 19" },
        ],
      },
      {
        id: "ops-04-2",
        title: "Tính chỉ số PSI phát hiện Data Drift",
        scenario: "Cho phân phối gốc `expected` và phân phối hiện tại `actual` (tỷ lệ mỗi nhóm > 0). Tính `PSI = Σ (a - e) * ln(a / e)`.",
        examples: [
          { input: "psi([0.5, 0.5], [0.5, 0.5])", output: "0.0" },
          { input: "psi([0.5, 0.5], [0.8, 0.2])", output: "~0.4159", note: "> 0.25: Drift mạnh!" },
        ],
        starterCode: `import math

def psi(expected, actual):
    # Cộng dồn (a - e) * math.log(a / e) (chặn dưới 1e-6 để tránh log(0))
    return 0.0`,
        hint: "`sum((max(a,1e-6) - max(e,1e-6)) * math.log(max(a,1e-6) / max(e,1e-6)) for e, a in zip(expected, actual))`.",
        solutionCode: `import math

def psi(expected, actual):
    total = 0.0
    for e, a in zip(expected, actual):
        e_safe = max(e, 1e-6)
        a_safe = max(a, 1e-6)
        total += (a_safe - e_safe) * math.log(a_safe / e_safe)
    return total`,
        explanation: [
          "Quy ước MLOps: PSI < 0.1 ổn định, 0.1–0.25 cảnh báo theo dõi, > 0.25 là Data Drift mạnh cần điều tra và retrain.",
        ],
        tests: [
          { label: "Phân phối giống hệt -> PSI = 0.0", check: "_ai_math.isclose(psi([0.5, 0.5], [0.5, 0.5]), 0.0, abs_tol=1e-9)" },
          { label: "Dịch chuyển [0.5,0.5] -> [0.8,0.2] có PSI > 0.25", check: "psi([0.5, 0.5], [0.8, 0.2]) > 0.25" },
        ],
      },
    ],
  },
];
