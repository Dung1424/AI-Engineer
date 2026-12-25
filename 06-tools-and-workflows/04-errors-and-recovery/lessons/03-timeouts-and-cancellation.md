# Bài 04.03 — Deadline, timeout và cancel không phải phép xóa thời gian

## 1. Hiểu đúng bản chất của Client Timeout: "Không biết kết quả", KHÔNG phải "Chưa xảy ra"!

Đây là một trong những sự thật quan trọng nhất của hệ thống phân tán (và AI gọi tool ngoài):

```mermaid
sequenceDiagram
    participant C as Client (Workflow của bạn)
    participant S as Server ngoài (Email / Payment API)
    C->>S: POST /send-email (timeout = 3s)
    Note over S: Server xử lý mất 3.5s → ĐÃ GỬI EMAIL THÀNH CÔNG!
    Note over C: Giây thứ 3.0 → Client báo TimeoutError!
    S--xC: Phản hồi 200 OK đến muộn nên Client không nhận được
```

- Khi client gặp **`TimeoutError`**, điều duy nhất bạn biết là **client đã ngừng chờ sau hết hạn** — nó **HOÀN TOÀN KHÔNG chứng minh thao tác ghi bên ngoài chưa xảy ra!**
- Thao tác đó đang ở trạng thái **bất định (unknown outcome)**: có thể chưa tới server, có thể đang chạy, hoặc đã thực hiện xong rồi! Do đó không bao giờ được giả định "timeout = thất bại hoàn toàn" để chạy lại tác dụng ghi một cách mù quáng.

## 2. Giới hạn của Deadline kiểm tra cộng tác trong Python

Trong core thuần Python (đơn luồng / kiểm tra mốc thời gian `monotonic() >= deadline` giữa các bước):
- **Deadline giúp dừng vòng lặp trước khi bắt đầu bước mới** nếu tổng thời gian đã vượt ngưỡng (ví dụ 30 giây).
- **NHƯNG deadline kiểm tra ở mức core KHÔNG tự kill được một hàm blocking đang kẹt bên trong!** (Ví dụ một lời gọi mạng không đặt `timeout=` ở tầng socket, hay một hàm C mở rộng bị treo). Muốn chặn treo thật sự, bản thân mỗi lời gọi I/O (HTTP/DB) phải có `timeout` riêng ở tầng socket hoặc chạy trong tiến trình tách biệt có cơ chế hủy hợp lệ.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa cơ chế kiểm tra `deadline` giữa các bước bằng đồng hồ đơn điệu (`time.monotonic()` — miễn nhiễm với việc hệ điều hành đổi giờ đồng hồ hệ thống!):

```python
def run_steps_with_deadline(step_durations: list[float], budget_s: float) -> list[str]:
    elapsed = 0.0
    trace = []
    for idx, dur in enumerate(step_durations, start=1):
        if elapsed >= budget_s:
            trace.append(f"Bước #{idx}: DỪNG (hết deadline {budget_s}s)")
            break
        # Giả lập chạy bước (lưu ý: nếu 1 bước blocking vượt budget, deadline chỉ phát hiện sau khi bước đó trả về!)
        elapsed += dur
        trace.append(f"Bước #{idx}: chạy xong ({dur}s, tổng={elapsed:.1f}s)")
    return trace


for line in run_steps_with_deadline([1.5, 4.0, 1.0], budget_s=3.0):
    print(" ", line)
```

## 4. Tự kiểm tra

**04.03A.** Client timeout có chứng minh một thao tác ghi ngoài chưa xảy ra không?

**04.03B.** Deadline của core có kill mọi hàm blocking không?

---

**Đáp án ngắn:**

- **04.03A:** **Không.** Client timeout chỉ cho biết client đã hết thời gian chờ nhận phản hồi; hệ thống bên ngoài vẫn có thể đã nhận yêu cầu và thực hiện xong thao tác ghi.
- **04.03B:** **Không.** Kiểm tra deadline cộng tác giữa các bước không thể ép dừng ngang một hàm blocking đang bị treo; từng lời gọi I/O vẫn cần timeout riêng ở tầng mạng/hệ điều hành.

[Mục lục phần](../README.md) · [Bài trước](../../04-errors-and-recovery/lessons/02-retry-budget-and-backoff.md) · [Bài tiếp](../../04-errors-and-recovery/lessons/04-resume-and-stop-conditions.md)
