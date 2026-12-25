# Bài 08.04 — Hoàn thành chặng và nối triển khai

## 1. Bức tranh hoàn chỉnh sau khi đi trọn 6 Chặng của lộ trình AI Engineer

Chúc mừng bạn đã đi tới bài cuối cùng của Chặng 6! Nhìn lại những gì bạn đã tự tay làm chủ xuyên suốt 6 chặng:
- **Chặng 1–2:** Nền Python, CSV/JSON/NumPy/pandas, API CRUD và trực giác Đại số tuyến tính – Xác suất – Giải tích.
- **Chặng 3–4:** Quy trình Machine Learning & Deep Learning có kiểm chứng (Split sạch, Pipeline chống leakage, Validation Checkpoint, CNN & Transfer Learning).
- **Chặng 5–6:** LLM, RAG có trích dẫn & từ chối trung thực, rồi nâng cấp lên **Tools, Workflows & Bounded Agents** có Schema, Allowlist, State Machine, Snapshot, Review theo Hash, Transaction SQLite, Idempotency và Audit Trace.

## 2. Sự thật cuối cùng phải nhớ khi bước sang Triển khai (Production / MLOps)

1. **Checkpoint KHÔNG TỰ bảo đảm `exactly-once` cho mọi tác dụng bên ngoài!**
   - Checkpoint cục bộ giúp bạn lưu bền tiến độ và tiếp tục sau khi crash (*at-least-once*).
   - Nhưng với bất kỳ hiệu ứng nào chạm ra thế giới bên ngoài (gửi email, gọi webhook, thanh toán, cập nhật ERP), khoảng trống mất ACK vẫn tồn tại — luôn phải kết hợp **Outbox + Idempotency Key ở phía nhận + Đối soát định kỳ (Reconciliation)**.
2. **Bước sang triển khai thật (Deployment & Operations) còn những nhóm việc trọng yếu nào?**

| Nhóm việc Production | Những hạng mục cốt lõi cần hoàn thiện |
| --- | --- |
| **1. Bảo mật & Phân quyền** | Xác thực OAuth2/JWT, RBAC, quản lý secrets/API key, TLS/HTTPS, giới hạn tốc độ (rate limit) |
| **2. Đóng gói & Hạ tầng** | Container hóa (Docker), CI/CD chạy test tự động, di chuyển từ SQLite cục bộ sang DB đa kết nối (PostgreSQL) + hàng đợi worker nền |
| **3. Quan sát & Cảnh báo (Observability)** | Thu thập Structured Logs, Metrics (độ trễ p95, tỷ lệ lỗi, chi phí token, drift), Distributed Tracing và cảnh báo sự cố |
| **4. Vận hành & Rollback** | Quản lý phiên bản prompt/model/index, triển khai từng phần (canary), sao lưu (backup) và kịch bản khôi phục khi sự cố |

## 3. Tự chạy checklist nghiệm thu cuối Chặng 6

Từ thư mục `06-tools-and-workflows/`, chạy trọn bộ 4 lệnh sau để tự xác minh toàn bộ chặng:

```bash
python check_exercises.py --all
python project/demo.py
python -m report_flow.agent_demo
python -m pytest project/tests -q
```

Hoặc chạy nhanh đoạn kiểm tra tổng kết các chốt chặn an toàn ngay tại đây:

```python
pillars = [
    ("Tổng đối chiếu Golden bằng Decimal = 91.45 USD", True),
    ("Model chỉ đề xuất JSON; Allowlist chặn quyền publish của Agent", True),
    ("Duyệt gắn draft_hash + expected_version (chặn 409 stale)", True),
    ("Publication + completed commit cùng 1 transaction SQLite", True),
    ("Hiểu rõ giới hạn checkpoint với external effects & các nhóm việc Production", True),
]

for idx, (desc, ok) in enumerate(pillars, start=1):
    print(f"[{'ĐẠT' if ok else 'CHƯA'}] {idx}. {desc}")
print("\nSẵn sàng kết hợp toàn bộ kiến thức vào 12 Repo AI thực chiến & triển khai Production!")
```

## 4. Tự kiểm tra

**08.04A.** Checkpoint có tự exactly-once mọi effect ngoài không?

**08.04B.** Sang triển khai còn nhóm việc gì?

---

**Đáp án ngắn:**

- **08.04A:** **Không.** Checkpoint chỉ bảo đảm lưu tiến độ cục bộ để khôi phục (*at-least-once*); với tác dụng ngoài vẫn có nguy cơ mất ACK dẫn tới gửi lại, nên phải có thêm idempotency key ở hệ thống ngoài và cơ chế đối soát.
- **08.04B:** Còn các nhóm việc chính: (1) **Bảo mật & phân quyền** (Auth/RBAC/Secrets/TLS), (2) **Đóng gói & hạ tầng** (Docker, CI/CD, PostgreSQL/worker hàng đợi), (3) **Quan sát & giám sát** (logging, metrics chi phí/độ trễ/drift, tracing, cảnh báo), và (4) **Vận hành & khôi phục** (quản lý phiên bản, backup, rollback).

[Mục lục phần](../README.md) · [Bài trước](../../08-report-project-and-api/lessons/03-api-and-recovery.md)
