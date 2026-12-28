# Phần 07 — Hàng đợi nền, Dữ liệu Production & Phát hành an toàn

Chuyển đổi từ bản demo chạy đơn luồng sang hệ thống vận hành thực tế: tách các tác vụ AI nặng ra **Background Worker (`202 Accepted`)**, quản trị **Database & Vector Index không downtime**, phát hành model mới an toàn bằng **Shadow / Canary Rollout**, và xử lý sự cố bằng **Runbook chuẩn**.

## Các bài học trong phần này

1. [Bài 07.01 — Hàng đợi nền (Job Queues) & Pattern `202 Accepted` cho tác vụ AI nặng](lessons/01-background-workers-and-job-queues.md)
2. [Bài 07.02 — Vận hành Database & Vector DB (SQLite → PostgreSQL + pgvector) không Downtime](lessons/02-vector-db-and-database-ops.md)
3. [Bài 07.03 — Shadow Mode, Canary Rollout (5% → 25% → 100%) & Rollback an toàn](lessons/03-canary-shadow-and-blue-green.md)
4. [Bài 07.04 — Xử lý Sự cố AI trên Production & Viết Runbook vận hành](lessons/04-incident-response-and-runbooks.md)
