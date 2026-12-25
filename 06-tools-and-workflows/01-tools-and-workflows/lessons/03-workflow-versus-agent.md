# Bài 01.03 — Workflow cố định và agent chọn bước tiếp

## 1. Đừng biến mọi bài toán nhiều bước thành Agent!

Một sai lầm kiến trúc phổ biến hiện nay là: *"Quy trình này có 5 bước → dùng ngay AI Agent tự suy nghĩ!"*.

**Sự thật thực tế:** **Nhiều bước KHÔNG tự đồng nghĩa phải dùng Agent!** Khi thứ tự các bước đã rõ ràng theo quy định nghiệp vụ (như bài toán báo cáo doanh số: `đọc CSV → kiểm dữ liệu → tính tổng → tạo nháp → duyệt → lưu DB`), một **Workflow cố định trong code** vừa rẻ hơn, nhanh hơn, dễ test hơn, vừa **không bao giờ đi nhầm bước hay tự ý bỏ qua khâu kiểm duyệt**!

| Tiêu chí | Workflow cố định (Graph trong code) | Agent có giới hạn (Bounded Agent) |
| --- | --- | --- |
| **Ai quyết định bước tiếp theo?** | Code Python (đồ thị trạng thái xác định) | Model (LLM Planner) chọn trong danh sách tool cho phép và trong giới hạn budget |
| **Có thể gọi LLM bên trong không?** | **CÓ!** Một bước trong workflow hoàn toàn có thể gọi LLM (ví dụ bước viết đoạn tóm tắt nháp) | Có — LLM đóng vai trò điều phối vòng lặp tool calling |
| **Khi nào nên chọn?** | Quy trình đã rõ đường đi, cần độ tin cậy & kiểm toán cao | Yêu cầu mở, đường đi phụ thuộc nhiều vào dữ liệu khám phá giữa chừng |

```mermaid
flowchart LR
    subgraph WF["Workflow cố định (có thể gọi LLM ở 1 bước)"]
        W1["Validate CSV (Python)"] --> W2["Tính tổng (Python Decimal)"] --> W3["Viết tóm tắt nháp (LLM)"] --> W4["Duyệt & Lưu DB (Code)"]
    end
    subgraph AG["Bounded Agent (LLM chọn tool trong giới hạn)"]
        A1["LLM Planner"] <-->|"Proposal / Tool Result (≤ max_turns)"| A2["Tool Registry + Allowlist"]
    end
```

## 2. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa một hàm gợi ý kiến trúc nhanh: chọn **Workflow cố định** (có thể chứa bước LLM con) hay **Bounded Agent**:

```python
tasks = [
    {"name": "Báo cáo doanh số định kỳ có duyệt", "fixed_steps": True, "needs_llm_draft": True},
    {"name": "Điều tra sự cố log chưa rõ nguyên nhân", "fixed_steps": False, "needs_llm_draft": True},
    {"name": "Làm sạch CSV xuất JSON", "fixed_steps": True, "needs_llm_draft": False},
]

for t in tasks:
    if t["fixed_steps"] and not t["needs_llm_draft"]:
        arch = "Code Python thuần / Workflow cố định (0 cần LLM)"
    elif t["fixed_steps"] and t["needs_llm_draft"]:
        arch = "Workflow cố định + 1 bước gọi LLM viết nháp (kiểm số bằng Python)"
    else:
        arch = "Bounded Agent (có allowlist, budget max_turns & xác minh cuối)"
    print(f"- {t['name']:40s} -> {arch}")
```

## 3. Liên hệ thực tế với các Repo AI

- **Repo 10 (`projects/10-ops-copilot-agent`) & Repo 11 (`projects/11-voice-support-agent`):** Trong thực tế mạnh nhất là **kết hợp cả hai (Hybrid)**: dùng máy trạng thái / workflow cứng giữ kỷ luật cho các bước bắt buộc (hỏi mã đơn, kiểm chính sách, chờ quản lý duyệt), còn dùng LLM xử lý phần hiểu ngôn ngữ tự nhiên và đề xuất trong từng chặng nhỏ!

## 4. Tự kiểm tra

**01.03A.** Nhiều bước có tự đồng nghĩa cần agent không?

**01.03B.** Workflow có thể chứa một bước gọi model không?

---

**Đáp án ngắn:**

- **01.03A:** **Không.** Nếu trình tự các bước đã rõ ràng và ổn định, workflow cố định bằng code đáng tin cậy, dễ kiểm thử và kiểm soát hơn nhiều so với để agent tự chọn bước.
- **01.03B:** **Có.** Một workflow cố định hoàn toàn có thể gọi LLM ở một hoặc vài bước cụ thể (như tóm tắt văn bản hoặc soạn nháp), trong khi phần điều phối thứ tự và kiểm tra nghiệp vụ vẫn do code nắm giữ.

[Mục lục phần](../README.md) · [Bài trước](../../01-tools-and-workflows/lessons/02-model-proposal-and-execution.md) · [Bài tiếp](../../01-tools-and-workflows/lessons/04-effects-and-trust.md)
