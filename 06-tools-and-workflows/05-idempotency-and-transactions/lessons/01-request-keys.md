# Bài 05.01 — Idempotency key: gửi lại không tạo tác vụ mới

## 1. Tại sao nút "Gửi lại" rất dễ tạo 2 đơn hàng hoặc 2 lần chạy trùng nhau?

Khi mạng chập chờn hoặc người dùng bấm đúp nút *Tạo báo cáo*, client gửi cùng một lệnh `POST /runs` hai lần liên tiếp. Nếu server không có cơ chế nhận diện, nó sẽ tạo ra **2 run trùng lặp (`run-101` và `run-102`)**!

**Idempotency Key** giải quyết bằng cách gắn cho mỗi ý định nghiệp vụ một mã duy nhất (ví dụ header `Idempotency-Key: req-abc-001`):

```mermaid
flowchart TD
    R["POST /runs + Idempotency-Key + Payload"] --> CHK{"Key đã tồn tại trong DB?"}
    CHK -->|"Chưa tồn tại"| NEW["Tạo run mới + lưu (key, payload_hash, response)"]
    CHK -->|"Đã tồn tại + CÙNG payload_hash"| REP["200 OK (REPLAY): Trả lại đúng kết quả cũ, KHÔNG tạo trùng!"]
    CHK -->|"Đã tồn tại + KHÁC payload_hash"| ERR["409 CONFLICT: CHẶN ngay, KHÔNG ghi đè im lặng!"]
```

> **Thử tận mắt ở Phòng thí nghiệm Tool & Workflow bên trên:** chọn tab **Idempotency & Lock**, bấm chuyển giữa **Trùng Key + Cùng Payload** (an toàn replay) và **Trùng Key + Khác Payload** (`409 CONFLICT`)!

## 2. Hai sai lầm kinh điển làm hỏng hoàn toàn Idempotency Key

1. **Tạo một `uuid4()` MỚI ở mỗi lần retry!**
   - Nếu lần gọi 1 gửi `key = uuid_A`, timeout, lần retry 2 lại tự sinh `key = uuid_B` → server thấy hai key khác nhau hoàn toàn nên vẫn tạo **2 tác vụ trùng lặp**!
   - **Luật bắt buộc:** Client phải sinh `idempotency_key` **MỘT LẦN trước khi gửi lần đầu**, lưu lại và gửi **đúng key đó** cho mọi lần retry của cùng tác vụ.
2. **Trùng key nhưng `payload` khác lại ghi đè im lặng!**
   - Nếu client gửi lại `key = req-abc` nhưng đổi sang bộ dữ liệu CSV khác (`payload_hash` khác) → đó là **lỗi tái sử dụng nhầm key của client!**
   - Server **KHÔNG được ghi đè im lặng** (sẽ làm mất dấu kết quả cũ), mà phải trả **`409 Conflict`** báo rõ key đã gắn với payload khác.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng bảng lưu `(key → payload_hash, run_id)` xử lý đúng cả 3 tình huống: tạo mới, retry an toàn, và từ chối trùng key khác payload:

```python
import hashlib

idempotency_store: dict[str, dict] = {}


def create_run_idempotent(key: str, payload: str) -> tuple[int, str]:
    p_hash = hashlib.sha256(payload.encode()).hexdigest()[:12]
    existing = idempotency_store.get(key)
    if existing is None:
        run_id = f"run-{len(idempotency_store) + 1:03d}"
        idempotency_store[key] = {"payload_hash": p_hash, "run_id": run_id}
        return 201, f"Tạo mới {run_id}"
    if existing["payload_hash"] == p_hash:
        return 200, f"REPLAY an toàn -> trả lại đúng {existing['run_id']}"
    return 409, f"CONFLICT: Key '{key}' đã gắn với payload khác, KHÔNG ghi đè im lặng!"


print("1. Lần gửi đầu:               ", create_run_idempotent("req-001", "csv=snap_A"))
print("2. Retry cùng key + payload:  ", create_run_idempotent("req-001", "csv=snap_A"))
print("3. Trùng key + KHÁC payload:  ", create_run_idempotent("req-001", "csv=snap_B"))
```

## 4. Tự kiểm tra

**05.01A.** Mỗi retry tạo key mới có giúp nhận ra cùng tác vụ không?

**05.01B.** Cùng key nhưng payload khác có nên ghi đè im lặng không?

---

**Đáp án ngắn:**

- **05.01A:** **Không.** Nếu mỗi lần retry sinh một key mới thì server không thể nhận diện đó là cùng một tác vụ và vẫn sẽ tạo trùng; mọi lần retry của cùng một yêu cầu phải gửi lại đúng một `idempotency_key`.
- **05.01B:** **Không.** Cùng key nhưng payload khác là sai hợp đồng sử dụng key; server phải từ chối rõ ràng (như `409 Conflict`) thay vì ghi đè im lặng.

[Mục lục phần](../README.md) · [Bài trước](../../04-errors-and-recovery/lessons/04-resume-and-stop-conditions.md) · [Bài tiếp](../../05-idempotency-and-transactions/lessons/02-local-effect-ledger.md)
