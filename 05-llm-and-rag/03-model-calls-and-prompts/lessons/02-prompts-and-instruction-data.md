# Bài 03.02 — Prompt: nhiệm vụ, dữ liệu và điều kiện từ chối

## 1. Cấu trúc một Prompt chuyên nghiệp gồm đúng 4 phần rõ ranh giới

Thay vì viết một đoạn văn dài lẫn lộn mọi thứ, hãy luôn tách rõ 4 khối khi gọi chat API (`system` và `user` messages):

1. **Vai trò & Ràng buộc cứng (`system`):** Bạn là trợ lý hỏi đáp **chỉ dựa trên tài liệu được cung cấp**, không suy diễn ngoài nguồn.
2. **Định dạng đầu ra (`schema`):** Yêu cầu rõ các trường cần trả về (ví dụ `answer`, `citations`, `abstained`).
3. **Điều kiện từ chối rõ ràng (`Abstention rule`):** Nếu tài liệu không chứa đủ thông tin để trả lời, **hãy đặt `abstained: true` và nói rõ thiếu dữ liệu**, tuyệt đối không tự đoán!
4. **Dữ liệu đầu vào tách biệt (`user`):** Đặt câu hỏi và các đoạn `<context>` đã truy xuất trong khung phân tách rõ ràng.

```mermaid
flowchart TD
    SYS["System Message:<br/>Nhiệm vụ + Luật chỉ bám context + Lối thoát Abstain + Schema"] --> LLM["LLM"]
    USR["User Message:<br/>Câu hỏi + Các đoạn <context> có ID nguồn"] --> LLM
    LLM -->|"Đủ bằng chứng"| ANS["Trả lời + dẫn đúng ID nguồn"]
    LLM -->|"Thiếu bằng chứng"| ABS["Abstain có cấu trúc (không bịa!)"]
```

## 2. Hai nguyên tắc thiết kế Prompt sống còn

### a) Vì sao bắt buộc phải cho model một lối `abstain` (từ chối) rõ ràng?

Hầu hết LLM đều được tinh chỉnh (RLHF) để luôn tỏ ra **"nhiệt tình và cố gắng trả lời mọi câu hỏi"**. Nếu bạn không chỉ định một lối thoát hợp lệ khi thiếu dữ liệu (*"được phép và bắt buộc trả `abstained: true` khi context không nêu rõ"*), model sẽ bị áp lực phải sinh ra một câu trả lời nào đó — và **tự bịa số liệu cho có vẻ hữu ích!**

### b) Few-shot (thêm 2–3 ví dụ mẫu) có thay thế được bộ đánh giá độc lập không?

- **KHÔNG!** Thêm 2–3 ví dụ few-shot trong prompt (ví dụ 1 ca trả lời đủ nguồn + 1 ca từ chối đúng lúc) giúp model hiểu rõ định dạng mong muốn hơn.
- Nhưng nếu bạn chỉ nhìn vào đúng 2 ví dụ đó thấy chạy đẹp mà không chấm lại trên **bộ câu hỏi đánh giá độc lập (`dev / test`)**, bạn không hề biết prompt mới có làm hỏng các câu hỏi khác hay tăng tỷ lệ từ chối nhầm hay không!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây dựng mẫu payload `messages` chuẩn tách biệt hoàn toàn `system` (chỉ dẫn + luật abstain) và `user` (dữ liệu context gắn ID):

```python
import json


def build_rag_messages(question: str, context_chunks: list[dict]) -> list[dict]:
    system_prompt = (
        "Bạn là trợ lý tra cứu tài liệu. Chỉ trả lời dựa trên các đoạn trong CONTEXT.\n"
        "Nếu CONTEXT không đủ thông tin để trả lời chắc chắn, đặt abstained=true và giải thích ngắn gọn.\n"
        "Trả về JSON gồm: answer (str), citations (list[str]), abstained (bool)."
    )
    ctx_lines = [f"[{c['id']}] {c['text']}" for c in context_chunks]
    user_prompt = "CONTEXT:\n" + "\n".join(ctx_lines) + f"\n\nCÂU HỎI: {question}"
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


msgs = build_rag_messages(
    "Phí thẻ năm là bao nhiêu?",
    [{"id": "doc_fee#0", "text": "Phí thẻ thành viên mỗi năm là 120.000đ."}],
)
print(json.dumps(msgs, indent=2, ensure_ascii=False))
```

## 4. Tự kiểm tra

**03.02A.** Few-shot có thay bộ đánh giá độc lập không?

**03.02B.** Vì sao cần lối abstain rõ ràng?

---

**Đáp án ngắn:**

- **03.02A:** **Không.** Few-shot chỉ là kỹ thuật hướng dẫn trong prompt giúp model nắm định dạng/hành vi; muốn biết thay đổi prompt có thật sự hiệu quả hay không vẫn bắt buộc phải đo trên bộ đánh giá độc lập (`dev/test`).
- **03.02B:** Vì LLM vốn có xu hướng cố gắng trả lời mọi câu hỏi; nếu không có lối thoát `abstain` rõ ràng khi thiếu bằng chứng, model rất dễ tự suy diễn hoặc bịa thông tin (hallucination).

[Mục lục phần](../README.md) · [Bài trước](../../03-model-calls-and-prompts/lessons/01-provider-and-http-contract.md) · [Bài tiếp](../../03-model-calls-and-prompts/lessons/03-json-schema-and-citations.md)
