# Bài 04.02 — Retry có giới hạn và chỉ ở ranh giới an toàn

## 1. Đọc đúng tham số `max_attempts` và Exponential Backoff

Hai khái niệm rất dễ đếm nhầm lệch 1:
- **`max_attempts = 2`** nghĩa là handler được chạy **tối đa `2` lần tất cả**: **1 lần chạy ban đầu + 1 lần retry** (KHÔNG phải 1 lần đầu + 2 lần retry = 3 lần!).
- Khi chờ giữa các lần thử lại ngoài thực tế, ta dùng **Exponential Backoff + Jitter** (giãn thời gian chờ tăng dần theo cấp số nhân cộng thêm dao động ngẫu nhiên) để tránh hàng nghìn client đồng loạt dội lại làm sập server đang hồi phục (*thundering herd*).

![Lịch backoff minh họa, không phải delay của core](../../figures/retry-delays.png)

> **Thử kết hợp trực tiếp ở Phòng thí nghiệm Tool & Workflow bên trên:** chọn tab **Retry & Timeout**, đổi `max_attempts` và chuyển giữa **Tool chỉ đọc** vs **Tool gửi email** để thấy chính sách retry tự động cảnh báo ngay khi gặp tác dụng phụ bên ngoài!

## 2. Ranh giới an toàn: Policy của `read-only` KHÔNG dùng cho `send_email`!

- Với **tool chỉ đọc (read-only)** như đọc snapshot hay gọi API tra cứu tỷ giá: retry 2–3 lần khi gặp timeout gần như vô hại vì không làm thay đổi trạng thái hệ thống ngoài.
- Với **tool có tác dụng phụ bên ngoài (như gửi email, thanh toán, đăng bài)**: chính sách retry của read-only **KHÔNG tự an toàn!** Nếu lần gọi đầu đã gửi xong email nhưng bị timeout trên đường trả phản hồi, lần retry thứ 2 sẽ gửi thêm một email trùng lặp nữa — trừ khi hệ thống bên nhận hỗ trợ và xác nhận chặt **Idempotency Key**.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng chính xác `max_attempts = 2` chỉ gọi handler tối đa 2 lần, kèm lịch giãn cách backoff minh họa:

```python
def run_with_retry(max_attempts: int, fail_times: int) -> dict:
    attempts = 0
    backoff_schedule = []
    while attempts < max_attempts:
        attempts += 1
        if attempts > fail_times:
            return {"ok": True, "attempts_used": attempts, "delays_s": backoff_schedule}
        if attempts < max_attempts:
            backoff_schedule.append(0.5 * (2 ** (attempts - 1)))
    return {"ok": False, "attempts_used": attempts, "delays_s": backoff_schedule, "status": "blocked"}


print("max_attempts=2, lỗi 1 lần rồi thành công:", run_with_retry(max_attempts=2, fail_times=1))
print("max_attempts=2, lỗi cả 2 lần -> blocked: ", run_with_retry(max_attempts=2, fail_times=5))
```

## 4. Tự kiểm tra

**04.02A.** max_attempts=2 cho tối đa mấy lần handler?

**04.02B.** Read-only retry policy có tự an toàn cho gửi email không?

---

**Đáp án ngắn:**

- **04.02A:** Tối đa **`2` lần** gọi handler (gồm 1 lần đầu và tối đa 1 lần thử lại).
- **04.02B:** **Không.** Gửi email là tác dụng phụ bên ngoài không hoàn tác được nên áp dụng chính sách retry kiểu read-only dễ gây gửi trùng nhiều email khi gặp timeout/mất phản hồi.

[Mục lục phần](../README.md) · [Bài trước](../../04-errors-and-recovery/lessons/01-classify-failures.md) · [Bài tiếp](../../04-errors-and-recovery/lessons/03-timeouts-and-cancellation.md)
