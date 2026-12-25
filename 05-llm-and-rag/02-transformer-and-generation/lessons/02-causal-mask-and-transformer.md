# Bài 02.02 — Causal mask và Transformer block

## 1. Tại sao cần Causal Mask (Mặt nạ nhân quả)?

Khi huấn luyện LLM dự đoán token tiếp theo trên toàn bộ chuỗi cùng một lúc (ví dụ 3 token: vị trí `1`, `2`, `3`), nếu vị trí `2` được phép "liếc trộm" sang vị trí `3` (tương lai) thì bài toán đoán từ tiếp theo trở thành trò chép đáp án vô nghĩa!

**Causal Mask** đặt điểm attention của mọi vị trí tương lai ($j > i$) thành $-\infty$ trước khi chạy Softmax (vì $e^{-\infty} = 0$):

| Vị trí hiện tại | Được phép nhìn thấy các vị trí nào? | Bị che đi (`-∞`) |
| --- | --- | --- |
| Vị trí thứ 1 (index `0`) | `{1}` (chỉ chính nó) | `{2, 3}` |
| **Vị trí thứ 2 (index `1`)** | **`{1, 2}` (vị trí thứ nhất và chính nó)** | **`{3}`** |
| Vị trí thứ 3 (index `2`) | `{1, 2, 3}` (toàn bộ quá khứ và hiện tại) | Không có |

> **Bật tắt thử ngay ở Phòng thí nghiệm LLM & RAG bên trên:** mở tab **Attention & Mask**, tích bật/tắt ô **Causal Mask** để nhìn ma trận 3×3 đổi màu đỏ `-∞ (ẩn)` ở nửa tam giác trên!

## 2. Multi-Head Attention và cấu trúc 1 Transformer Block

Thay vì chỉ dùng 1 bộ `(Q, K, V)` lớn để nhìn ngữ cảnh theo một góc độ duy nhất, Transformer chia vector `d_model` đều ra nhiều **head** chạy song song (ví dụ 1 head bám chủ ngữ, 1 head bám con số, 1 head bám dấu ngoặc):

$$d_{\text{head}} = \frac{d_{\text{model}}}{n_{\text{heads}}}$$

Ví dụ: `d_model = 32` chiều chia đều cho **4 head** → mỗi head có $32 / 4 = \mathbf{8}$ chiều!

Một **Transformer Block** chuẩn (kiểu Pre-Norm phổ biến ở GPT/Llama/Qwen) gồm đúng 2 tiểu khối có đường nối tắt (**Residual Connection** `+ x` giúp gradient đi sâu qua hàng chục lớp mà không bị triệt tiêu):

```mermaid
flowchart LR
    X["Đầu vào x"] --> LN1["LayerNorm / RMSNorm"]
    LN1 --> MHA["Causal Multi-Head Attention"]
    MHA --> ADD1(("+ x"))
    ADD1 --> LN2["LayerNorm / RMSNorm"]
    LN2 --> FFN["MLP / Feed-Forward"]
    FFN --> ADD2(("+"))
    ADD2 --> OUT["Đầu ra Block"]
```

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để dựng ma trận Causal Mask 3×3 và kiểm tra chia chiều Multi-Head Attention:

```python
import numpy as np

seq_len = 3
# Tam giác dưới (tril) = 1 là được nhìn; tam giác trên = 0 là bị che (-inf)
allowed = np.tril(np.ones((seq_len, seq_len), dtype=int))
print("Ma trận Causal 3×3 (1=được nhìn, 0=ẩn):\n", allowed)
print("Vị trí thứ hai (hàng index 1) nhìn được các vị trí (1-based):", [j + 1 for j, v in enumerate(allowed[1]) if v == 1])

d_model, n_heads = 32, 4
assert d_model % n_heads == 0, "d_model phải chia hết cho n_heads!"
print(f"\nMulti-Head: d_model={d_model} chia đều {n_heads} head -> {d_model // n_heads} chiều/head")
```

## 4. Tự kiểm tra

**02.02A.** Vị trí thứ hai được nhìn vị trí nào trong chuỗi causal ba token?

**02.02B.** 32 chiều chia đều bốn head được bao nhiêu/head?

---

**Đáp án ngắn:**

- **02.02A:** Vị trí thứ hai chỉ được nhìn **vị trí thứ nhất và chính vị trí thứ hai** (index `0` và `1`), bị che không được nhìn vị trí thứ ba (tương lai).
- **02.02B:** $32 / 4 = \mathbf{8}$ chiều mỗi head.

[Mục lục phần](../README.md) · [Bài trước](../../02-transformer-and-generation/lessons/01-attention-by-hand.md) · [Bài tiếp](../../02-transformer-and-generation/lessons/03-next-token-training.md)
