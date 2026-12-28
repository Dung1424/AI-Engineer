# Chặng 7 — Triển khai Production, MLOps & Thiết kế Hệ thống AI

**Bắt đầu tại [Bài 01.01 — Dockerfile đa tầng cho dịch vụ Python AI](01-packaging-and-docker/lessons/01-multistage-docker.md)** hoặc đọc nhanh [Hướng dẫn bắt đầu (START_HERE)](START_HERE.md). Đây là chặng khép kín toàn bộ hành trình AI Engineer: đưa mô hình và ứng dụng AI từ máy cá nhân lên môi trường chạy thật an toàn, tối ưu GPU/VRAM/vLLM, làm chủ LLMOps, phát hành Shadow/Canary và tự tin chinh phục vòng **AI System Design**.

Chặng gồm **8 phần, 28 bài thực chiến, 56 câu tự kiểm tra**, **16 bài lập trình CodeLab Python** và **Phòng thí nghiệm Triển khai & MLOps 5 chế độ tương tác** ngay trên App học.

## Phòng thí nghiệm Triển khai & MLOps tương tác ngay trong App học

1. **Docker & Image Size:** bật/tắt Multi-stage, `.dockerignore`, ONNX Runtime và `non-root` để xem dung lượng image & Cold Start thay đổi tức thì.
2. **CI/CD Release Gate:** thử chỉnh Lint, Unit Test, `Recall@3` và `Abstention` để xem cổng chất lượng tự động cho phép hay chặn phát hành.
3. **Workers & Chi phí:** kéo số Uvicorn workers (cảnh báo OOM!) và so sánh chi phí tháng giữa **Fast LLM** và **Frontier LLM**.
4. **SLO & Rollback:** kéo `p95`, tỷ lệ lỗi `5xx` và độ trôi `PSI` để xem ngưỡng cảnh báo Drift hay lệnh Rollback ngay lập tức.
5. **GPU VRAM & vLLM:** chọn kích thước model (`7B / 14B / 32B / 70B`), độ chính xác (`FP16 / FP8 / Q4`) và số user đồng thời để tính VRAM Weights + KV Cache, chọn GPU phù hợp và so sánh tốc độ Static Batch vs vLLM Continuous Batching!

## Thứ tự học (8 phần · 28 bài)

| Phần | Số bài | Học gì | Làm được sau phần này |
| --- | --- | --- | --- |
| [01. Đóng gói & Docker](01-packaging-and-docker/README.md) | 3 | Multi-stage Dockerfile, Secrets, Lockfile, Healthcheck & Non-root | Tạo container AI gọn nhẹ, không lộ key, sẵn sàng zero-downtime |
| [02. CI/CD & Kiểm thử](02-ci-cd-and-testing/README.md) | 3 | GitHub Actions, Test 4 tầng, Evaluation Gate, Post-deploy Smoke Test | Tự động chặn mọi bản phát hành làm tụt chất lượng hoặc gãy hợp đồng |
| [03. Serving & Scaling](03-serving-and-scaling/README.md) | 3 | FastAPI Workers, ONNX/vLLM, Concurrency limit, Cloud Deploy & Chi phí | Tránh OOM, chặn nghẽn Event Loop và kiểm soát hóa đơn LLM |
| [04. Observability & Portfolio](04-observability-and-portfolio/README.md) | 3 | Structured Logging, p95/SLO, PSI Drift, Rollback & Trình bày phỏng vấn | Vận hành hệ thống có số liệu và bảo vệ thuyết phục các dự án mũi nhọn |
| [05. GPU, Quantization & vLLM](05-gpu-inference-and-vllm/README.md) | 4 | CUDA/MPS, công thức VRAM, FP16/FP8/Q4, KV Cache/PagedAttention, ONNX Runtime | Chọn đúng GPU, tránh OOM, tối ưu throughput gấp 5–10× |
| [06. LLMOps & Guardrails](06-llmops-and-guardrails/README.md) | 4 | Model Routing, Circuit Breaker, Prompt/Exact/Semantic Cache, Prompt Registry, PII & Rate Limit | Cắt 50%–85% chi phí API và bảo vệ hệ thống trước Injection/Wallet Drain |
| [07. Hàng đợi nền & Phát hành](07-async-queues-and-production/README.md) | 4 | Job Queue `202 Accepted`, DLQ, `pgvector` Blue-Green Index, Shadow/Canary, Runbook | Tách tác vụ nặng, đổi Embedding không downtime và ứng cứu sự cố chuẩn |
| [08. AI System Design & PRR](08-ai-system-design-and-capstone/README.md) | 4 | Khung 5 bước System Design, RAG/Agent 100k req, Voice `<800ms`, Multi-Camera, PRR | Thiết kế kiến trúc AI chuẩn production & trả lời phỏng vấn Senior |

## Luồng triển khai chuẩn Production

```mermaid
flowchart LR
    C["Code + Model + Prompt + Index Version"] --> CI["CI Pipeline<br/>Lint → Unit/Contract → Golden Eval"]
    CI -->|"Đạt mọi cổng"| DK["Multi-stage Docker + GPU/ONNX<br/>(non-root · SHA bất biến)"]
    DK --> DEP["Shadow → Canary 5% → 100%<br/>(/health/ready + Smoke Test)"]
    DEP --> OBS["LLMOps & Observability<br/>Cache · Router · p95 · Cost · PSI Drift"]
    OBS -->|"Vượt ngưỡng SLO"| RB["Auto Rollback 30s + Runbook"]
```

[Bắt đầu nhanh](START_HERE.md) · [Bản đồ kiến trúc](ARCHITECTURE_MAP.md) · [Bài luyện tập](WORKBOOK.md) · [Đáp án](WORKBOOK_ANSWERS.md) · [Từ vựng chặng](GLOSSARY.md) · [Tiến độ](PROGRESS.md)
