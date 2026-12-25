# Bài 01.01 — Từ hàm Python tới một tool có hợp đồng

## 1. Một Tool AI thực sự gồm những gì?

Nhiều người mới nghĩ *"Tool chỉ là vài dòng mô tả viết trong prompt để bảo LLM gọi"*. **Không phải!** Một **Tool** trong hệ thống AI chuẩn kỹ thuật là sự kết hợp của **3 thành phần chặt chẽ**:

| Thành phần | Vai trò | Ví dụ với `aggregate_sales` |
| --- | --- | --- |
| **1. Mô tả & Schema (Contract)** | Định nghĩa tên tool, mô tả ngắn, kiểu dữ liệu & ràng buộc tham số cho model và parser | `currency: Literal["USD"]` (KHÔNG mở tham số `file_path` tùy ý!) |
| **2. Hàm thực thi (Python Handler)** | Đoạn code thật chạy ở phía ứng dụng/server để tính toán hoặc tra cứu | Đọc snapshot đã khóa, cộng bằng `Decimal`, trả cấu trúc chuẩn |
| **3. Chính sách quyền & Ngữ cảnh tin cậy** | Xác định tool có được phép chạy ở bước hiện tại không và lấy nguồn dữ liệu từ server | `trusted_context.snapshot_path` do server cấp, model không chạm được |

## 2. Tại sao `aggregate_sales` KHÔNG ĐƯỢC nhận đường dẫn file bất kỳ do model chọn?

Nếu bạn mở tham số `file_path: str` cho LLM tự điền:
- Khi gặp prompt injection hoặc ảo giác, model có thể truyền `file_path = "/etc/passwd"` hoặc đọc nhầm file CSV của khách hàng khác (**Path Traversal / rò rỉ dữ liệu**)!
- **Cách thiết kế chuẩn:** Đường dẫn tệp / `snapshot_id` phải do **phía server cấp qua `TrustedContext`**, còn model chỉ chọn các tham số nghiệp vụ an toàn nằm trong phạm vi hẹp đã quy định!

> **Thử ngay ở Phòng thí nghiệm Tool & Workflow bên trên:** mở tab **Tool & Allowlist**, bấm nút **`Truyền path ngoài /etc/passwd`** để thấy cơ chế chặn ngay lập tức ở tầng Schema & Trusted Context!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa sự khác biệt giữa hàm Python có hợp đồng chặt (lấy snapshot từ `trusted_context`) và việc chặn tham số `file_path` ngoài hợp đồng:

```python
from decimal import Decimal

ALLOWED_ARGS = {"currency"}


def run_aggregate_sales(model_args: dict, trusted_snapshot: list[dict]) -> dict:
    extra_keys = set(model_args.keys()) - ALLOWED_ARGS
    if extra_keys:
        raise ValueError(f"CHẶN: Tham số ngoài hợp đồng {sorted(extra_keys)} không được phép!")
    total = sum((Decimal(row["amount"]) for row in trusted_snapshot), Decimal("0.00"))
    return {"currency": model_args.get("currency", "USD"), "total": str(total)}


trusted_rows = [{"region": "North", "amount": "24.00"}, {"region": "South", "amount": "25.50"}]
print("Gọi hợp lệ:", run_aggregate_sales({"currency": "USD"}, trusted_rows))

try:
    run_aggregate_sales({"file_path": "/etc/passwd"}, trusted_rows)
except ValueError as exc:
    print("Gọi kèm file_path ->", exc)
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 10 (`projects/10-ops-copilot-agent`) & Repo 11 (`projects/11-voice-support-agent`):** Mọi tool tra cứu đơn hàng hay đọc sổ tay đều là hàm Python có Pydantic schema chặt chạy ở backend; kết nối SQLite và thư mục tài liệu luôn do server giữ kín chứ không nhận đường dẫn từ LLM.

## 5. Tự kiểm tra

**01.01A.** Một tool có phải chỉ là mô tả bằng prompt không?

**01.01B.** aggregate_sales nên nhận đường dẫn file bất kỳ do model chọn không?

---

**Đáp án ngắn:**

- **01.01A:** **Không.** Một tool gồm đủ: mô tả/schema hợp đồng đầu vào–đầu ra, handler thực thi bằng code ở phía ứng dụng, và chính sách kiểm soát quyền/ngữ cảnh.
- **01.01B:** **Không.** Cho model tự truyền đường dẫn file bất kỳ dễ gây lộ file hệ thống (*path traversal*) hoặc đọc sai dữ liệu; nguồn snapshot phải do phía server cấp qua trusted context.

[Mục lục phần](../README.md) · [Bài tiếp](../../01-tools-and-workflows/lessons/02-model-proposal-and-execution.md)
