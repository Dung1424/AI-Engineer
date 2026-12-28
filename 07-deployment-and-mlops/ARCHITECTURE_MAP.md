# Bản đồ Kiến trúc Chặng 7 — Toàn cảnh Vòng đời Sản phẩm AI Production

```mermaid
flowchart TB
    subgraph DEV["1. Phát triển & Kiểm chứng (Phần 01 · 02 · 06)"]
        CODE["Code + Prompt Registry + Lockfile"] --> CI["CI/CD 4 Tầng<br/>Lint → Unit/Contract → Golden Eval Gate"]
        CI --> IMG["Multi-stage Docker Image<br/>(Non-root · SHA Tag · Không chứa Secret)"]
    end

    subgraph SERVE["2. Tối ưu Suy luận & Điều phối (Phần 03 · 05 · 06 · 07)"]
        REQ["User Request"] --> GUARD["Input Guardrail<br/>(Rate Limit RPM/TPM · Che PII · Injection Gate)"]
        GUARD --> CACHE["Exact / Semantic Cache<br/>(Redis / SQLite)"]
        CACHE -->|"Miss"| ROUTE{"Model Router + Circuit Breaker"}
        ROUTE -->|"0 AI / ML nhẹ"| DET["Code xác định / ONNX / scikit-learn"]
        ROUTE -->|"LLM / RAG"| VLLM["vLLM (PagedAttention + Prefix Cache)<br/>hoặc Cloud API + Fallback"]
        ROUTE -->|"Tác vụ nặng"| QUEUE["Job Queue (202 Accepted) → Subprocess Worker<br/>(OCR · Whisper · YOLO · ML Train)"]
    end

    subgraph DATA["3. Dữ liệu & Tri thức (Phần 07)"]
        PG["PostgreSQL + pgvector (HNSW)<br/>Blue-Green Index Alias (0 Downtime)"]
        VLLM <--> PG
        QUEUE --> PG
    end

    subgraph OPS["4. Phát hành, Quan sát & Ứng cứu (Phần 04 · 07 · 08)"]
        IMG --> REL["Shadow Mode → Canary 5% → 25% → 100%"]
        REL --> MON["Observability<br/>TTFT · p95 · 5xx · Token Cost · PSI Drift"]
        MON -->|"Vượt SLO"| RB["Auto Rollback + Runbook + Post-Mortem"]
    end
```

## Liên kết nhanh 8 phần với 12 Repo thực tế

- **Đóng gói & Subprocess Worker (Phần 01, 07):** áp dụng trực tiếp cho Repo 03 (OCR), Repo 04 (Vision Moderation), Repo 07 (Call QA), Repo 09 (ML Train), Repo 12 (Video Vision).
- **GPU / Quantization / ONNX Runtime (Phần 05):** giải thích trực tiếp cơ chế chạy Apple MPS + ONNX CPU ở Repo 11 (`Silero VAD`) và Repo 12 (`YOLO11s + YuNet/HSEmotion`).
- **LLMOps, Cache, Routing & Guardrails (Phần 06):** liên kết trực tiếp với Repo 01 (0–1 Intent Call), Repo 02 (RBAC + Citation), Repo 07 (PII Mask), Repo 08 (SQLite Batch Cache), Repo 10 (HITL + Injection Gate).
- **System Design & PRR (Phần 08):** tổng kết kiến trúc cấp production cho toàn bộ 12 Repo để đưa vào CV và trả lời phỏng vấn.
