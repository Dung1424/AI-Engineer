# Chặng 7 — Triển khai Production, MLOps & Portfolio AI Engineer

**Bắt đầu tại [Bài 01.01 — Dockerfile đa tầng cho dịch vụ Python AI](01-packaging-and-docker/lessons/01-multistage-docker.md).** Đây là chặng khép kín toàn bộ hành trình AI Engineer: đưa mô hình và ứng dụng AI từ máy cá nhân lên môi trường chạy thật an toàn, đo lường được chi phí/độ trễ và đóng gói thành **Portfolio thuyết phục khi phỏng vấn**.

Chặng gồm **4 phần, 12 bài thực chiến, 24 câu tự kiểm tra** và **Phòng thí nghiệm Triển khai & MLOps 4 chế độ tương tác** ngay trên App học.

## Phòng thí nghiệm Triển khai & MLOps tương tác ngay trong App học

1. **Docker & Image Size:** bật/tắt Multi-stage, `.dockerignore`, ONNX Runtime và `non-root` để xem dung lượng image & tốc độ Cold Start thay đổi tức thì.
2. **CI/CD Release Gate:** thử chỉnh kết quả Lint, Unit Test, `Recall@3` và `Abstention` để xem cổng chất lượng tự động cho phép hay chặn phát hành.
3. **Workers & Chi phí:** kéo số Uvicorn workers (cảnh báo OOM!) và so sánh chi phí tháng giữa **Fast LLM** và **Frontier LLM**.
4. **SLO & Rollback:** kéo `p95`, tỷ lệ lỗi `5xx` và độ trôi `PSI` để xem ngưỡng kích hoạt cảnh báo Drift hay lệnh Rollback ngay lập tức.

## Thứ tự học

| Phần | Học gì | Làm được sau phần này |
| --- | --- | --- |
| [01. Đóng gói & Docker](01-packaging-and-docker/README.md) | Multi-stage Dockerfile, Secrets, Lockfile, Healthcheck & Non-root | Tạo container AI gọn nhẹ, không lộ key, sẵn sàng zero-downtime |
| [02. CI/CD & Kiểm thử](02-ci-cd-and-testing/README.md) | GitHub Actions, Test 4 tầng, Evaluation Gate, Post-deploy Smoke Test | Tự động chặn mọi bản phát hành làm tụt chất lượng hoặc gãy hợp đồng |
| [03. Serving & Scaling](03-serving-and-scaling/README.md) | FastAPI Workers, ONNX/vLLM, Concurrency limit, Cloud Run/VPS & Chi phí | Tránh OOM, chặn nghẽn Event Loop và giảm 70–90% hóa đơn LLM |
| [04. Observability & Portfolio](04-observability-and-portfolio/README.md) | Structured Logging, p95/SLO, PSI Drift, Rollback & Trình bày phỏng vấn | Vận hành hệ thống không hoảng loạn và bảo vệ thuyết phục 3–4 dự án mũi nhọn |

## Luồng triển khai chuẩn Production

```mermaid
flowchart LR
    C["Code + Model + Prompt + Index Version"] --> CI["CI Pipeline<br/>Lint → Unit/Contract → Eval Gate"]
    CI -->|"Đạt mọi cổng"| DK["Multi-stage Docker Image<br/>(non-root · tag SHA bất biến)"]
    DK --> DEP["Canary / Blue-Green Deploy<br/>(/health/ready + Smoke Test)"]
    DEP --> OBS["Observability<br/>p95 · 5xx · Token Cost · PSI Drift"]
    OBS -->|"Vượt ngưỡng SLO"| RB["Rollback 30 giây về Revision cũ"]
```

[Từ vựng chặng](GLOSSARY.md) · [Tiến độ](PROGRESS.md)
