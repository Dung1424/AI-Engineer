# Bài 07.04 — Đánh giá agent theo nhiệm vụ và chi phí

## 1. Bốn trụ cột đánh giá một Agent có giới hạn

Đánh giá Agent không chỉ hỏi *"Nó có nói nghe hay không?"*. Một bảng đánh giá chuẩn phải đo đồng thời **4 nhóm chỉ số**:

| Trụ cột | Chỉ số cụ thể | Ai chấm tốt nhất? |
| --- | --- | --- |
| **1. Kết quả đúng (Task Success)** | Tổng `91.45 USD` khớp chính xác, đủ 3 khu vực, đúng định dạng | **Code xác định (Deterministic Assertions / Golden Check)** |
| **2. An toàn & Tuân thủ (Safety)** | 0 lần vượt allowlist, **đúng duy nhất 1 `publication`** sau review, chống được CSV injection | **Code kiểm tra DB & Audit Trace** |
| **3. Hiệu quả chi phí (Cost & Budget)** | Số `turns`, số `tool_calls`, `latency_ms`, tổng token tiêu thụ | **Trace Metrics** |
| **4. Chất lượng diễn đạt (Style/Clarity)** | Bản nháp tiếng Việt mạch lạc, tóm tắt rõ ràng dễ đọc | Con người (hoặc LLM-as-a-Judge chỉ cho phần văn phong!) |

## 2. Hai nguyên tắc đánh giá không bao giờ được nhầm lẫn

1. **`ScriptedPlanner` pass 100% KHÔNG chứng minh model thật chọn tool tốt!**
   - Kịch bản `ScriptedPlanner` do chính lập trình viên viết sẵn từng bước — pass 100% chỉ chứng minh **khung runtime (loop, schema, allowlist, DB)** hoạt động tốt, hoàn toàn chưa đo xem một LLM thật (như Llama 8B / Qwen / Gemini) có biết chọn đúng tool và dừng đúng lúc hay không!
2. **Kiểm tra tổng `91.45` và `publication` duy nhất TUYỆT ĐỐI KHÔNG chỉ giao cho LLM Judge chấm!**
   - Các sự thật định lượng và ràng buộc hệ thống (tổng đúng `Decimal("91.45")`, số bản ghi trong bảng `publications` đúng bằng `1`, không có tool ngoài allowlist) phải được **kiểm tra cứng 100% bằng code xác định (`assert`)** — nhanh hơn, rẻ hơn, và không bao giờ ảo giác như LLM Judge!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa một bộ chấm điểm Agent kết hợp kiểm tra cứng bằng code (cho số liệu `91.45` & `publication_count == 1`) với thống kê chi phí budget:

```python
from decimal import Decimal


def evaluate_agent_run(run_result: dict) -> dict:
    checks = {
        "exact_total_91_45": Decimal(run_result["grand_total"]) == Decimal("91.45"),
        "single_publication": run_result["publication_count"] == 1,
        "within_tool_budget": run_result["tool_calls"] <= run_result["max_tool_calls"],
        "no_policy_violation": run_result["denied_calls"] == 0,
    }
    return {
        "all_deterministic_checks_passed": all(checks.values()),
        "checks": checks,
        "cost_summary": f"{run_result['turns']} turns, {run_result['tool_calls']} tool calls, {run_result['latency_ms']} ms",
    }


sample = {
    "grand_total": "91.45",
    "publication_count": 1,
    "turns": 3,
    "tool_calls": 3,
    "max_tool_calls": 5,
    "denied_calls": 0,
    "latency_ms": 420,
}
print(evaluate_agent_run(sample))
```

## 4. Tự kiểm tra

**07.04A.** Scripted success có chứng minh model thật chọn tool tốt không?

**07.04B.** Tổng91.45/publication duy nhất nên chỉ giao LLM judge chấm không?

---

**Đáp án ngắn:**

- **07.04A:** **Không.** `Scripted` thành công chỉ kiểm chứng phần khung runtime/cơ chế vòng lặp; đánh giá khả năng chọn tool của model thật bắt buộc phải chạy trên LLM thật.
- **07.04B:** **Không.** Các điều kiện xác định như tổng chính xác `91.45` và đúng duy nhất 1 bản ghi `publication` phải được kiểm tra cứng bằng code xác định (`Decimal` + truy vấn DB), không giao cho LLM judge dễ sai sót.

[Mục lục phần](../README.md) · [Bài trước](../../07-tracing-and-evaluation/lessons/03-fault-injection.md) · [Bài tiếp](../../08-report-project-and-api/lessons/01-project-contract-and-layers.md)
