# Mây Research — Mini Anthropic Orchestrator–Worker Deep Research (Repo 14)

Hệ thống **Multi-Agent Deep Research** xây theo kiến trúc **Orchestrator–Worker** của Anthropic (chạy trên **CrewAI**, **FastAPI SSE** `:8024`, **Vue 3** `:5189` và **Cloudflare Workers AI** với **Model Routing 2 tầng 70B + 8B**).

## Điểm cốt lõi kiến trúc

1. **Effort Scaling động (Lead Orchestrator · 70B):** nhận **mọi câu hỏi mở** (công nghệ, thị trường, so sánh, pháp lý…), tự đánh giá độ khó (`simple` / `moderate` / `complex`) để đẻ động **2–5 Subagent** không trùng lặp góc nhìn.
2. **Duyệt kế hoạch trước khi chạy (Human-in-the-Loop Plan Approval):** tạm dừng ở `awaiting_approval` (lưu checkpoint SQLite) để bạn sửa/thêm/xóa Subagent và từ khóa tìm kiếm trước khi thả chạy song song.
3. **Subagent chạy song song cô lập + Nén ngữ cảnh (Worker · 8B):** mỗi Subagent chạy trong cửa sổ ngữ cảnh riêng (`Search Web DuckDuckGo/Bing` → `Đọc sâu trang qua tường lửa SSRF` → `Context Compression`) để giảm 70–90% nhiễu HTML trước khi gửi về Lead Agent.
4. **Gap Check & Dynamic Follow-up (tối đa +1 vòng):** Lead Orchestrator kiểm tra lỗ hổng sau vòng Fan-out và tự đẻ thêm `SA-FOLLOWUP` nếu có nhánh thiếu bằng chứng.
5. **Citation Verifier độc lập (0 AI):** đối chiếu 100% mã `[S#]` và độ khớp từ khóa câu–nguồn; nếu phát hiện trích dẫn ảo `[S99]` hoặc nhận định thiếu nguồn, tự mở Task `T-FIX` sửa V2 đạt `APPROVE`.

## Chạy nhanh

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/14-multi-agent-research
python3 scripts/dev.py
```

- **Web Studio:** http://127.0.0.1:5189/
- **API & Swagger:** http://127.0.0.1:8024/docs

## Kiểm thử & Golden Eval

```bash
backend/.venv/bin/pytest backend/tests -v
backend/.venv/bin/may-crew eval
npm --prefix frontend test && npm --prefix frontend run build
```
