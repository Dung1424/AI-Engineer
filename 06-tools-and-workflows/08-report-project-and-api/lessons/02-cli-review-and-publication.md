# Bài 08.02 — CLI: đọc bản nháp rồi review

## 1. Tách rõ 2 nhịp khi chạy thực tế bằng CLI

Khi tự tay chạy project báo cáo doanh số qua CLI, quy trình luôn có **điểm dừng có chủ đích** để con người đọc và kiểm chứng bản nháp:

```mermaid
flowchart LR
    C1["1. Lệnh run-to-review<br/>Chụp snapshot → Validate → Tính 91.45 USD → Tạo nháp + hash"] --> STOP["DỪNG TẠI awaiting_review<br/>(TUYỆT ĐỐI KHÔNG tự approve!)"]
    STOP --> READ["2. Người dùng đọc bản nháp,<br/>đối chiếu số liệu & draft_hash"]
    READ --> C2["3. Chạy lệnh review --approve<br/>kèm đúng draft_hash & expected_version"]
    C2 --> PUB["Ghi publication + completed<br/>trong 1 transaction SQLite"]
```

## 2. Phân biệt rõ lệnh học CLI `run-to-review` vs kịch bản `project/demo.py`

1. **Lệnh `run-to-review` KHÔNG bao giờ tự `approve`!**
   - Đúng như tên gọi, nó chỉ đưa tác vụ chạy tới điểm dừng `awaiting_review`, in ra nội dung bản nháp, `draft_hash` và `version` để bạn tự đọc rồi quyết định duyệt hay từ chối.
2. **Demo tự duyệt (`python project/demo.py`) CHỈ áp dụng cho dữ liệu fixture giả lập!**
   - Tệp `project/demo.py` có bước tự động bấm approve nhằm minh họa trơn tru toàn bộ vòng đời từ đầu tới cuối trên **bộ dữ liệu CSV fixture giả lập** của bài học.
   - Ngoài thực tế (với dữ liệu kinh doanh thật), tuyệt đối không được gắn auto-approve lén lút bỏ qua mắt người kiểm duyệt!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng luồng CLI 2 bước: `run_to_review` luôn dừng lại ở `awaiting_review`, rồi bước `approve` yêu cầu khớp đúng `draft_hash`:

```python
import hashlib


def run_to_review(total_usd: str) -> dict:
    draft = f"Báo cáo doanh số kỳ mẫu: Tổng = {total_usd} USD"
    d_hash = hashlib.sha256(draft.encode()).hexdigest()[:12]
    return {"status": "awaiting_review", "draft": draft, "draft_hash": d_hash, "published": False}


def approve_cli(run: dict, expected_hash: str) -> dict:
    assert run["status"] == "awaiting_review"
    assert run["draft_hash"] == expected_hash, "Hash bản nháp không khớp!"
    return {**run, "status": "completed", "published": True}


r = run_to_review("91.45")
print("1. Sau run-to-review -> status:", r["status"], "| published:", r["published"], "| hash:", r["draft_hash"])
r_done = approve_cli(r, expected_hash=r["draft_hash"])
print("2. Sau người duyệt approve -> status:", r_done["status"], "| published:", r_done["published"])
```

## 4. Tự kiểm tra

**08.02A.** run-to-review có tự approve không?

**08.02B.** Demo tự approve áp dụng cho dữ liệu nào?

---

**Đáp án ngắn:**

- **08.02A:** **Không.** Lệnh `run-to-review` cố tình dừng lại ở trạng thái `awaiting_review` để người dùng tự đọc bản nháp và kiểm tra `draft_hash` trước khi quyết định duyệt.
- **08.02B:** Chỉ áp dụng cho **bộ dữ liệu fixture giả lập** trong `project/demo.py` nhằm minh họa trọn luồng khi học, không dùng để tự duyệt dữ liệu thật.

[Mục lục phần](../README.md) · [Bài trước](../../08-report-project-and-api/lessons/01-project-contract-and-layers.md) · [Bài tiếp](../../08-report-project-and-api/lessons/03-api-and-recovery.md)
