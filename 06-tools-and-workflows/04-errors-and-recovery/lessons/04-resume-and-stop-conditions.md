# Bài 04.04 — Resume, terminal state và điều kiện dừng

## 1. `Resume` phải kế thừa lịch sử ngân sách — KHÔNG xóa `step_count` về 0!

Khi một run gặp lỗi tạm thời hết retry và rơi vào trạng thái `blocked`, kỹ sư khắc phục nguyên nhân (ví dụ bật lại server phụ thuộc) rồi gọi lệnh **`resume`**.

**Chi tiết thiết kế cực kỳ quan trọng:**
- **`Resume` KHÔNG được xóa toàn bộ `step_count` về 0!**
- Vì sao? Nếu mỗi lần `resume` lại reset `step_count = 0`, một workflow bị lỗi lặp có thể được `resume` vô hạn lần mà không bao giờ chạm trần ngân sách tổng (`max_steps`), làm mất hoàn toàn vết kiểm toán thực tế số bước đã tiêu tốn! Thay vào đó, `resume` giữ nguyên lịch sử đếm bước (hoặc ghi rõ phần gia hạn ngân sách có chủ đích trong audit log).

## 2. Phân biệt rõ hai loại "Dừng": `model_finished` ≠ `completed / published`!

Một lỗi nhận thức rất hay gặp khi nối Agent vào Workflow:
- Khi vòng lặp LLM trả về thông báo dừng **`model_finished`** (model tự nói *"Tôi đã làm xong rồi!"*), điều đó **CHỈ có nghĩa là vòng lặp sinh token/tool calling của model đã dừng**.
- Nó **KHÔNG hề có nghĩa báo cáo đã được công bố (`published`) hay workflow đã hoàn thành nghiệp vụ (`completed`)!**
  - Trong project Chặng 6, ngay cả khi Agent dừng với `model_finished`, báo cáo vẫn mới ở mức nháp chờ kiểm chứng số liệu và chờ con người duyệt công bố!

| Trạng thái kết thúc | Có được `resume` tiếp không? | Ý nghĩa |
| --- | :---: | --- |
| `blocked` | **Có** (sau khi xử lý nguyên nhân) | Tạm dừng do lỗi tạm thời hoặc hết budget tạm |
| `awaiting_review` | Không `advance` tự động; chờ `approve/reject` | Chốt chặn duyệt của con người |
| `completed` / `rejected` / `failed` / `cancelled` | **Không (Terminal State)** | Điểm dừng cuối cùng — mọi yêu cầu chạy tiếp bị chặn |

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng `resume` giữ nguyên `step_count` tích lũy và chặn mọi nỗ lực `resume` từ terminal state:

```python
TERMINAL_STATES = {"completed", "rejected", "failed", "cancelled"}


def resume_run(state: dict) -> dict:
    if state["status"] in TERMINAL_STATES:
        raise ValueError(f"CHẶN: Trạng thái cuối '{state['status']}' không được phép resume!")
    if state["status"] != "blocked":
        raise ValueError(f"CHẶN: Chỉ resume được từ 'blocked' (hiện tại: '{state['status']}').")
    # Giữ nguyên step_count đã tích lũy, KHÔNG reset về 0!
    return {**state, "status": "validated", "resume_count": state["resume_count"] + 1}


run = {"run_id": "r1", "status": "blocked", "step_count": 4, "resume_count": 0}
resumed = resume_run(run)
print("Sau resume -> step_count vẫn được giữ nguyên:", resumed)

try:
    resume_run({"run_id": "r2", "status": "completed", "step_count": 5, "resume_count": 0})
except ValueError as exc:
    print("Thử resume từ terminal state ->", exc)
```

## 4. Tự kiểm tra

**04.04A.** Resume có xóa toàn bộ step_count không?

**04.04B.** model_finished có tự nghĩa báo cáo đã được công bố không?

---

**Đáp án ngắn:**

- **04.04A:** **Không.** `Resume` phải giữ nguyên `step_count` đã tích lũy để bảo toàn vết kiểm toán và giới hạn tổng số bước, tránh vòng lặp lỗi vô hạn.
- **04.04B:** **Không.** `model_finished` chỉ báo model đã kết thúc lượt trả lời/chọn tool; nó không đồng nghĩa dữ liệu đã được xác minh hay báo cáo đã được duyệt và công bố (`published`).

[Mục lục phần](../README.md) · [Bài trước](../../04-errors-and-recovery/lessons/03-timeouts-and-cancellation.md) · [Bài tiếp](../../05-idempotency-and-transactions/lessons/01-request-keys.md)
