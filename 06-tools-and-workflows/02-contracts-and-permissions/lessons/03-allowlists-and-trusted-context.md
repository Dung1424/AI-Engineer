# Bài 02.03 — Registry, allowlist và context do server cấp

## 1. Phân biệt rõ: `Tool Registry` ≠ `Step Allowlist`

Trong một ứng dụng lớn có thể đăng ký 20 tool khác nhau vào **Tool Registry** (danh mục toàn cục các hàm hệ thống biết cách gọi).

**NHƯNG có tên trong Registry KHÔNG có nghĩa được phép gọi ở mọi bước!**
- Mỗi giai đoạn / vai trò chỉ được mở một **Step Allowlist (danh sách cho phép hẹp)**:
  - Ở bước **Agent soạn nháp:** chỉ mở `["validate_snapshot", "aggregate_sales", "save_draft"]` — **KHÔNG mở `publish_report`** dù `publish_report` có nằm trong Registry!
  - Ở bước **Review (con người):** mới được phép chạy thao tác duyệt / công bố.

```mermaid
flowchart LR
    REG["Tool Registry (Toàn hệ thống)<br/>validate, aggregate, draft, publish, delete"] -->|"Lọc theo Step Allowlist"| ALLOW["Chỉ mở cho Agent:<br/>validate, aggregate, draft"]
    SRV["Trusted Context (Do SERVER cấp)<br/>run_id, snapshot_path, user_role"] --> EXEC["Handler thực thi an toàn"]
    ALLOW --> EXEC
```

## 2. Trusted Context: Tại sao Model KHÔNG ĐƯỢC tự điền `snapshot` / `user_id`?

Mọi thông tin định danh và phạm vi dữ liệu nhạy cảm (`run_id`, `snapshot_path`, `tenant_id`, `user_role`) phải được **phía server tiêm vào (inject) qua `TrustedContext`**, nằm hoàn toàn ngoài JSON arguments mà model sinh ra!

Nếu để model tự điền `snapshot` hay `user_id`:
- Model có thể nhầm lẫn hoặc bị prompt injection ép điền `user_id` của người khác hoặc trỏ sang file dữ liệu ngoài phạm vi được phép.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa rõ tách biệt giữa `REGISTRY`, `STEP_ALLOWLIST` và `trusted_context` do server cấp:

```python
REGISTRY = {
    "aggregate_sales": lambda ctx, args: f"Tổng tính từ {ctx['snapshot_id']} = 91.45 USD",
    "publish_report": lambda ctx, args: f"Đã công bố {ctx['run_id']}",
}

STEP_ALLOWLIST = {
    "agent_drafting": {"aggregate_sales"},
    "human_approval": {"publish_report"},
}


def invoke_tool(step: str, tool_name: str, model_args: dict, trusted_ctx: dict) -> str:
    if tool_name not in REGISTRY:
        return f"CHẶN: '{tool_name}' không tồn tại trong Registry."
    if tool_name not in STEP_ALLOWLIST.get(step, set()):
        return f"CHẶN: '{tool_name}' có trong Registry nhưng KHÔNG nằm trong allowlist của bước '{step}'!"
    return REGISTRY[tool_name](trusted_ctx, model_args)


server_ctx = {"run_id": "run-01", "snapshot_id": "snap-2026-01"}
print("Agent gọi aggregate_sales:", invoke_tool("agent_drafting", "aggregate_sales", {}, server_ctx))
print("Agent gọi publish_report: ", invoke_tool("agent_drafting", "publish_report", {}, server_ctx))
```

## 4. Tự kiểm tra

**02.03A.** Có tên trong registry có nghĩa được gọi ở mọi bước không?

**02.03B.** Model có nên tự điền trusted snapshot context không?

---

**Đáp án ngắn:**

- **02.03A:** **Không.** Registry chỉ là danh mục các tool hệ thống hỗ trợ; quyền gọi ở từng giai đoạn phải bị giới hạn chặt bởi `allowlist` riêng của bước đó.
- **02.03B:** **Không.** `Trusted snapshot context` (như `snapshot_path`, `run_id`, quyền người dùng) phải do phía server cấp và giữ kín, không cho model tự điền để tránh đọc sai hoặc rò rỉ dữ liệu.

[Mục lục phần](../README.md) · [Bài trước](../../02-contracts-and-permissions/lessons/02-results-and-exact-numbers.md) · [Bài tiếp](../../02-contracts-and-permissions/lessons/04-untrusted-data-and-authority.md)
