# Báo cáo Triển khai — Mây Research (Mini Anthropic Orchestrator–Worker · Repo 14)

## Tóm tắt
Đã chuyển đổi hoàn toàn Repo 14 sang kiến trúc **Mini Anthropic Orchestrator–Worker Deep Research**, gỡ bỏ toàn bộ logic khung kinh doanh/tài chính SaaS cố định trước đây để xử lý **mọi chủ đề nghiên cứu mở** bằng nguồn web thật + tài liệu nội bộ.

## Thành phần đã hoàn thiện
- **Effort Scaling động & HITL Plan Approval:** Lead Orchestrator tự đánh giá độ khó (`simple`/`moderate`/`complex`) để đẻ 2–5 Subagent, dừng ở `awaiting_approval` (SQLite checkpoint) cho phép người dùng chỉnh sửa/thêm/xóa Subagent trước khi chạy song song.
- **Model Routing 2 tầng & Circuit Breaker `429`:** Lead (`llama-3.3-70b-instruct-fp8-fast`) cho lập kế hoạch & tổng hợp; Worker (`llama-3.1-8b-instruct-fast`) cho các Subagent đọc & nén ngữ cảnh; lỗi hết quota `429` ngắt tức thì và tự chuyển sang Extractive Web Compressor.
- **Context Isolation & Compression:** Mỗi Subagent chạy song song trong ngữ cảnh cô lập, tự tìm web thật (`ddgs` DuckDuckGo → Bing), đọc sâu HTML qua tường lửa SSRF (`is_safe_public_url`) và nén ngữ cảnh trước khi trả về Lead Agent.
- **Dynamic Follow-up & Citation Verifier (0 AI):** Tự đẻ tối đa 1 nhánh bổ sung `SA-FOLLOWUP` nếu có lỗ hổng dữ liệu; Citation Verifier đối chiếu 100% `[S#]` + độ khớp câu–nguồn và tự sinh `T-FIX` sửa V2 nếu Grounding `< 80`.

## Kết quả kiểm thử
- Backend `pytest`: **7/7 đạt** (`test_effort_scaling`, `test_ssrf_firewall`, `test_citation_verifier`, `test_hitl_plan_approval_and_context_compression`, `test_dynamic_followup_subagent_and_citation_revision_loop`, `test_circuit_breaker_for_cloudflare_429`, `test_fastapi_endpoints_hitl_stream_and_eval`).
- Golden Eval (`may-crew eval`): **4/4 đạt** (`pass_rate=1.0`).
- Frontend: `vitest` **1/1 đạt**, `vue-tsc --noEmit && vite build` xanh sạch.
