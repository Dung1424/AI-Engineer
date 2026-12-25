# Bài 08.04 — Tự hoàn thành chặng và bước sang tools/workflow

## 1. Dấu hiệu thực sự làm chủ Chặng 5 (không chỉ chạy `--source solutions` pass!)

Chạy `python check_exercises.py --all --source solutions` thấy 100% PASS **KHÔNG hề tự chứng minh bạn đã hiểu cả chặng!** Lệnh đó chỉ kiểm tra bộ đáp án gốc hoạt động đúng trong môi trường của bạn.

Bạn thực sự hoàn thành Chặng 5 khi có thể **tự tay giải thích và kiểm chứng đủ 5 mắt xích**:
1. Luồng lõi LLM: `Token → ID → Embedding + Vị trí → Causal Attention → Logits / Softmax / Temperature`.
2. Phân biệt rạch ròi `Weights` vs `Context` vs `RAG Index`, và vì sao không `fit` lại trên query.
3. Xây dựng và refresh Index Artifact (`chunk + overlap + metadata + fingerprint`), tách luồng Offline và Online.
4. Gói context trong `budget`, kiểm tra `schema + citation IDs`, và xử lý trung thực câu hỏi gần miền (`abstain`) tách biệt khỏi `provider_error`.
5. Đo tách từng tầng (`Recall@k`, `MRR`, `Abstention`, `Faithfulness`), nhận diện giới hạn của metric proxy (ROUGE, Citation ID) và sửa lỗi từ gốc upstream.

## 2. Cây cầu sang Chặng 6 — Tools, Workflow & AI Agents

Ở Chặng 5, LLM mới chỉ **đọc tài liệu và trả lời**. Sang **Chặng 6 (Agents & Workflows)**, ta sẽ cho LLM sinh ra yêu cầu **gọi công cụ (Function / Tool Calling)** để tra cứu database, tính toán, hay gửi yêu cầu nghiệp vụ.

**Nguyên tắc an toàn SỐ 1 mang từ Chặng 5 sang Chặng 6:**

> **JSON gọi tool do LLM sinh ra (`{"tool": "refund_order", "args": {...}}`) CHỈ LÀ MỘT ĐỀ XUẤT DỮ LIỆU — nó TUYỆT ĐỐI KHÔNG tự trao quyền thực thi!**

```mermaid
flowchart LR
    LLM["LLM sinh JSON đề xuất:<br/>{tool: 'refund', order_id: 'ORD-901'}"] --> APP["Ứng dụng (Code kiểm soát cứng):<br/>1. Kiểm tra allowlist tool<br/>2. Validate schema tham số<br/>3. Kiểm quyền người dùng (ACL)<br/>4. Chính sách duyệt / Human-in-the-loop"]
    APP -->|"Đạt hết điều kiện"| EXEC["Thực thi công cụ & ghi Audit Log"]
    APP -->|"Vi phạm"| DENY["Từ chối rõ lý do (KHÔNG thực thi!)"]
```

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa ranh giới cầu nối sang Chặng 6: ứng dụng đứng giữa kiểm tra `allowlist` và quyền phê duyệt trước khi thực thi bất kỳ Tool JSON nào do LLM đề xuất:

```python
ALLOWED_READ_TOOLS = {"lookup_order", "search_policy"}
NEEDS_HUMAN_APPROVAL = {"create_refund_ticket"}


def dispatch_tool_proposal(proposal: dict) -> str:
    tool_name = proposal.get("tool")
    if tool_name in ALLOWED_READ_TOOLS:
        return f"THỰC THI (chỉ đọc): {tool_name}({proposal.get('args')})"
    if tool_name in NEEDS_HUMAN_APPROVAL:
        return f"TẠM DỪNG CHỜ DUYỆT (Human-in-the-loop): {tool_name}({proposal.get('args')})"
    return f"TỪ CHỐI: '{tool_name}' không nằm trong danh sách quyền được phép!"


for req in [
    {"tool": "lookup_order", "args": {"order_id": "ORD-901"}},
    {"tool": "create_refund_ticket", "args": {"order_id": "ORD-901"}},
    {"tool": "drop_all_tables", "args": {}},
]:
    print(dispatch_tool_proposal(req))
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 10 (`projects/10-ops-copilot-agent`) & Repo 11 (`projects/11-voice-support-agent`):** Là phiên bản hoàn chỉnh ngoài đời thực của nguyên tắc này — LLM đề xuất gọi tool theo schema, còn toàn bộ việc tra cứu SQLite, kiểm chính sách bắt buộc và tạo phiếu hoàn tiền chờ quản lý duyệt đều được kiểm soát chặt bằng code ứng dụng ở phía server.

## 5. Tự kiểm tra

**08.04A.** Chạy đáp án pass có tự chứng minh bạn hiểu cả chặng không?

**08.04B.** Tool JSON do model sinh có tự trao quyền thực thi không?

---

**Đáp án ngắn:**

- **08.04A:** **Không.** Chạy bộ đáp án pass chỉ xác nhận môi trường và lời giải mẫu chạy đúng; hiểu chặng đòi hỏi tự làm bài tập, giải thích được từng lớp kiến trúc, phân tích được lỗi và biết giới hạn của từng chế độ/metric.
- **08.04B:** **Không.** Tool JSON do LLM sinh ra chỉ là một đề xuất dữ liệu không tin cậy; phía ứng dụng mới là nơi kiểm tra danh sách công cụ cho phép, validate tham số, kiểm quyền truy cập và quyết định có thực thi hay yêu cầu con người phê duyệt hay không.

[Mục lục phần](../README.md) · [Bài trước](../../08-rag-project-and-api/lessons/03-connect-a-real-local-model.md)
