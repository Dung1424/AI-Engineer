# Kiến trúc Mây Research — Mini Anthropic Orchestrator–Worker (Repo 14)

```mermaid
flowchart TD
  UI["Vue 3 Web Studio (5189): Dynamic Stage + HITL Plan + Auto Kanban"] --> API["FastAPI REST & SSE (8024) + ResearchService"]
  API --> PLAN["Lead Orchestrator (70B): Effort Scaling (2–5 Subagent)"]
  PLAN -->|"require_plan_approval=true"| HITL["Cổng duyệt HITL (SQLite awaiting_approval)"]
  HITL --> FANOUT["Fan-out Song song: SA-1..SA-k (Worker 8B · Context cô lập)"]
  FANOUT --> WEB["DuckDuckGo/Bing + Deep Fetch (SSRF Firewall) + Context Compression"]
  WEB --> GAP["Gap Check -> Tự đẻ tối đa 1 SA-FOLLOWUP nếu thiếu dữ liệu"]
  GAP --> SYNTH["Lead Synthesizer (70B): Tổng hợp từ các bản nén sạch"]
  SYNTH --> CITE["Citation Verifier (0 AI): Đối chiếu [S#] & Khớp từ khóa"]
  CITE -->|"REVISE -> Tự tạo T-FIX"| SYNTH
  CITE -->|"APPROVE -> Done"| DB[("SQLite RunRepository + Markdown + Golden Eval")]
```

## Model Routing 2 tầng & Circuit Breaker
- **Tầng Lead (`@cf/meta/llama-3.3-70b-instruct-fp8-fast`):** lập kế hoạch Effort Scaling, kiểm tra lỗ hổng và tổng hợp báo cáo cuối.
- **Tầng Worker (`@cf/meta/llama-3.1-8b-instruct-fast`):** chạy song song cho 2–5 Subagent đọc & nén ngữ cảnh web, giúp tiết kiệm 5–8x quota neurons.
- **Circuit Breaker `429`:** khi Cloudflare hết 10.000 neurons miễn phí/ngày, ngắt retry ngay lập tức (`max_retries=0`, `max_retry_limit=0`) và chuyển sang chế độ **Extractive Web Compression** từ nguồn web thật vừa tải.
