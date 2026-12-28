# Bài 08.04 — Production Readiness Review (PRR) cho toàn bộ 12 Repo & Portfolio

## 1. Production Readiness Review (PRR) là gì?

Trước khi một dịch vụ AI được phép nhận lưu lượng khách hàng thật tại các công ty công nghệ, đội kỹ thuật phải đi qua bảng chấm điểm **Production Readiness Review (PRR)** trên 5 trụ cột. Bạn hãy dùng chính bảng này để tự đánh giá 12 repo của mình và dùng làm khung trả lời phỏng vấn!

| Trụ cột PRR | Tiêu chí bắt buộc phải trả lời được | Liên hệ trực tiếp trong 12 Repo |
| --- | --- | --- |
| **1. Độ chính xác & Eval** | Có Golden Dataset, tách riêng điểm Retrieval vs Generation, kiểm chứng số học bằng code | Repo 02 (Recall/Citation), Repo 03 (Kiểm VAT), Repo 08 (`Go big.Rat`), Repo 09 (Backtest 4 model) |
| **2. Độ tin cậy & Hiệu năng** | Tách tác vụ nặng sang worker `202`, có Timeout/Retry/Fallback, giới hạn RAM/VRAM | Repo 04 (Sync 202 + Worker), Repo 05 (Warm Worker), Repo 11 (WebRTC + Offline fallback), Repo 12 (Job nền + Stride) |
| **3. Bảo mật & Kiểm soát** | RBAC Pre-filter, che PII, Allowlist Tool, Idempotency-Key, Optimistic Lock `409`, SHA-256 artifact | Repo 02 (RBAC), Repo 07 (PII Mask), Repo 09 (SHA-256), Repo 10 (HITL + Idempotency + 409) |
| **4. Quan sát & Vận hành** | Structured Log có `request_id`, đo `p95` / lỗi `5xx` / chi phí token, theo dõi Data Drift `PSI`, có Runbook | Repo 09 (PSI Drift), Chặng 7 (Observability, Canary & Runbook) |
| **5. Tái lập & Đóng gói** | Lockfile cố định, Multi-stage Dockerfile non-root, `.env.example` không lộ key, CI chạy tự động | Toàn bộ 12 repo + Chặng 7 (Docker & CI/CD) |

## 2. Cách chọn 3–4 dự án mũi nhọn đưa lên CV & bảo vệ khi phỏng vấn

Thay vì liệt kê mờ nhạt cả 12 repo với 1 dòng mô tả, hãy chọn **3–4 dự án mũi nhọn đại diện đủ 4 năng lực cốt lõi** của một AI Engineer toàn diện:
1. **RAG & Knowledge Systems:** `02-document-rag` (*Hybrid BM25+Vector+RRF, RBAC Pre-filter, Citation Grounding, Abstention*).
2. **Agentic Workflow an toàn:** `10-task-agent` (*LangGraph + 8 Tools Allowlist, Prompt Injection Gate, HITL Checkpoint, Idempotency + 409*).
3. **Real-time Multimodal (Voice / Vision):** `11-voice-agent` (*LiveKit WebRTC, Silero VAD Barge-in, Zero-Regex NLU, Streaming TTS*) **hoặc** `12-video-analytics` (*YOLO11s/Pose + ByteTrack + Face ONNX + 5 luật ROI/Speed/Fall*).
4. **Classical ML / Data Ops:** `09-prediction-anomaly` (*Đua 4 model, P10–P90, Dual Anomaly, PSI Drift, SHA-256*) **hoặc** `08-csv-reporting` (*Go `big.Rat` khóa số + AI Narrator*).

## 3. Thực hành chấm điểm Production Readiness (PRR Score) tự động bằng Python

```python
def evaluate_prr(checks):
    must_haves = ["no_secret_in_git", "timeout_and_fallback", "eval_baseline", "auth_or_guardrail"]
    blockers = [k for k in must_haves if not checks.get(k, False)]
    score = round((sum(1 for v in checks.values() if v) / len(checks)) * 100)
    return {
        "score_pct": score,
        "ready_for_prod": len(blockers) == 0 and score >= 80,
        "blockers": blockers,
    }

my_service = {
    "no_secret_in_git": True,
    "timeout_and_fallback": True,
    "eval_baseline": True,
    "auth_or_guardrail": True,
    "structured_logging": True,
    "canary_rollback_plan": False,
}
print("Kết quả PRR:", evaluate_prr(my_service))
```

## 4. Tự kiểm tra

**08.04A.** Vì sao một dịch vụ đạt `85%` tổng tiêu chí PRR nhưng lại thiếu `timeout_and_fallback` hoặc lộ secret trong git vẫn bị đánh trượt `ready_for_prod = False`?

**08.04B.** Khi trình bày 1 dự án AI trước hội đồng phỏng vấn kỹ thuật, 3 con số/dẫn chứng thực tế nào thuyết phục nhất thay vì chỉ nói *"em dùng model X"*?

---

**Đáp án ngắn:**

- **08.04A:** Vì bảo mật secret, timeout/fallback, đánh giá nền và kiểm soát quyền là các **tiêu chí chặn cứng (hard blockers)** — thiếu 1 trong số đó có thể gây sự cố nghiêm trọng ngay khi có lưu lượng thật.
- **08.04B:** (1) **Chỉ số chất lượng trước & sau tối ưu** (VD: Recall@k tăng từ 0.72 → 0.91 nhờ Hybrid RRF); (2) **Độ trễ & Chi phí thực đo** (p95, TTFT, số tiền/1.000 lượt); (3) **Một sự cố thật đã gặp và cách xử lý triệt để bằng kiến trúc** (VD: chống tạo trùng bằng Idempotency hoặc giảm báo động giả ROI bằng Dwell Time).
