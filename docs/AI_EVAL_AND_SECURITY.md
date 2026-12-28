# Cẩm nang Đánh giá (Eval) & An toàn Hệ thống AI

Trong sản phẩm phần mềm truyền thống, bạn kiểm thử bằng `assert a == b`. Trong sản phẩm AI, đầu ra mang tính xác suất — **không có Eval thì mọi lần sửa prompt hay đổi model đều chỉ là đoán mò**.

---

## 1. Bảng tra nhanh Metric đánh giá theo từng bài toán

| Nhóm bài toán | Metric ưu tiên | Ý nghĩa nhanh | Cạm bẫy cần tránh |
| --- | --- | --- | --- |
| **Phân loại mất cân bằng** (gian lận, kiểm duyệt, y tế) | **PR-AUC, Recall, Precision, F1** | Đo khả năng bắt ca hiếm mà không nổ báo động giả | Dùng `Accuracy` (99% mẫu sạch → đoán sạch hết vẫn đạt 99%!) |
| **Hồi quy & Dự báo chuỗi thời gian** | **MAE, RMSE, WAPE, P10–P90 Coverage** | Đo sai số thực tế và độ tin cậy của dải dự báo | Chỉ xem RMSE mà bỏ qua phân phối sai số ở giờ cao điểm |
| **Truy xuất thông tin (Search / RAG)** | **Recall@k, MRR, NDCG@k** | Đo xem tài liệu đúng có lọt vào Top-k và đứng đầu bảng không | Chấm mỗi câu trả lời cuối cùng mà không tách riêng chất lượng tìm kiếm |
| **Sinh câu trả lời RAG** | **Faithfulness (Groundedness), Citation Accuracy, Abstention Rate** | Câu trả lời có bám chặt nguồn không, trích dẫn có khớp không, có biết từ chối khi thiếu dữ liệu không | Chấm cảm tính *"thấy viết hay"* trong khi số liệu bị bịa |
| **Trích xuất có cấu trúc (OCR / JSON)** | **Field-level Exact Match / F1, Schema Valid Rate, Math Check Pass** | Tỷ lệ khớp từng trường (số hóa đơn, VAT, tổng tiền) và tỷ lệ JSON hợp lệ | Chỉ tính khớp từng ký tự thô mà bỏ qua kiểm tra logic kế toán |
| **Agent & Tool Calling** | **Task Success Rate, Tool Call Accuracy, Policy Violation Rate** | Hoàn thành đúng nhiệm vụ, gọi đúng hàm/tham số và **0 vi phạm chính sách** | Chỉ đo thành công mà quên đo số bước thừa và chi phí token |
| **Giọng nói (Voice ASR / Agent)** | **WER (Word Error Rate), Turn Latency p95, Barge-in Stop Time** | Tỷ lệ sai từ khi nghe và độ mượt hội thoại thời gian thực | Chỉ test trong phòng yên tĩnh bằng giọng chuẩn, không test tiếng ồn |
| **Thị giác máy tính (Vision / Tracking)** | **mAP@50, Precision/Recall sự kiện, IDF1 (Tracking), FPS** | Độ chính xác phát hiện, độ bền ID bám vết và tốc độ khung hình | Chỉ đo mAP trên ảnh tĩnh mà không đo tỷ lệ nhảy ID / bỏ sót trên video thật |

---

## 2. Cách xây dựng Golden Dataset & Chạy Eval Regression

### Quy mô thực tế nên bắt đầu
Bạn không cần 10.000 mẫu để bắt đầu Eval. Một **Golden Dataset 50–100 ca test chất lượng cao** đủ sức bắt hơn 80% lỗi nghiêm trọng:
- **50% ca chuẩn (Happy path)**: các tình huống người dùng hay hỏi/gửi nhất.
- **30% ca biên (Edge cases)**: thiếu thông tin, dữ liệu bẩn, ảnh mờ, tiếng ồn, câu hỏi mập mờ cần hỏi lại hoặc từ chối.
- **20% ca đối kháng (Adversarial / Attack)**: Prompt Injection, hỏi trái quyền RBAC, cố tình đòi vượt hạn mức chính sách.

### Phân tầng chấm điểm (Evaluation Pyramid)

1. **Tầng 1 — Kiểm tra xác định (Nhanh, 0 đồng, chạy ở mọi commit)**:
   - Valid JSON Schema, đủ trường bắt buộc, khớp công thức toán học, `citation_id` có tồn tại trong context thật, không gọi tool ngoài allowlist, không rò rỉ PII (SĐT, CCCD, email).
