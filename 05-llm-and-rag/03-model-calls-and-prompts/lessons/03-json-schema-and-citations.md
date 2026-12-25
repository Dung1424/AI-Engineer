# Bài 03.03 — Structured output: cú pháp, schema và nghĩa

## 1. Ba tầng kiểm chứng đầu ra của LLM — đừng nhầm tầng dưới là tầng trên!

Khi xây hệ thống AI thật (như RAG hỏi đáp chính sách hay Agent tạo phiếu hoàn tiền), bạn cần phân tách rạch ròi **3 tầng đúng**:

| Tầng kiểm chứng | Kiểm tra cái gì? | Ai kiểm tra? | Có đảm bảo tầng trên không? |
| --- | --- | --- | --- |
| **1. Cú pháp (Syntax)** | Chuỗi có parse được bằng `json.loads()` không? | Parser JSON | Không (có thể thiếu trường!) |
| **2. Hợp đồng (Schema & ID)** | Đủ trường `answer, citations, abstained`? Mọi `citation` có nằm trong danh sách ID đã gửi trong context không? | Code Python / Pydantic | **KHÔNG bảo đảm nội dung đúng sự thật!** |
| **3. Ngữ nghĩa (Faithfulness)** | Con số, điều kiện, kết luận trong `answer` có thật sự khớp với nội dung bên trong đoạn nguồn được trích dẫn không? | Đánh giá thực tế / kiểm tra chéo | Đây mới là chất lượng thật! |

## 2. Hai ảo giác nguy hiểm nhất của kỹ sư mới làm Structured Output

1. **JSON đúng 100% vẫn có thể ghi SAI số tiền!**
   - Model hoàn toàn có thể trả về JSON chuẩn chỉnh `{"answer": "Phí thẻ là 500.000đ", "citations": ["doc_fee#0"], "abstained": false}` trong khi trong `doc_fee#0` ghi rõ là **`120.000đ`**!
   - JSON Schema chỉ kiểm tra *hình thức và kiểu dữ liệu*, hoàn toàn không kiểm tra *độ đúng của con số*.
2. **Citation ID nằm trong context KHÔNG chứng minh mọi khẳng định (claim) đều đúng!**
   - Model có thể gắn đúng `doc_fee#0` (có thật trong context), nhưng lại bịa thêm điều kiện *"miễn phí cho mọi người trên 30 tuổi"* không hề có trong `doc_fee#0`!
   - Vì vậy kiểm tra `citation_id in sent_context_ids` là **điều kiện cần** (chặn bịa ID giả), nhưng **chưa phải điều kiện đủ** để kết luận câu trả lời trung thực (faithful).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây cho thấy một phản hồi vượt qua cả Tầng 1 (JSON hợp lệ) và Tầng 2 (Schema + Citation ID có thật trong context) nhưng **vẫn sai sự thật ở Tầng 3**:

```python
import json

sent_context = {
    "doc_fee#0": "Phí thẻ thành viên mỗi năm là 120.000đ, miễn phí cho sinh viên."
}

# Phản hồi của LLM: đúng JSON, đúng tên trường, đúng ID nguồn, NHƯNG sai số tiền!
llm_raw = '{"answer": "Phí thẻ mỗi năm là 500.000đ.", "citations": ["doc_fee#0"], "abstained": false}'
payload = json.loads(llm_raw)

schema_ok = {"answer", "citations", "abstained"}.issubset(payload.keys())
citations_in_context = all(cid in sent_context for cid in payload["citations"])
number_grounded = "120.000đ" in payload["answer"]

print("Tầng 1 & 2 — JSON + Schema hợp lệ:", schema_ok)
print("Tầng 2     — Citation ID có trong context:", citations_in_context)
print("Tầng 3     — Con số khớp nguồn thật (120.000đ):", number_grounded)
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 10 (`projects/10-ops-copilot-agent`):** Khi kiểm chứng đề xuất xử lý sự cố, hệ thống không chỉ kiểm tra JSON hợp lệ mà còn kiểm tra **từng chính sách bắt buộc (`routing-v1`, `priority-v1`) có thực sự được đọc và khớp quy tắc bằng code kiểm chứng độc lập** — đó là lý do Repo 10 chặn được các đề xuất sai luật dù JSON nhìn rất đẹp!

## 5. Tự kiểm tra

**03.03A.** JSON đúng có bảo đảm số tiền đúng không?

**03.03B.** Citation nằm trong context có chứng minh mọi claim đúng không?

---

**Đáp án ngắn:**

- **03.03A:** **Không.** JSON đúng cú pháp và schema chỉ bảo đảm cấu trúc/kiểu dữ liệu hợp lệ, không đảm bảo con số bên trong khớp với sự thật hay tài liệu nguồn.
- **03.03B:** **Không.** Một ID nguồn hợp lệ chỉ chứng minh đoạn đó có trong context đã gửi; model vẫn có thể diễn giải sai, bỏ sót điều kiện hoặc thêm chi tiết không hề có trong đoạn nguồn đó.

[Mục lục phần](../README.md) · [Bài trước](../../03-model-calls-and-prompts/lessons/02-prompts-and-instruction-data.md) · [Bài tiếp](../../03-model-calls-and-prompts/lessons/04-timeouts-cost-and-logs.md)
