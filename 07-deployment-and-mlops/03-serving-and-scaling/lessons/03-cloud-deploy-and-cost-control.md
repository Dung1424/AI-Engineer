# Bài 03.03 — Chọn hạ tầng Cloud (Cloud Run, VPS + Nginx/HTTPS) & Quản trị Chi phí

## 1. Bản đồ chọn hạ tầng thực dụng cho dự án AI cá nhân & doanh nghiệp nhỏ

| Phương án | Hợp nhất cho bài toán nào? | Điểm mạnh | Điểm cần lưu ý |
| --- | --- | --- | --- |
| **Cloud Run / Fly.io (Serverless Container)** | API FastAPI gọi Cloud LLM (RAG, Chatbot, Agent), model ONNX nhẹ | Tự scale từ 0, HTTPS sẵn, trả tiền theo giây dùng thật | Tránh lưu dữ liệu quan trọng bằng SQLite cục bộ (mất khi container tắt → dùng Postgres/Cloud SQL!) |
| **VPS (Linux + Docker Compose + Nginx/Caddy HTTPS)** | Dự án có **SQLite / LiveKit WebRTC / Worker nền / Stateful** | Chi phí cố định dễ đoán (5–20 USD/tháng), kiểm soát toàn diện | Phải tự lo sao lưu DB định kỳ, tường lửa (UFW) và cập nhật bảo mật |
| **GPU Cloud (Cloud Run GPU / RunPod / Modal)** | Tự host vLLM, Whisper lớn, YOLO tốc độ cao nhiều camera | Chỉ bật GPU khi cần, không phải mua phần cứng đắt | Nhớ đặt cảnh báo ngân sách (Billing Alert) và auto-scale-to-zero khi nhàn rỗi |

## 2. Bốn đòn bẩy giảm 70–90% hóa đơn AI ngay trong code

1. **Model Routing:** Đẩy 80% câu hỏi đơn giản sang **Fast LLM** (Flash / Mini), chỉ gọi **Frontier / Reasoning LLM** cho ca khó.
2. **Prompt Caching & Semantic Cache (kèm ACL + `index_fingerprint`):** Tránh trả tiền lặp lại cho cùng đoạn System Prompt + tài liệu mẫu.
3. **Đặt trần `max_output_tokens` + `max_tool_calls`:** Chặn triệt để lỗi vòng lặp Agent đốt sạch hạn mức chỉ trong 1 đêm!
4. **Rate Limiting theo người dùng / IP + Billing Alert cứng:** Đặt ngưỡng cảnh báo chi tiêu 50%, 80%, 100% ngay từ ngày đầu bật thẻ.

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây so sánh hóa đơn tháng giữa 100% Frontier LLM vs chiến lược **Model Routing (80% Fast + 20% Frontier)**:

```python
monthly_reqs = 150_000
in_tok, out_tok = 1200, 250


def cost_usd(reqs: float, p_in: float, p_out: float) -> float:
    return (reqs * in_tok / 1_000_000) * p_in + (reqs * out_tok / 1_000_000) * p_out


all_frontier = cost_usd(monthly_reqs, 3.0, 15.0)
routed = cost_usd(monthly_reqs * 0.80, 0.15, 0.60) + cost_usd(monthly_reqs * 0.20, 3.0, 15.0)

print(f"100% Frontier LLM:           {all_frontier:7.2f} USD/tháng")
print(f"Routing 80% Fast + 20% Pro:  {routed:7.2f} USD/tháng")
print(f"Tiết kiệm chi phí:           {(1 - routed / all_frontier):.1%}")
```

## 4. Tự kiểm tra

**03.03A.** Vì sao không nên lưu dữ liệu nghiệp vụ dài hạn bằng tệp SQLite nằm ngay bên trong ổ đĩa tạm của container Serverless (như Cloud Run)?

**03.03B.** Nêu hai biện pháp trong code giúp ngăn một sự cố vòng lặp Agent đốt hết hóa đơn API qua đêm.

---

**Đáp án ngắn:**

- **03.03A:** Vì hệ thống tệp của container Serverless là tạm thời (*ephemeral*) — khi container khởi động lại, scale xuống 0 hoặc mở nhiều instance song song, dữ liệu SQLite cục bộ sẽ bị mất hoặc không đồng bộ; cần dùng cơ sở dữ liệu quản lý riêng (như PostgreSQL).
- **03.03B:** Đặt trần cứng ngân sách vòng lặp (`max_turns`, `max_tool_calls`, `max_output_tokens`, `deadline_s`), áp dụng Rate Limiting theo người dùng/IP và cài đặt cảnh báo/giới hạn chi tiêu (Billing Alert / Budget Cap) ở phía nhà cung cấp.

[Mục lục phần](../README.md) · [Bài trước](../../03-serving-and-scaling/lessons/02-serving-models-and-resource-limits.md) · [Bài tiếp](../../04-observability-and-portfolio/lessons/01-logging-metrics-and-alerts.md)
