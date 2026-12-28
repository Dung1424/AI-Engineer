# Bài 08.01 — Khung 5 bước Thiết kế Hệ thống AI (AI System Design Framework)

## 1. Đừng bao giờ nhảy thẳng vào chọn Model khi được hỏi "Hãy thiết kế hệ thống X"!

Sai lầm lớn nhất của ứng viên ở vòng phỏng vấn **AI System Design** (và cả khi đi làm thật) là nghe đề bài xong liền nói *"Em dùng GPT-4o + Pinecone + LangChain"*. Một AI Engineer chuyên nghiệp luôn đi theo **khung 5 bước có kỷ luật** trong 35–45 phút:

```mermaid
flowchart LR
    B1["1. Làm rõ Yêu cầu & SLA<br/>QPS · p95 · Chi phí · Rủi ro"] --> B2["2. Dữ liệu & Chọn hướng<br/>Code · ML · RAG · Agent"]
    B2 --> B3["3. Kiến trúc Serving<br/>API · Queue · Cache · DB"]
    B3 --> B4["4. Guardrails & Eval<br/>Golden Set · RBAC · HITL"]
    B4 --> B5["5. Scale, Drift & Sự cố<br/>Canary · Fallback · Cost"]
```

## 2. Chi tiết 5 câu hỏi chốt hạ ở mỗi bước

1. **Bước 1 — Yêu cầu & Con số (5 phút):**
   - Bao nhiêu người dùng / lượt gọi mỗi ngày? Đỉnh QPS là bao nhiêu?
   - Độ trễ tối đa chấp nhận được (**TTFT / p95**)?
   - Nếu AI sai, hậu quả là gì (mất tiền, lộ dữ liệu mật, hay chỉ hơi bất tiện)?
2. **Bước 2 — Dữ liệu & Mô hình (8 phút):**
   - Phần nào giải bằng **code xác định / ML nhẹ**, phần nào mới cần **LLM / Vision / Audio**?
   - Dữ liệu cập nhật bao lâu 1 lần (mỗi giây, mỗi giờ, hay mỗi quý)?
3. **Bước 3 — Luồng Serving & Nút thắt (12 phút):**
   - Vẽ rõ 2 luồng tách biệt: **Offline/Ingestion Pipeline** (nạp, chia chunk, train, index) và **Online Serving Pipeline** (nhận request, cache, route, infer, validate).
   - Ước lượng nhanh **VRAM / RAM / Chi phí tháng**!
4. **Bước 4 — Đánh giá & An toàn (8 phút):**
   - Dùng Metric nào (Recall@k, Faithfulness, PR-AUC, WER, IDF1)?
   - Chống Injection, che PII, kiểm quyền RBAC và dừng HITL ở điểm nào?
5. **Bước 5 — Vận hành & Đánh đổi (7 phút):**
   - Khi API sập thì Fallback sang đâu? Theo dõi **Drift (PSI)** và Rollout **Shadow/Canary** ra sao?

## 3. Thực hành ước tính nhanh QPS đỉnh & băng thông cho System Design bằng Python

```python
def estimate_capacity(daily_requests, peak_multiplier=3.5, avg_latency_s=1.2):
    avg_qps = daily_requests / 86_400
    peak_qps = avg_qps * peak_multiplier
    # Theo định luật Little: số request xử lý đồng thời (concurrency) = QPS * latency
    peak_concurrency = peak_qps * avg_latency_s
    return {
        "avg_qps": round(avg_qps, 2),
        "peak_qps": round(peak_qps, 2),
        "peak_concurrency": round(peak_concurrency, 1),
    }

print("100k req/ngày (RAG 1.2s):", estimate_capacity(100_000, peak_multiplier=3.5, avg_latency_s=1.2))
print("500k req/ngày (ML 0.02s):", estimate_capacity(500_000, peak_multiplier=4.0, avg_latency_s=0.02))
```

## 4. Tự kiểm tra

**08.01A.** Theo định luật Little ($\text{Concurrency} = \text{QPS} \times \text{Latency}$), nếu hệ thống có đỉnh `20 QPS` và mỗi lượt gọi LLM mất trung bình `2.5 giây`, cần chịu được tối thiểu bao nhiêu kết nối đồng thời?

**08.01B.** Trong bài AI System Design, vì sao luôn cần vẽ tách bạch **Offline/Ingestion Pipeline** và **Online Serving Pipeline**?

---

**Đáp án ngắn:**

- **08.01A:** $20 \times 2.5 = 50$ kết nối xử lý đồng thời (chưa tính biên an toàn dự phòng 1.5×–2×).
- **08.01B:** Vì hai luồng có yêu cầu phần cứng và SLA hoàn toàn khác nhau: Offline ưu tiên **thông lượng lớn (batch, chịu trễ phút/giờ)**, còn Online ưu tiên **độ trễ cực thấp (p95 tính bằng mili-giây/giây) và ổn định 24/7**.
