# Bài 02.02 — Chiến lược Test phân tầng & Evaluation Gate

## 1. Kim tự tháp Kiểm thử dành riêng cho AI Engineer

| Tầng kiểm thử | Thời gian chạy | Chạy khi nào? | Kiểm chứng cái gì? |
| --- | :---: | --- | --- |
| **Tầng 1 — Unit & Schema Test** | `< 5 giây` | Mọi commit | Tiền xử lý, `Decimal`, Allowlist, Pydantic, khử trùng lặp, lỗi 400/409/422 |
| **Tầng 2 — Integration & Consistency** | `5–30 giây` | Mọi PR | Offline ↔ HTTP API khớp dự đoán, SQLite rollback, WebSocket/Mock Adapter |
| **Tầng 3 — Golden Evaluation Gate** | `1–5 phút` | Khi đổi Prompt / Model / Index | Chấm Recall@k, MRR, Faithfulness, Abstention, tốc độ/chi phí trên bộ Gold |
| **Tầng 4 — Shadow / Canary Production** | Liên tục | Khi ra mắt phiên bản mới | Cho 5–10% traffic thật chạy thử hoặc chạy song song (shadow) để đo p95 & lỗi thật |

## 2. Quy tắc đặt ngưỡng cho Evaluation Gate: Chống tụt lùi (*No Regression*)

Đừng bao giờ đặt điều kiện kiểu `assert accuracy == 0.967` (cứng 1 con số → dễ vỡ mỗi khi đổi máy!). Thay vào đó, luôn dùng **ngưỡng sàn tối thiểu + kiểm tra không tụt lùi so với baseline**:
- **Kiểm tra cứng (Deterministic):** 100% đúng JSON schema, 0% vi phạm Allowlist, 100% khớp tổng `Decimal`.
- **Kiểm tra định lượng (Statistical):** `Recall@3 >= 0.85`, `Abstention >= 0.80`, `p95_latency <= 1500ms`.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây so sánh một phiên bản mới (`candidate`) với phiên bản đang chạy (`baseline`) để chặn bản làm tụt chất lượng:

```python
baseline = {"recall": 0.90, "abstain": 0.85, "p95_ms": 950}
candidates = [
    {"name": "v2_faster_prompt", "recall": 0.91, "abstain": 0.88, "p95_ms": 780},
    {"name": "v3_aggressive_chunk", "recall": 0.94, "abstain": 0.70, "p95_ms": 820},
]

for c in candidates:
    no_regression = (c["recall"] >= baseline["recall"] - 0.02) and (c["abstain"] >= baseline["abstain"] - 0.02)
    status = "DUYỆT PHÁT HÀNH" if no_regression else "CHẶN (tụt lùi Abstention quá ngưỡng!)"
    print(f"{c['name']:20s} -> recall={c['recall']}, abstain={c['abstain']} | {status}")
```

## 4. Tự kiểm tra

**02.02A.** Vì sao trong Evaluation Gate nên kiểm tra theo ngưỡng tối thiểu / chống tụt lùi thay vì `assert score == 0.967` chính xác từng chữ số?

**02.02B.** Shadow deployment (chạy song song âm thầm) giúp giảm rủi ro gì trước khi mở 100% traffic cho model mới?

---

**Đáp án ngắn:**

- **02.02A:** Vì mô hình ML/LLM có dao động nhỏ giữa các lần chạy, phần cứng hoặc phiên bản thư viện; ép bằng cứng một con số tạo ra test dễ vỡ (flaky), trong khi kiểm tra ngưỡng sàn và không tụt lùi bảo vệ đúng chất lượng nghiệp vụ.
- **02.02B:** Cho phép ghi nhận độ trễ, tỷ lệ lỗi và so sánh đầu ra của model mới trên **dữ liệu thật ngoài đời** mà hoàn toàn không gây ảnh hưởng tới câu trả lời người dùng đang nhận.

[Mục lục phần](../README.md) · [Bài trước](../../02-ci-cd-and-testing/lessons/01-ci-pipeline-for-ai.md) · [Bài tiếp](../../02-ci-cd-and-testing/lessons/03-smoke-tests-and-release-safety.md)