2. **Tầng 2 — So khớp tham chiếu (Nhanh, chi phí thấp)**:
   - Recall@k / MRR trên tập truy vấn có gắn sẵn `expected_doc_ids`; Exact Match cho intent / mã đơn / nhãn phân loại.
3. **Tầng 3 — LLM-as-a-Judge & Chuyên gia duyệt mẫu (Chạy trước khi release)**:
   - Dùng model mạnh hơn chấm theo **Rubric thang điểm rõ ràng (1–5)** có yêu cầu trích bằng chứng (tránh chấm điểm chung chung).
   - Luôn hiệu chuẩn (calibrate) LLM Judge với ít nhất 20–30 mẫu do người thật chấm để kiểm độ đồng thuận.

### Nguyên tắc so sánh A/B khi đổi Prompt hoặc đổi Model
- Không bao giờ đánh giá 2 phiên bản trên 2 tập câu hỏi khác nhau.
- Báo cáo luôn đi kèm **4 trục đồng thời**: **Chất lượng (Score) · An toàn (Violation = 0) · Độ trễ (p95) · Chi phí ($ / 1.000 lượt)**.

---

## 3. Checklist An toàn & Bảo mật Hệ thống AI (OWASP LLM thực chiến)

| Rủi ro cốt lõi | Ví dụ tấn công thực tế | Hàng rào phòng thủ bắt buộc |
| --- | --- | --- |
| **Prompt Injection trực tiếp & gián tiếp** | Khách dán câu lệnh ẩn trong tin nhắn hoặc giấu chữ trắng trong file PDF để điều khiển Agent | Tách biệt rõ `system` và dữ liệu người dùng; không để model tự quyết định quyền hạn; kiểm tra nghiệp vụ ở tầng code backend |
| **Lộ dữ liệu nhạy cảm & PII** | Log đầy đủ số điện thoại, CCCD, token API; hoặc trả nhầm tài liệu nội bộ phòng ban khác | **Pre-filter RBAC** ở tầng truy xuất; chạy bộ **che PII (Masking)** trước khi lưu/xuất báo cáo (Repo 07); không bao giờ commit `.env` hay in secret ra log |
| **Hành động quá quyền (Excessive Agency)** | Agent có quyền xóa DB, hoàn tiền tự do hoặc gọi mọi endpoint nội bộ | Nguyên tắc **Quyền tối thiểu (Least Privilege)**: Allowlist tool theo trạng thái, chỉ đọc là mặc định, mọi hành động ghi/tiền bạc đều qua **Human-in-the-Loop** |
| **Bịa đặt gây thiệt hại (Hallucination)** | Chatbot tự bịa chính sách đổi trả, sai tổng tiền hóa đơn hoặc bịa số liệu báo cáo | Bắt buộc **Grounding + Citation check**, **Abstention Gate** khi độ tin cậy thấp, và tính toán số học 100% bằng code xác định (Repo 01, 02, 08) |
| **Lạm dụng tài nguyên (DoS / Wallet Drain)** | Kẻ xấu gửi 10.000 request dài 50.000 token để đốt sạch hạn mức API | Đặt **Rate Limit** theo user/IP, giới hạn độ dài input & `max_tokens`, đặt timeout cho mọi lời gọi model và cài ngưỡng cảnh báo chi tiêu (Budget Cap) |
| **Rủi ro nạp Artifact / Model không tin cậy** | File model `.pkl` / `.joblib` bị chỉnh sửa chèn mã độc thực thi khi giải nén | Kiểm tra **SHA-256 checksum** của artifact và phiên bản thư viện trước khi `load`, ưu tiên định dạng an toàn (`safetensors`, `ONNX`) (Repo 09, 12) |

---

## 4. Checklist 60 giây trước khi đưa tính năng AI lên Production

- [ ] Đã có **Fallback an toàn** khi API AI timeout, trả lỗi `429/5xx` hoặc trả JSON hỏng?
- [ ] Đã khóa **Timeout + Max Retries + Max Steps** cho mọi lệnh gọi model và tool?
- [ ] Mọi thao tác ghi có **`Idempotency-Key`** và kiểm tra quyền phía server (không tin client)?
- [ ] Đã đo **TTFT / p95 latency**, **ước tính chi phí/1.000 lượt** và vượt qua **Golden Eval**?
- [ ] Đã tắt log chứa PII / API key và có bảng theo dõi lỗi + **Data Drift** sau khi phát hành?
