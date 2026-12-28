# Bài 07.04 — Xử lý Sự cố AI trên Production & Viết Runbook vận hành

## 1. Bốn sự cố Production kinh điển của hệ thống AI & Cách phản ứng trong 5 phút đầu

Khi có cảnh báo lúc 2 giờ sáng, một kỹ sư giỏi không đoán mò — họ mở **Runbook** (sổ tay kịch bản xử lý đã chuẩn bị sẵn) và thực hiện đúng thứ tự **Giảm thiểu tác động trước → Điều tra nguyên nhân sau**:

| Sự cố Production | Dấu hiệu nhận biết | Phản ứng ngay trong 5 phút đầu (Mitigation) | Điều tra gốc sau khi ổn định |
| --- | --- | --- | --- |
| **1. Cháy quota / API LLM sập (`429 / 503`)** | Tỷ lệ lỗi tăng vọt, queue tồn đọng | Kích hoạt **Fallback Provider** hoặc hạ về chế độ **Deterministic/Cached**; giảm Rate Limit tạm thời | Kiểm tra xem có user spam token, vòng lặp Agent vô hạn hay prompt mới bị phình to không |
| **2. Độ trễ `p95` tăng gấp 3×** | Khách phàn nàn treo, timeout | Kiểm tra CPU/VRAM/Queue; giảm `max_tokens` hoặc tắt tạm Reranker nặng để cứu TTFT | So sánh trace giữa các bước (Embed vs Rerank vs LLM vs DB lock) |
| **3. AI bịa đặt hoặc vi phạm chính sách hàng loạt** | Khách chụp ảnh câu trả lời sai | **Rollback ngay** về `prompt_version` / `index_version` ổn định trước đó; tăng tạm ngưỡng `Abstention` | Lấy mẫu lỗi đưa vào **Golden Dataset**, siết lại validator bằng code cứng |
| **4. Data Drift đỏ (`PSI ≥ 0.25`)** | Tỷ lệ lỗi dự báo / báo động giả tăng đều theo tuần | Gắn cảnh báo theo dõi, mở rộng hàng đợi duyệt tay (HITL) cho các ca độ tin cậy thấp | Lấy mẫu dữ liệu mới gán nhãn, huấn luyện lại model và chạy **Shadow Mode** kiểm chứng |

## 2. Cấu trúc một Post-Mortem không đổ lỗi (Blameless Post-Mortem)

Sau mỗi sự cố nghiêm trọng, hãy viết tài liệu ngắn gọn 1 trang gồm 5 mục:
1. **Tóm tắt tác động:** xảy ra mấy giờ, kéo dài bao lâu, ảnh hưởng bao nhiêu % người dùng.
2. **Dòng thời gian (Timeline):** lúc lỗi bắt đầu → lúc cảnh báo nổ → lúc rollback xong.
3. **Nguyên nhân gốc (5 Whys):** vì sao lỗi lọt qua được CI/CD và Eval Gate?
4. **Điều gì đã hoạt động tốt:** cảnh báo nổ nhanh, rollback 30 giây...
5. **Hành động ngăn tái phát:** thêm đúng ca lỗi vào Golden Eval, siết cứng giới hạn nào, ai phụ trách và hạn hoàn thành.

## 3. Thực hành bộ phân loại mức độ sự cố (Incident Severity Triage) bằng Python

```python
def triage_incident(error_rate_pct, p95_ms, pii_leak=False, psi=0.05):
    if pii_leak or error_rate_pct >= 5.0:
        return {"sev": "SEV-1", "action": "Rollback ngay lập tức & cô lập dịch vụ"}
    if error_rate_pct >= 1.5 or p95_ms >= 2500:
        return {"sev": "SEV-2", "action": "Bật Fallback Provider / giảm tải & gọi trực ca"}
    if psi >= 0.25:
        return {"sev": "SEV-3", "action": "Mở ticket Retrain + Shadow Test trong tuần"}
    return {"sev": "OK", "action": "Hệ thống bình thường trong SLO"}

print("Ca rò PII :", triage_incident(0.2, 600, pii_leak=True))
print("Ca chậm   :", triage_incident(0.8, 3100))
print("Ca Drift  :", triage_incident(0.1, 450, psi=0.31))
```

## 4. Tự kiểm tra

**07.04A.** Khi sự cố Production xảy ra (VD: tỷ lệ lỗi 5xx tăng lên 8% sau bản deploy mới), bước ưu tiên số 1 là sửa code ngay tại chỗ hay Rollback trước? Vì sao?

**07.04B.** Sau khi đã khắc phục xong một sự cố AI bịa đặt hoặc vỡ JSON, bước bắt buộc phải làm trong quy trình CI/CD là gì để lỗi không quay lại?

---

**Đáp án ngắn:**

- **07.04A:** Ưu tiên số 1 luôn là **Rollback / Giảm thiểu tác động trước** để khôi phục dịch vụ cho người dùng trong vài chục giây, sau đó mới bình tĩnh phân tích log và sửa lỗi gốc có kiểm thử đầy đủ.
- **07.04B:** Bổ sung chính đầu vào gây lỗi đó thành một **ca kiểm thử cố định (regression test) trong Golden Dataset / Unit Test** của CI Pipeline.
