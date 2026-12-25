# Bài 02.04 — Sinh token, sampling và bộ nhớ

## 1. Sinh văn bản (Autoregressive Decoding) và vai trò của Temperature `T`

Khi suy luận, LLM sinh **từng token một**: nối token vừa chọn vào cuối prompt rồi lại chạy forward cho bước tiếp theo cho đến khi gặp token dừng (`EOS`) hoặc chạm `max_new_tokens`.

Trước khi chạy Softmax chọn token, ta chia vector logits $z$ cho **Temperature $T > 0$**:

$$z' = \frac{z}{T}, \qquad p = \text{softmax}\!\left(\frac{z}{T}\right)$$

Ví dụ: với `logits = [2, 1, 0]` và **`T = 2`**:

$$z' = \left[\frac{2}{2},\; \frac{1}{2},\; \frac{0}{2}\right] = \mathbf{[1.0,\; 0.5,\; 0.0]}$$

- **Khi $T > 1$ (như `T = 2`):** Khoảng cách giữa các logits bị nén lại → phân phối xác suất **phẳng hơn** (các token kém tự tin hơn có nhiều cơ hội được chọn hơn → đa dạng hơn nhưng dễ lạc đề/bịa hơn).
- **Khi $T \to 0$ (hoặc Greedy `argmax`):** Token có logit cao nhất chiếm gần 100% xác suất → câu trả lời ổn định, lặp lại được (rất hợp cho **RAG trích xuất thông tin & JSON có cấu trúc**!).

> **Kéo thử trực tiếp ở Phòng thí nghiệm LLM & RAG bên trên:** mở tab **Token & Sampling T**, bấm nút **`T = 2.0 (phẳng hơn)`** rồi so sánh với **`T = 0.3 (tập trung)`** và đổi **`Top-k`** để thấy thanh xác suất thay đổi ngay lập tức!

## 2. Ảo tưởng về RAM: Tệp trọng số `2 GB` ≠ Tổng RAM cần để chạy!

Rất nhiều người thấy tệp model quantized (như GGUF) nặng **`2 GB`** trên ổ cứng nên tưởng máy còn trống đúng `2 GB RAM` là chạy ngon lành.

**Thực tế tổng RAM/VRAM khi chạy LLM gồm tối thiểu 4 phần cộng lại:**
1. **Trọng số mô hình (`weights`):** ~`2 GB`.
2. **KV-Cache (bộ nhớ đệm Key & Value của mọi token trong context):** phình to tỷ lệ thuận với độ dài prompt (`context_length`) và số request đồng thời!
3. **Activation & Scratchpad trung gian** trong lúc nhân ma trận.
4. **Overhead của runtime** (Ollama / llama.cpp / PyTorch / hệ điều hành).

Do đó `2 GB weights` **KHÔNG phải** tổng RAM bảo đảm của model — thực tế thường cần gấp **1.5× đến 3×** trở lên tùy độ dài context và concurrency.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để kiểm chứng chính xác phép chia `T = 2` trên `logits = [2, 1, 0]` và so sánh phân phối xác suất tại `T = 0.5, 1.0, 2.0`:

```python
import numpy as np


def softmax_with_temp(logits: np.ndarray, temp: float) -> tuple[np.ndarray, np.ndarray]:
    scaled = logits / temp
    shifted = scaled - np.max(scaled)
    probs = np.exp(shifted) / np.sum(np.exp(shifted))
    return scaled, probs


logits = np.array([2.0, 1.0, 0.0])
for temp in [0.5, 1.0, 2.0]:
    scaled, probs = softmax_with_temp(logits, temp)
    print(f"T={temp:.1f} -> logits/T = {np.round(scaled, 2)} -> probs = {np.round(probs, 4)}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 10 (`projects/10-ops-copilot-agent`) & Repo 11 (`projects/11-voice-support-agent`):** Khi gọi LLM sinh JSON gọi công cụ hoặc trả lời theo chính sách, ta luôn đặt **`temperature` thấp (`0.0 – 0.2`)** để giảm tối đa độ ngẫu nhiên và đảm bảo định dạng đầu ra ổn định.

## 5. Tự kiểm tra

**02.04A.** T=2 biến logits [2,1,0] thế nào?

**02.04B.** Hai GB weights có phải tổng RAM bảo đảm của model không?

---

**Đáp án ngắn:**

- **02.04A:** Chia cho `2` biến `[2, 1, 0]` thành **`[1.0, 0.5, 0.0]`**, làm phân phối Softmax sau đó phẳng hơn (ít tập trung vào đỉnh hơn so với `T = 1`).
- **02.04B:** **Không.** Ngoài bộ nhớ chứa trọng số, chạy model còn cần RAM/VRAM cho **KV-cache** (tăng theo độ dài context và số phiên song song), activation trung gian và overhead của runtime.

[Mục lục phần](../README.md) · [Bài trước](../../02-transformer-and-generation/lessons/03-next-token-training.md) · [Bài tiếp](../../03-model-calls-and-prompts/lessons/01-provider-and-http-contract.md)
