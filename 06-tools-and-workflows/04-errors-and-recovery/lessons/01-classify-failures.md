# Bài 04.01 — Lỗi nào sửa dữ liệu, lỗi nào thử lại

## 1. Phân loại lỗi trước khi quyết định Retry hay Dừng!

Không phải lỗi nào cũng nên bấm "Thử lại" (*retry*)! Trong hệ thống workflow chuyên nghiệp, mọi ngoại lệ phải được phân vào đúng 1 trong 2 nhóm:

| Loại lỗi | Ví dụ thực tế | Có nên Retry? | Trạng thái đích trên Graph |
| --- | --- | :---: | --- |
| **Lỗi tất định / Lỗi dữ liệu (Permanent / Validation Error)** | **Trùng `order_id`**, thiếu cột bắt buộc, giá tiền âm, sai schema, 400/422 | **KHÔNG!** Thử lại 1,000 lần vẫn sai y hệt | **`failed`** (dừng ngay, báo rõ dòng/cột để sửa dữ liệu nguồn) |
| **Lỗi tạm thời (Transient Error)** | Mạng chập chờn, timeout ngắn, `HTTP 429 / 503`, DB bị khóa thoáng qua | **Có thể retry có giới hạn** (nếu thao tác an toàn!) | Hết số lần thử → **`blocked`** (chờ khắc phục rồi `resume`) |

## 2. Nhắc lại phân biệt tầng HTTP và tầng Trạng thái Nghiệp vụ

Khi gọi endpoint `POST /runs/{run_id}/advance` và nhận về **`HTTP 200 OK`**:
- `HTTP 200` **CHỈ xác nhận** API đã xử lý xong yêu cầu tiến bước mà không sập server.
- Nó **KHÔNG hề chắc chắn workflow đã `completed`!** Sau một lần `advance`, trạng thái mới của run trong body JSON hoàn toàn có thể là `validated`, `drafted`, `awaiting_review`, `blocked` hoặc `failed`! Client phải luôn đọc trường **`status`** bên trong JSON trả về.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây cài đặt hàm phân loại lỗi giúp tự động phân luồng giữa `failed` (lỗi dữ liệu như trùng `order_id`) và `retry / blocked` (lỗi tạm thời):

```python
def classify_error(error_code: str) -> dict:
    permanent_errors = {"duplicate_order_id", "invalid_schema", "negative_amount"}
    transient_errors = {"provider_timeout", "http_503", "rate_limited_429"}

    if error_code in permanent_errors:
        return {"retryable": False, "next_status": "failed", "action": "Dừng ngay — yêu cầu sửa dữ liệu đầu vào."}
    if error_code in transient_errors:
        return {"retryable": True, "next_status": "retry_then_blocked", "action": "Retry có giới hạn + backoff; hết lượt thì chuyển blocked."}
    return {"retryable": False, "next_status": "failed", "action": "Lỗi chưa phân loại — dừng an toàn để điều tra."}


for code in ["duplicate_order_id", "http_503", "negative_amount"]:
    print(f"{code:20s} -> {classify_error(code)}")
```

## 4. Tự kiểm tra

**04.01A.** order_id trùng có nên retry y nguyên vô hạn không?

**04.01B.** HTTP200 của advance có chắc workflow đã completed không?

---

**Đáp án ngắn:**

- **04.01A:** **Không.** Trùng `order_id` là lỗi dữ liệu tất định — retry y nguyên sẽ thất bại mãi mãi và lãng phí tài nguyên; phải dừng chuyển sang `failed` để sửa dữ liệu nguồn.
- **04.01B:** **Không.** `HTTP 200` chỉ báo lệnh `advance` đã thực thi hợp lệ ở tầng HTTP; trạng thái thực sự của workflow (có thể là `validated`, `awaiting_review`, `blocked` hoặc `failed`) phải đọc trong trường `status` của JSON phản hồi.

[Mục lục phần](../README.md) · [Bài trước](../../03-workflow-and-state/lessons/04-review-the-exact-draft.md) · [Bài tiếp](../../04-errors-and-recovery/lessons/02-retry-budget-and-backoff.md)
