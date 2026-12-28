# Bài 07.03 — Shadow Mode, Canary Rollout (5% → 25% → 100%) & Rollback an toàn

## 1. Ba chiến lược phát hành Model / Prompt mới mà không làm sập trải nghiệm khách

Dù model mới hoặc prompt mới đã vượt qua Golden Eval ở môi trường test, dữ liệu người dùng thật ngoài đời vẫn luôn có những ca dị biệt chưa từng gặp. Đừng bao giờ thay 100% traffic trong 1 phát duy nhất!

| Chiến lược | Cách vận hành | Rủi ro với người dùng | Khi nào nên dùng |
| --- | --- | --- | --- |
| **Shadow Mode** (Chạy bóng) | Nhân bản request thật gửi song song cho model mới ở nền; **chỉ log kết quả**, vẫn trả lời user bằng model cũ | **0% rủi ro** | Đổi model cốt lõi (VD: đổi LLM provider, đổi model phát hiện gian lận / dự báo mới) |
| **Canary Rollout** | Mở dần lưu lượng cho bản mới: **`5% → 25% → 50% → 100%`**, kiểm SLO ở mỗi nấc | Nhỏ, khoanh vùng được | Cập nhật prompt, reranker, model phân loại hoặc thay đổi kiến trúc RAG |
| **Blue-Green Deploy** | Chạy 2 cụm giống hệt nhau (Blue cũ · Green mới); kiểm smoke test xong mới chuyển Load Balancer sang Green | Thấp, **rollback trong 5 giây** | Nâng cấp phiên bản dịch vụ backend / Docker image lớn |

```mermaid
flowchart LR
    T["100% Traffic thật"] --> S["Bước 1: Shadow Mode (24h)<br/>So sánh Latency & Output nền · 0% rủi ro"]
    S --> C1["Bước 2: Canary 5%<br/>Kiểm 5xx < 0.5% · p95 ổn định"]
    C1 --> C2["Bước 3: Canary 25% → 100%"]
    C1 -->|"Vượt ngưỡng lỗi SLO"| RB["Auto Rollback về 100% bản cũ!"]
```

## 2. Quy tắc "Cắt lỗ tự động" (Automated Rollback Criteria)

Trước khi bấm deploy Canary 5%, luôn khai báo trước 3 điều kiện tự động quay xe:
1. Tỷ lệ lỗi `5xx` hoặc lỗi parse JSON tăng vượt `1%` trong 5 phút liên tiếp.
2. Độ trễ `p95` tăng quá `30%` so với baseline cùng khung giờ.
3. Tỷ lệ từ chối (`Abstention`) hoặc vi phạm Guardrail tăng đột biến bất thường.

## 3. Thực hành viết bộ điều phối định tuyến Canary theo tỷ lệ phần trăm bằng Python

```python
import hashlib

def assign_canary_bucket(user_id, canary_percent=10):
    # Hash cố định user_id -> cùng 1 người dùng luôn rơi vào cùng 1 phiên bản (sticky)
    bucket = int(hashlib.sha256(user_id.encode()).hexdigest()[:8], 16) % 100
    return "canary_v2" if bucket < canary_percent else "stable_v1"

users = [f"user-{i}" for i in range(1, 21)]
assigned = [assign_canary_bucket(u, canary_percent=20) for u in users]
print("Vào Canary v2:", assigned.count("canary_v2"), "/ 20 người dùng")
print("User-5 cố định:", assign_canary_bucket("user-5", 20), "==", assign_canary_bucket("user-5", 20))
```

## 4. Tự kiểm tra

**07.03A.** Sự khác biệt cốt lõi giữa **Shadow Mode** và **Canary Rollout 5%** là gì?

**07.03B.** Vì sao khi chia nhóm Canary ta nên hash theo `user_id` thay vì dùng `random.random()` ở mỗi request?

---

**Đáp án ngắn:**

- **07.03A:** **Shadow Mode** chạy song song bản mới ở nền để ghi log so sánh mà **0% người dùng nhìn thấy** kết quả mới; **Canary 5%** trả thật kết quả bản mới cho 5% người dùng để đo phản ứng thực tế.
- **07.03B:** Hash theo `user_id` đảm bảo tính nhất quán (sticky): cùng 1 người dùng không bị giật qua giật lại giữa hai phiên bản câu trả lời khác nhau trong cùng một phiên trò chuyện.
