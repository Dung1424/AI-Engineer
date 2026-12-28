# Bài 08.02 — Case Study: Thiết kế Hệ thống RAG + Agent phục vụ 100.000 lượt/ngày

## 1. Đề bài thực tế

Thiết kế hệ thống **Trợ lý Tri thức & Xử lý Yêu cầu Nội bộ** cho doanh nghiệp 10.000 nhân viên:
- **Lưu lượng:** `100.000 lượt/ngày` (đỉnh ~4–5 QPS, ~15–20 concurrent).
- **Kho tài liệu:** 50.000 tài liệu PDF/DOCX phân quyền theo 12 phòng ban (HR, Tài chính, Kỹ thuật, Sales...).
- **Yêu cầu SLA:** TTFT `< 900 ms`, **0 ca lọt tài liệu trái quyền RBAC**, thao tác tạo phiếu/hoàn tiền bắt buộc có kiểm soát và không bao giờ tạo trùng.

## 2. Kiến trúc tổng thể (Nối kiến thức Repo 01 + Repo 02 + Repo 10)

```mermaid
flowchart TB
    subgraph ING["Offline Ingestion (Worker nền)"]
        D["PDF/DOCX mới"] --> P["Parse & Chunk (giữ heading)"]
        P --> E["BGE-M3 Embed"] --> PG["PostgreSQL + pgvector (HNSW)<br/>Lưu kèm cột dept_acl + index_version"]
    end
    subgraph ONL["Online Serving (FastAPI + SSE)"]
        U["User + JWT (role/dept)"] --> G["Guardrail + Exact Cache (Redis)"]
        G -->|"Cache miss"| RT{"Router"}
        RT -->|"Hỏi tri thức"| RET["Pre-filter RBAC → Hybrid BM25 + Vector + RRF → Rerank Top-4"]
        RET --> GEN["Streaming LLM (Prefix Cache) + Citation Check"]
        RT -->|"Tác vụ ghi"| AG["LangGraph Bounded Agent (Allowlist + Idempotency + HITL)"]
    end
    PG --> RET
```

## 3. Phân tích các điểm đánh đổi (Trade-offs) ăn điểm Senior

1. **Tại sao chọn `PostgreSQL + pgvector` thay vì tách riêng Vector DB ngoài?**
   - Cần lọc **RBAC theo phòng ban (`WHERE dept_acl && user_depts`)** và cập nhật xóa/sửa tài liệu **nguyên tử (ACID)** — gộp chung 1 DB loại bỏ hoàn toàn nguy cơ xóa bên SQL mà quên xóa bên Vector DB gây lộ tài liệu mật!
2. **Tại sao dùng 2 tầng Model + Redis Cache?**
   - ~30% câu hỏi lặp lại trúng **Exact Cache** (`< 10 ms`, `$0`).
   - Phần còn lại dùng **Prefix Caching** cho System Prompt và tách riêng **Fast 8B** cho phân loại/routing, **27B–70B** cho tổng hợp có trích dẫn → cắt **~65% tổng chi phí token tháng**.
3. **Chống mất tiền & bịa đặt:**
   - Mọi câu trả lời RAG chạy qua **Abstention Gate** (điểm thấp → từ chối lịch sự) + kiểm `citation_id` thật.
   - Mọi thao tác tạo phiếu/hoàn tiền của Agent buộc qua **Idempotency-Key** + **Checkpoint duyệt tay (HITL)**.

## 4. Thực hành tính nhanh ngân sách & hiệu quả Cache cho 100k lượt/ngày bằng Python

```python
def monthly_rag_budget(daily_reqs=100_000, cache_hit_rate=0.30, price_in=0.20, price_out=0.80):
    monthly_reqs = daily_reqs * 30
    llm_calls = monthly_reqs * (1 - cache_hit_rate)
    # Trung bình 1.800 input token (System + 4 chunks) và 220 output token
    cost_in = (llm_calls * 1800 / 1_000_000) * price_in
    cost_out = (llm_calls * 220 / 1_000_000) * price_out
    return {
        "monthly_reqs": monthly_reqs,
        "llm_calls_after_cache": int(llm_calls),
        "monthly_usd": round(cost_in + cost_out, 2),
    }

print("Không cache (0%):", monthly_rag_budget(cache_hit_rate=0.0))
print("Có cache (30%)  :", monthly_rag_budget(cache_hit_rate=0.30))
```

## 5. Tự kiểm tra

**08.02A.** Trong kiến trúc RAG doanh nghiệp có phân quyền 12 phòng ban, lỗi bảo mật nghiêm trọng nhất nếu tách Vector DB riêng mà đồng bộ chậm với SQL là gì?

**08.02B.** Để đạt TTFT `< 900 ms` cho hệ thống RAG trên, 3 kỹ thuật tối ưu độ trễ nào đóng vai trò lớn nhất?

---

**Đáp án ngắn:**

- **08.02A:** Khi tài liệu vừa bị thu hồi quyền hoặc xóa bên DB nghiệp vụ nhưng chưa kịp xóa bên Vector DB, người dùng trái quyền vẫn có thể truy xuất ra nội dung mật đó.
- **08.02B:** (1) Bật **Streaming (SSE)** trả ngay token đầu tiên; (2) Dùng **Redis Exact Cache + Prefix Caching**; (3) Chạy tìm kiếm BM25 & Vector song song rồi chỉ rerank Top-10/15 ứng viên nhẹ thay vì rerank quá nhiều đoạn.
