# Bài 04.03 — Đóng gói Portfolio & Cách trình bày dự án AI khi phỏng vấn

## 1. Điều gì khiến một Portfolio AI Engineer nổi bật hơn 95% ứng viên khác?

Nhà tuyển dụng đã quá chán những repo chỉ có 1 file notebook gọi OpenAI API không có đánh giá, không có kiểm thử, không rõ giới hạn. Với **12 Repo AI** trong kho này, bạn đã có sẵn tài sản kỹ thuật cực mạnh — bí quyết là **chọn đúng 3–4 dự án mũi nhọn đại diện 4 năng lực** và trình bày theo đúng ngôn ngữ kỹ sư:

| Gợi ý 4 dự án mũi nhọn | Năng lực bạn chứng minh được | Điểm ăn tiền khi phỏng vấn |
| --- | --- | --- |
| **Repo 02 (`02-document-rag`)** | LLM & RAG chuẩn sản xuất | Giải thích được Hybrid Search + Rerank, **Recall@k vs Abstention**, câu gần miền & kiểm chứng Citation ID |
| **Repo 09 (`09-prediction-anomaly`)** | Classical ML, Drift & AIOps | Nói rõ Pipeline chống leakage, PSI Data Drift, so baseline & tách ngưỡng theo chi phí FP/FN |
| **Repo 10 / 11 (`10-task-agent`, `11-voice-agent`)** | Agents, Workflows & Voice AI | Trình bày được Allowlist, Human-in-the-loop, Idempotency/Transaction, LiveKit WebRTC & Silero VAD Barge-in |
| **Repo 12 (`12-video-analytics`)** | Deep Learning & Edge Computer Vision | Nói được YOLO11s-Pose (ngã), Homography (km/h), YuNet/HSEmotion ONNX tight-crop & WebSocket Live Webcam |

## 2. Công thức 5 phút trả lời phỏng vấn cho MỌI dự án (STAR + Engineering Trade-offs)

1. **Bài toán & Giới hạn phạm vi (Contract):** Hệ thống giải quyết việc gì và **cố ý không làm gì**?
2. **Kiến trúc & Luồng dữ liệu:** Vẽ nhanh 4–5 khối chính (Offline vs Online, tách lớp Router/Service/Repository/Model).
3. **Bằng chứng đánh giá (Evaluation):** Baseline là gì, bạn đo bằng metric nào, **lỗi nào từng gặp khi soi mẫu thật** và đã sửa ra sao? (Ví dụ: sửa `pad_ratio` crop mặt từ rộng sang `0.04` ở Repo 12, hay sửa DialogState ở Repo 11!).
4. **Đánh đổi & Bảo mật (Trade-offs):** Tại sao chọn ONNX thay PyTorch, Fast LLM thay Frontier, hoặc khóa quyền publish khỏi Agent?
5. **Nếu tăng tải gấp 10× sẽ nâng cấp gì tiếp?** (Postgres, Redis cache có ACL, vLLM, Docker + CI Eval Gate, Monitoring p95/PSI).

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây chấm điểm mức độ sẵn sàng mang đi phỏng vấn cho một Repo trong Portfolio của bạn:

```python
portfolio_repo_checklist = {
    "README rõ kiến trúc & lệnh chạy 1 chạm": True,
    "Có số liệu đánh giá so với Baseline & giới hạn đã biết": True,
    "Có bộ test tự động (pytest/vitest) chạy không cần API key": True,
    "Có ít nhất 1 câu chuyện debug thật (lỗi → bằng chứng → cách sửa)": True,
    "Không lộ secrets / .env và có phương án scale/deploy": True,
}

score = sum(portfolio_repo_checklist.values())
for item, ok in portfolio_repo_checklist.items():
    print(f"[{'ĐẠT' if ok else 'CẦN BỔ SUNG'}] {item}")
print(f"\nĐiểm sẵn sàng Portfolio: {score}/{len(portfolio_repo_checklist)} — Sẵn sàng tự tin phỏng vấn AI Engineer!")
```

## 4. Tự kiểm tra

**04.03A.** Khi trình bày một dự án AI trong buổi phỏng vấn, vì sao kể về **một lỗi thật từng gặp và cách phân tích sửa lỗi** lại ghi điểm rất mạnh?

**04.03B.** Có nên đưa cả 12 repo ngang hàng nhau mà không có đánh giá/test vào CV thay vì chọn 3–4 dự án mũi nhọn nắm sâu từng dòng code không?

---

**Đáp án ngắn:**

- **04.03A:** Vì nó chứng minh bạn thực sự tự tay xây dựng, biết đo lường, đọc dữ liệu lỗi và tư duy kỹ thuật dựa trên bằng chứng — khác hẳn việc chỉ chạy lại một tutorial mẫu.
- **04.03B:** **Không.** Chọn 3–4 dự án đại diện các mảng chính (RAG, ML/Drift, Agent/Voice, Computer Vision) mà bạn giải thích trôi chảy kiến trúc, trade-offs, test và kết quả đo sẽ thuyết phục hơn nhiều so với liệt kê dày đặc nhưng không nắm sâu.

[Mục lục phần](../README.md) · [Bài trước](../../04-observability-and-portfolio/lessons/02-drift-versioning-and-rollback.md)
