# Bài 02.01 — Attention: tự tính Q, K, V

## 1. Trực giác về Query (Q), Key (K), Value (V)

Hãy tưởng tượng bạn bước vào thư viện tìm tài liệu:
- **Query (`Q`):** câu hỏi bạn đang cầm trên tay (*"Mình đang cần tìm gì?"*).
- **Key (`K`):** tiêu đề / nhãn gắn trên gáy từng cuốn sách (*"Cuốn này nói về chủ đề gì?"*).
- **Value (`V`):** nội dung thật nằm bên trong cuốn sách đó.

Cơ chế **Scaled Dot-Product Attention** thực hiện đúng 3 bước:
1. Đo độ khớp giữa `Q` và từng `K` bằng tích vô hướng rồi chia cho $\sqrt{d_k}$: $\text{score}_i = \frac{q \cdot k_i}{\sqrt{d_k}}$.
2. Biến các điểm số thành trọng số tổng bằng `1` bằng **Softmax**: $w = \text{softmax}(\text{scores})$.
3. Lấy **tổng có trọng số** của các `Value`: $\text{output} = \sum_i w_i v_i$.

![Trọng số cho hai value và ma trận causal ba vị trí](../../figures/attention-and-mask.png)

> **Kéo thử trực tiếp ở Phòng thí nghiệm LLM & RAG bên trên:** mở tab **Attention & Mask**, đặt cả hai score về `0.0` để thấy trọng số biến thành `[50%, 50%]`, rồi kéo score lên xuống để xem tổng trọng số luôn giữ đúng 100%!

## 2. Tự tính tay và hiểu giới hạn diễn giải của Attention

- **Nếu hai attention scores đều bằng `0` (`[0, 0]`):**
  $$\text{softmax}([0, 0]) = \left[\frac{e^0}{e^0 + e^0},\; \frac{e^0}{e^0 + e^0}\right] = \mathbf{[0.5,\; 0.5]}$$
  Đầu ra là trung bình cộng đều 50–50 của hai vector `Value`.
- **Cảnh báo quan trọng:** Một token có **Attention weight cao (ví dụ 0.85)** chỉ cho thấy bước tính toán hiện tại đang dồn nhiều trọng số vào vector ẩn ở vị trí đó — **NÓ KHÔNG tự xác nhận sự thật hay chứng minh câu trả lời đúng!** Model hoàn toàn có thể nhìn rất kỹ vào một đoạn văn rồi vẫn diễn giải sai hoặc cộng trừ nhầm con số.

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để tự tính trọn vẹn `Q, K, V` với hai scores bằng `0` và trường hợp lệch điểm:

```python
import numpy as np


def attention_step(q: np.ndarray, K: np.ndarray, V: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    d_k = K.shape[-1]
    scores = (K @ q) / np.sqrt(d_k)
    shifted = scores - np.max(scores)
    weights = np.exp(shifted) / np.sum(np.exp(shifted))
    output = weights @ V
    return weights, output


# Trường hợp 1: hai attention scores cùng bằng 0
K_zero = np.array([[0.0, 0.0], [0.0, 0.0]])
q = np.array([1.0, 1.0])
V = np.array([[10.0, 0.0], [0.0, 20.0]])

w_eq, out_eq = attention_step(q, K_zero, V)
print("Hai scores = [0, 0] -> weights =", w_eq, "| output =", out_eq)

# Trường hợp 2: K[0] khớp mạnh với q hơn K[1]
K_skew = np.array([[2.0, 2.0], [-1.0, 0.0]])
w_sk, out_sk = attention_step(q, K_skew, V)
print("Scores lệch         -> weights =", np.round(w_sk, 4), "| output =", np.round(out_sk, 2))
```

## 4. Tự kiểm tra

**02.01A.** Hai attention scores bằng 0 cho trọng số nào?

**02.01B.** Attention weight cao có xác nhận sự thật không?

---

**Đáp án ngắn:**

- **02.01A:** Trọng số **`[0.5, 0.5]`** (chia đều cho hai vị trí).
- **02.01B:** **Không.** Attention weight cao chỉ thể hiện mức đóng góp toán học của một vị trí vào biểu diễn trung gian tại bước đó, không chứng minh nội dung sinh ra là đúng sự thật hay được chứng cứ hỗ trợ.

[Mục lục phần](../README.md) · [Bài trước](../../01-language-model-basics/lessons/04-pretraining-fine-tuning-and-rag.md) · [Bài tiếp](../../02-transformer-and-generation/lessons/02-causal-mask-and-transformer.md)
