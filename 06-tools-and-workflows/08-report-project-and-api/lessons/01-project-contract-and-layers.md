# Bài 08.01 — Hợp đồng và các lớp project

## 1. Kiến trúc phân lớp sạch của `report_flow`

Project cuối Chặng 6 (**Workflow Báo cáo Doanh số**) chứng minh bạn có thể xây một hệ thống AI nhiều bước **chạy hoàn toàn không cần Ollama cài sẵn ở phần Core**, trong đó mọi luật chuyển trạng thái nghiệp vụ được bảo vệ tách biệt khỏi tầng HTTP:

```mermaid
flowchart TD
    CLI["CLI (report_flow.cli)"] --> SVC["Workflow Service / Engine<br/>(Chứa máy trạng thái, chuyển bước, kiểm hash/version, retry)"]
    API["FastAPI Routes (api.py)<br/>(Chỉ parse HTTP, gọi Service, map mã lỗi 200/409/422)"] --> SVC
    SVC --> TOOLS["Domain Tools & Validation<br/>(CSV Snapshot, Decimal Aggregate, Draft Hash)"]
    SVC --> REPO["SQLite Store / Repository<br/>(Atomic Transaction: runs, publications, idempotency, trace)"]
    AG["Agent Demo (Scripted / Ollama tùy chọn)"] -.->|"Chỉ đề xuất qua Allowlist"| TOOLS
```

## 2. Hai nguyên tắc tổ chức dự án cốt lõi

1. **Phần Core chạy hoàn chỉnh kể cả khi CHƯA cài Ollama!**
   - Toàn bộ luồng chính (tạo run từ snapshot CSV, kiểm tra dữ liệu, tính tổng `91.45 USD` bằng `Decimal`, tạo nháp + hash, duyệt, lưu publication + completed nguyên tử, kiểm thử lỗi và `ScriptedPlanner` demo) đều chạy 100% cục bộ bằng Python + SQLite.
   - Adapter Ollama chỉ là nhánh tùy chọn mở rộng để quan sát model thật chọn tool trong đúng cùng khung giới hạn.
2. **Lớp giữ chuyển trạng thái (State Transitions) nằm ở tầng Domain / Workflow Service — KHÔNG nằm rải rác trong HTTP Route!**
   - Nhờ tách bạch này, dù bạn điều khiển quy trình qua **CLI**, qua **FastAPI HTTP**, hay qua **Automated Tests**, tất cả đều đi qua **đúng một bộ luật chuyển trạng thái duy nhất** — không bao giờ có chuyện CLI chặn nhảy cóc `awaiting_review` còn API lại lỡ cho qua!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cách cả CLI lẫn HTTP Route cùng gọi đúng một hàm `WorkflowService.advance(...)` và chỉ khác nhau ở tầng trình bày đầu ra:

```python
class WorkflowService:
    def advance(self, status: str) -> tuple[bool, str]:
        if status == "awaiting_review":
            return False, "Phải duyệt bản nháp trước khi công bố."
        return True, "validated"


svc = WorkflowService()

# Cả CLI và HTTP API đều dùng CHUNG 1 WorkflowService!
ok_cli, res_cli = svc.advance("awaiting_review")
ok_api, res_api = svc.advance("awaiting_review")
http_code = 200 if ok_api else 409

print("CLI nhận từ Service:", ok_cli, "|", res_cli)
print("API map từ Service: ", f"HTTP {http_code} | {res_api}")
```

## 4. Tự kiểm tra

**08.01A.** Core có chạy khi chưa cài Ollama không?

**08.01B.** Lớp nào giữ chuyển trạng thái khác HTTP?

---

**Đáp án ngắn:**

- **08.01A:** **Có.** Toàn bộ workflow lõi (validate, tính Decimal, review, SQLite transaction, CLI, API và `ScriptedPlanner` demo) chạy hoàn chỉnh cục bộ mà không cần cài Ollama.
- **08.01B:** Lớp **Workflow Engine / Service (tầng nghiệp vụ / domain)** giữ các quy tắc chuyển trạng thái; tầng HTTP (`api.py`) chỉ lo nhận request, gọi service và ánh xạ kết quả sang mã trạng thái HTTP.

[Mục lục phần](../README.md) · [Bài trước](../../07-tracing-and-evaluation/lessons/04-evaluate-an-agent.md) · [Bài tiếp](../../08-report-project-and-api/lessons/02-cli-review-and-publication.md)
