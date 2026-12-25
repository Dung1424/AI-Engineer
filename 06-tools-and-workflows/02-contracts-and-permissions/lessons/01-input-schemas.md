# Bài 02.01 — Schema đầu vào: kiểm kiểu và miền giá trị

## 1. Ba hàng rào bảo vệ trước khi cho phép Handler chạy

Khi model hoặc HTTP client gửi lên một chuỗi JSON, đừng bao giờ tin và gọi thẳng vào hàm nghiệp vụ. Phải đi qua đúng **3 cổng kiểm soát nối tiếp nhau**:

```mermaid
flowchart LR
    RAW["1. Chuỗi JSON thô"] -->|"Cổng 1: Cú pháp JSON"| SYN["Parse JSON hợp lệ"]
    SYN -->|"Cổng 2: Schema (Pydantic)<br/>Kiểu dữ liệu, trường bắt buộc, miền giá trị, cấm trường thừa"| SCH["Input hợp lệ về mặt cấu trúc"]
    SCH -->|"Cổng 3: Kiểm tra Nghiệp vụ & Trạng thái<br/>run tồn tại? đang ở awaiting_review? đúng hash?"| BUS["Đủ điều kiện chạy Handler!"]
```

## 2. Hai điều Schema làm được — và KHÔNG làm được

1. **JSON đúng cú pháp CHƯA ĐỦ để gọi tool!**
   - Chuỗi `{"run_id": "", "min_amount": -999, "extra_hack": true}` là JSON đúng cú pháp 100%, nhưng sai hoàn toàn miền giá trị và chứa trường lạ!
   - Cần Schema chặt (như Pydantic với `extra="forbid"`, `ge=0`, `min_length=1`) để chặn sạch mọi tham số lệch kiểu, ngoài miền hoặc trường thừa.
2. **Schema hợp lệ KHÔNG thay thế được kiểm tra trạng thái nghiệp vụ!**
   - Một request duyệt `{"run_id": "run-01", "decision": "approve", "draft_hash": "abc"}` có thể vượt qua Schema 100%, **nhưng `run-01` hiện đang ở trạng thái `failed` hoặc `draft_hash` đã bị cũ!**
   - Chỉ lớp nghiệp vụ (đọc trạng thái thực trong database) mới quyết định được thao tác đó có hợp lệ tại thời điểm hiện tại hay không.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa rõ 3 cổng kiểm soát (Cú pháp JSON → Schema kiểu/miền → Trạng thái nghiệp vụ):

```python
import json


def check_review_call(raw_json: str, current_run_state: str) -> str:
    # Cổng 1: Cú pháp JSON
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError:
        return "TỪ CHỐI (Cổng 1): Sai cú pháp JSON."

    # Cổng 2: Schema (kiểu, miền giá trị, cấm trường thừa)
    allowed_keys = {"run_id", "decision", "draft_hash"}
    if set(data.keys()) != allowed_keys:
        return "TỪ CHỐI (Cổng 2): Thiếu hoặc thừa trường ngoài schema."
    if data["decision"] not in {"approve", "reject"} or not isinstance(data["draft_hash"], str) or not data["draft_hash"]:
        return "TỪ CHỐI (Cổng 2): Giá trị decision hoặc draft_hash không hợp lệ."

    # Cổng 3: Trạng thái nghiệp vụ
    if current_run_state != "awaiting_review":
        return f"TỪ CHỐI (Cổng 3): Schema đúng nhưng run đang ở trạng thái '{current_run_state}', không được duyệt!"
    return "HỢP LỆ CẢ 3 CỔNG -> Thực thi handler."


print(check_review_call('{"run_id": "r1", "decision": "maybe", "draft_hash": "h1"}', "awaiting_review"))
print(check_review_call('{"run_id": "r1", "decision": "approve", "draft_hash": "h1"}', "failed"))
print(check_review_call('{"run_id": "r1", "decision": "approve", "draft_hash": "h1"}', "awaiting_review"))
```

## 4. Tự kiểm tra

**02.01A.** JSON đúng cú pháp có đủ để gọi tool không?

**02.01B.** Schema hợp lệ có thay kiểm trạng thái nghiệp vụ không?

---

**Đáp án ngắn:**

- **02.01A:** **Không.** JSON đúng cú pháp vẫn có thể thiếu trường bắt buộc, sai kiểu dữ liệu, ngoài miền giá trị hợp lệ hoặc chứa trường lạ; phải qua kiểm tra schema chặt trước khi gọi handler.
- **02.01B:** **Không.** Schema chỉ xác thực hình thức và miền giá trị của đầu vào; kiểm tra trạng thái nghiệp vụ (như run có tồn tại, có đang ở `awaiting_review`, đúng version/hash không) vẫn phải thực hiện riêng ở tầng dịch vụ/nghiệp vụ.

[Mục lục phần](../README.md) · [Bài trước](../../01-tools-and-workflows/lessons/04-effects-and-trust.md) · [Bài tiếp](../../02-contracts-and-permissions/lessons/02-results-and-exact-numbers.md)
