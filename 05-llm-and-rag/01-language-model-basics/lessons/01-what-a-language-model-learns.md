# Bài 01.01 — Language model học gì, khác ứng dụng chat thế nào

## 1. Bản chất thật của một Language Model (LLM)

Khác với hình dung phổ biến về một "bộ não lưu trữ cơ sở dữ liệu sự thật", ở tầng lõi một **Language Model** chỉ học đúng một nhiệm vụ thống kê:

> Cho chuỗi token đứng trước $(t_1, t_2, \dots, t_k)$, dự đoán **phân phối xác suất cho token tiếp theo $t_{k+1}$**!

Hệ quả cực kỳ quan trọng mà mọi kỹ sư AI phải khắc cốt ghi tâm:
- Một câu văn được sinh ra nghe **rất trôi chảy, đúng ngữ pháp, giọng điệu đầy tự tin** chỉ chứng minh chuỗi từ đó có xác suất cao theo phân bố ngôn ngữ — **HOÀN TOÀN KHÔNG chắc chắn đúng sự thật!** (Hiện tượng *ảo giác / hallucination* xuất hiện chính từ bản chất này).

## 2. Phân biệt rõ: Model Weights ≠ Ứng dụng Chat hoàn chỉnh

Một ứng dụng chat hay trợ lý AI ngoài đời (như ChatGPT, Gemini, hay Repo 02/10/11 trong kho này) **KHÔNG chỉ gồm mỗi tệp trọng số (`weights`) của LLM**, mà là cả một hệ thống nhiều lớp bọc quanh model:

```mermaid
flowchart LR
    U["Câu hỏi người dùng"] --> APP["Lớp Ứng dụng<br/>(System Prompt, Lịch sử chat, Quyền truy cập)"]
    APP --> RET["Retrieval / Tools<br/>(Tra tài liệu RAG, gọi DB đơn hàng)"]
    RET --> LLM["LLM Core (Weights)<br/>(Nhận prompt + context → sinh token tiếp theo)"]
    LLM --> GUARD["Post-check & Guardrails<br/>(Kiểm JSON schema, kiểm nguồn trích dẫn, chặn bịa)"]
    GUARD --> OUT["Phản hồi cho người dùng"]
```

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây mô phỏng một bộ sinh token theo xác suất cực nhỏ — thấy ngay vì sao câu sinh ra vẫn trôi chảy dù con số phí thẻ có thể hoàn toàn bị bịa nếu không có tài liệu gốc:

```python
import numpy as np

# Giả lập phân phối xác suất của 3 khả năng nối tiếp câu "Phí thẻ thư viện là ..."
candidates = ["50.000đ", "120.000đ", "miễn phí"]
logits = np.array([1.9, 1.4, 0.8])
probs = np.exp(logits - logits.max())
probs = probs / probs.sum()

for tok, p in zip(candidates, probs):
    print(f"Ứng viên '{tok:10s}' -> xác suất sinh = {p:.1%}")
print("\nNhận xét: '50.000đ' có xác suất cao nhất và nghe rất mượt, nhưng nếu chính sách thật là 120.000đ thì câu trả lời vẫn SAI!")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 02 (`projects/02-rag-knowledge-base`) & Repo 11 (`projects/11-voice-support-agent`):** Trong Mây Voice, nếu để LLM tự trả lời trạng thái đơn hàng từ trí nhớ (`weights`), model sẽ tự bịa ra mã đơn và giá tiền trôi chảy. Chỉ khi bọc lớp ứng dụng gọi đúng công cụ tra SQLite (`lookup_order`) + kiểm tra trạng thái hội thoại (`DialogState`), câu trả lời mới đáng tin cậy.

## 5. Tự kiểm tra

**01.01A.** Câu trôi chảy có chắc đúng sự thật không?

**01.01B.** Ứng dụng chat có chỉ gồm weights không?

---

**Đáp án ngắn:**

- **01.01A:** **Không.** Language model tối ưu độ trôi chảy theo phân phối xác suất token tiếp theo, không tự kiểm chứng sự thật nên vẫn có thể nói sai một cách rất tự tin (hallucination).
- **01.01B:** **Không.** Ứng dụng chat còn gồm tokenizer, system prompt, quản lý lịch sử/ngữ cảnh, lớp truy xuất tài liệu/công cụ (RAG/tools), kiểm tra schema/nguồn và lớp bảo vệ/log.

[Mục lục phần](../README.md) · [Bài tiếp](../../01-language-model-basics/lessons/02-tokenization-and-ids.md)
