# Bài 06.03 — Prompt Registry, Phiên bản hóa & A/B Testing trên Golden Eval

## 1. Tại sao sửa prompt trực tiếp trên code mà không phiên bản hóa là "thảm họa ẩn"?

Trong phần mềm AI, **Prompt là một phần của mã nguồn sản phẩm**. Nếu bạn nhét cứng chuỗi prompt rải rác khắp 10 file Python và sửa trực tiếp:
- Sửa 1 dòng để vá lỗi câu hỏi A nhưng vô tình làm **vỡ JSON hoặc làm tụt chất lượng** của 20 câu hỏi B khác mà không hay biết.
- Khi lỗi xảy ra trên production, không biết bản chạy hôm qua dùng đúng câu chữ prompt nào để **rollback**.

## 2. Quy chuẩn quản lý Prompt Registry

Mỗi prompt được lưu thành 1 artifact có **ID, Version, Model đích, Tham số (`temperature`, `max_tokens`) và Hash SHA-256**:

```mermaid
flowchart LR
    P1["prompt_v1.2 (Đang chạy Prod)"] --> EVAL["Chạy song song trên<br/>Golden Dataset (50–100 ca)"]
    P2["prompt_v1.3 (Ứng viên mới)"] --> EVAL
    EVAL --> CMP{"So sánh 4 trục:<br/>Score · 0 Violation · p95 · Cost"}
    CMP -->|"Tốt hơn & không tụt ca cũ"| PROMOTE["Promote v1.3 lên Prod"]
    CMP -->|"Tụt điểm / Tăng lỗi"| REJECT["Giữ nguyên v1.2"]
```

## 3. Thực hành viết bộ so sánh A/B Release Gate cho 2 phiên bản Prompt bằng Python

```python
def decide_prompt_promotion(baseline, candidate):
    reasons = []
    if candidate["policy_violations"] > 0:
        reasons.append("Có vi phạm chính sách/an toàn (> 0)")
    if candidate["pass_rate"] < baseline["pass_rate"]:
        reasons.append(f"Tỷ lệ đạt tụt ({candidate['pass_rate']} < {baseline['pass_rate']})")
    if candidate["p95_ms"] > baseline["p95_ms"] * 1.25:
        reasons.append(f"Độ trễ p95 tăng quá 25% ({candidate['p95_ms']}ms)")
    if candidate["cost_per_1k"] > baseline["cost_per_1k"] * 1.3:
        reasons.append(f"Chi phí tăng quá 30% (${candidate['cost_per_1k']})")
    return {"promote": len(reasons) == 0, "reasons": reasons}

v1 = {"pass_rate": 0.90, "policy_violations": 0, "p95_ms": 820, "cost_per_1k": 1.2}
v2_good = {"pass_rate": 0.94, "policy_violations": 0, "p95_ms": 880, "cost_per_1k": 1.3}
v2_bad = {"pass_rate": 0.96, "policy_violations": 1, "p95_ms": 900, "cost_per_1k": 1.2}

print("Ứng viên tốt:", decide_prompt_promotion(v1, v2_good))
print("Ứng viên lỗi:", decide_prompt_promotion(v1, v2_bad))
```

## 4. Ghi nhật ký truy vết (Traceability) trên Production

Mỗi phản hồi AI lưu vào log hoặc database nên đính kèm 3 thẻ phiên bản:
- `prompt_version` (VD: `rag-answer@v1.3`)
- `model_id` (VD: `qwen-3.8-27b`)
- `index_version` (VD: `kb-2026-12-28`)

Khi khách báo lỗi câu trả lời sai, bạn tái hiện được **chính xác 100%** bộ cấu hình lúc xảy ra sự cố chỉ trong 10 giây!

## 5. Tự kiểm tra

**06.03A.** Khi so sánh Prompt mới (`v1.3`) với bản đang chạy (`v1.2`), ngoài điểm chất lượng cần đối chiếu thêm 3 trục nào?

**06.03B.** Vì sao ứng viên mới có `pass_rate` tăng từ `90% → 96%` nhưng phát sinh `1 lỗi vi phạm chính sách/bảo mật` vẫn phải bị chặn phát hành?

---

**Đáp án ngắn:**

- **06.03A:** **An toàn / Vi phạm chính sách (`0 violation`)**, **Độ trễ (`p95`)** và **Chi phí token (`$/1.000 lượt`)**.
- **06.03B:** Vì an toàn và tuân thủ chính sách là **cổng cứng (hard gate)** — một lỗi rò rỉ dữ liệu hay hoàn tiền sai có thể gây thiệt hại lớn hơn nhiều so với vài phần trăm điểm diễn đạt.
