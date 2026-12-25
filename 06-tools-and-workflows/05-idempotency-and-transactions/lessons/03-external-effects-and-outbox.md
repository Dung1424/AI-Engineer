# Bài 05.03 — Effect ngoài và khoảng trống khi crash

## 1. Khoảng trống Crash (*Crash Window*) và Mất Acknowledgement

Khi ứng dụng của bạn gọi một dịch vụ bên ngoài (gửi email, gọi webhook, thanh toán):

```mermaid
flowchart LR
    A["1. Lưu ý định vào bảng Outbox<br/>(cùng transaction với completed)"] --> B["2. Worker đọc Outbox → gọi API ngoài"]
    B --> C["3. API ngoài ĐÃ gửi email xong!"]
    C -.->|"Mất mạng / Crash trước khi ghi 'sent'!"| D["4. Worker không nhận được ACK<br/>→ Tưởng chưa gửi → Gửi lại lần 2!"]
```

Hai sự thật cốt lõi của kỹ thuật hệ thống phân tán mà mọi AI Engineer cần thuộc lòng:

1. **Mất acknowledgement (ACK) KHÔNG có nghĩa effect chắc chắn chưa xảy ra!**
   - Dịch vụ bên ngoài có thể đã thực thi xong rồi mới đứt kết nối ngay trước khi gửi lại `200 OK` (hoặc app của bạn crash ngay sau khi nhận `200 OK` nhưng trước khi kịp đánh dấu `sent` trong DB).
2. **Mẫu Transactional Outbox KHÔNG TỰ bảo đảm email chỉ gửi đúng 1 lần (*exactly-once*)!**
   - **Outbox** giải quyết bài toán **không làm rơi mất sự kiện** (*at-least-once delivery*: đảm bảo nếu transaction nghiệp vụ commit thì sự kiện chắc chắn sẽ được worker lấy ra gửi).
   - Vì worker có thể gửi lại khi mất ACK, Outbox cho ta tính chất **ít nhất một lần (*at-least-once*)**. Muốn tránh gửi trùng thực sự (*effectively-once*), **phía hệ thống nhận bên ngoài** cũng phải hỗ trợ **khử trùng lặp theo Idempotency Key** (hoặc người vận hành có quy trình đối soát — *reconciliation*)!

## 2. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng một hàng đợi `outbox` đơn giản và cho thấy vì sao cùng một sự kiện `ev-1` vẫn có thể bị giao 2 lần nếu phía nhận không kiểm tra `idempotency_key`:

```python
outbox = [{"event_id": "ev-1", "to": "boss@company.com", "status": "pending"}]
received_keys: set[str] = set()
emails_actually_sent = 0


def external_email_provider(event_id: str, dedup_enabled: bool, drop_ack: bool) -> bool:
    global emails_actually_sent
    if not (dedup_enabled and event_id in received_keys):
        emails_actually_sent += 1
        received_keys.add(event_id)
    if drop_ack:
        raise TimeoutError("Mất ACK sau khi email ĐÃ được gửi!")
    return True


# Lần 1: Email đã gửi nhưng bị mất ACK -> outbox vẫn ở 'pending'
try:
    external_email_provider("ev-1", dedup_enabled=True, drop_ack=True)
except TimeoutError as exc:
    print("Lần 1:", exc)

# Lần 2: Worker gửi lại từ Outbox với CÙNG event_id -> nhờ phía nhận dedup nên chỉ gửi đúng 1 email!
external_email_provider("ev-1", dedup_enabled=True, drop_ack=False)
outbox[0]["status"] = "confirmed"
print(f"Lần 2 thành công! Tổng số email thực sự gửi đi = {emails_actually_sent} | outbox = {outbox[0]['status']}")
```

## 3. Tự kiểm tra

**05.03A.** Mất acknowledgement có nghĩa effect chắc chưa xảy ra không?

**05.03B.** Outbox có tự bảo đảm email gửi đúng một lần không?

---

**Đáp án ngắn:**

- **05.03A:** **Không.** Effect bên ngoài hoàn toàn có thể đã xảy ra thành công rồi mới xảy ra lỗi mạng hoặc crash trước khi ứng dụng nhận được phản hồi xác nhận (ACK).
- **05.03B:** **Không.** Transactional Outbox chỉ đảm bảo gửi *ít nhất một lần (at-least-once)* để không mất sự kiện; muốn tránh gửi trùng khi retry phải có thêm cơ chế khử trùng lặp (idempotency) ở phía dịch vụ nhận hoặc đối soát.

[Mục lục phần](../README.md) · [Bài trước](../../05-idempotency-and-transactions/lessons/02-local-effect-ledger.md) · [Bài tiếp](../../05-idempotency-and-transactions/lessons/04-concurrency-and-versions.md)
