# Bài 05.02 — Quantization: FP16/BF16, INT8/FP8 và INT4 (AWQ / GGUF)

## 1. Quantization là gì và tại sao nó cứu sống ngân sách GPU?

**Quantization (lượng tử hóa)** là kỹ thuật biểu diễn mỗi trọng số (weight) của mô hình bằng **ít bit hơn** — ví dụ giảm từ `16-bit` (FP16/BF16) xuống `8-bit` (INT8/FP8) hoặc `4-bit` (INT4: AWQ, GPTQ, GGUF Q4_K_M).

```mermaid
flowchart LR
    F32["FP32 (4 byte/param)<br/>Huấn luyện chuẩn · Rất nặng"] --> F16["FP16 / BF16 (2 byte)<br/>Mặc định suy luận chính xác"]
    F16 --> I8["FP8 / INT8 (1 byte)<br/>Giảm 50% VRAM · Gần như 0 giảm điểm"]
    I8 --> I4["INT4 · AWQ / Q4_K_M (~0.6 byte)<br/>Giảm 70% VRAM · Nhanh gấp 2–3×"]
```

Khi sinh từng token LLM (giai đoạn Decode), nút thắt cổ chai lớn nhất không phải tốc độ tính toán mà là **băng thông đọc trọng số từ VRAM (Memory Bandwidth Bound)**. Trọng số nhẹ đi một nửa đồng nghĩa đọc nhanh gấp đôi → **tốc độ sinh token/giây tăng vọt**!

## 2. Bảng chọn định dạng Quantization ngoài thực tế

| Định dạng | Độ chính xác | Khi nào nên dùng | Lưu ý quan trọng |
| --- | --- | --- | --- |
| **BF16 / FP16** | Gốc (100%) | Khi dư VRAM hoặc cần độ chính xác tuyệt đối (toán học, code phức tạp) | Nặng nhất; nên dùng BF16 trên GPU đời mới (A100/H100/L4) vì ít tràn số hơn FP16 |
| **FP8 / INT8** | ~99%–99.8% | **Điểm ngọt trên Production** với H100/L40S/RTX 4090 (qua vLLM) | Giảm 50% VRAM, gần như không nhận ra khác biệt chất lượng |
| **AWQ / GPTQ (4-bit)** | ~96%–98.5% | Serving nhiều user trên GPU giới hạn VRAM (vLLM) | **AWQ** giữ lại 1% trọng số quan trọng ở độ chính xác cao nên ít tụt điểm hơn GPTQ |
| **GGUF (`Q4_K_M`, `Q5_K_M`)** | ~95%–98% | Chạy cục bộ trên Laptop CPU / Apple Silicon (`llama.cpp`, `Ollama`) | Rất tiện để phát triển offline; không tối ưu cho multi-user throughput bằng vLLM |

## 3. Thực hành mô phỏng Lượng tử hóa đối xứng (Symmetric INT8 Quantization) bằng Python

```python
def quantize_int8(weights):
    max_abs = max(abs(w) for w in weights) or 1e-8
    scale = max_abs / 127.0
    q_weights = [max(-127, min(127, round(w / scale))) for w in weights]
    return q_weights, scale

def dequantize_int8(q_weights, scale):
    return [q * scale for q in q_weights]

orig = [-0.842, -0.115, 0.004, 0.437, 0.912]
q, scale = quantize_int8(orig)
restored = dequantize_int8(q, scale)
max_err = max(abs(a - b) for a, b in zip(orig, restored))

print("Gốc      :", orig)
print("INT8     :", q, f"(scale={scale:.5f})")
print("Khôi phục:", [round(x, 4) for x in restored])
print(f"Sai số lượng tử hóa lớn nhất: {max_err:.5f}")
```

## 4. Nguyên tắc kiểm chứng sau khi Quantize

Không bao giờ triển khai bản lượng tử hóa `Q4` chỉ vì *"thấy chạy nhanh"*:
- Luôn chạy lại **Golden Eval Dataset** (đặc biệt là các bài **Structured JSON Output**, **Tool Calling** và **tiếng Việt có dấu**).
- Các model nhỏ (`≤ 3B`) rất nhạy cảm với `4-bit` — với model nhỏ nên giữ `FP8` hoặc `Q6_K`/`Q8_0`.

## 5. Tự kiểm tra

**05.02A.** Vì sao giảm trọng số từ FP16 xuống INT4 lại giúp tăng tốc độ sinh token/giây của LLM chứ không chỉ tiết kiệm VRAM?

**05.02B.** Khi nào chọn `AWQ (vLLM)` và khi nào chọn `GGUF (Ollama / llama.cpp)`?

---

**Đáp án ngắn:**

- **05.02A:** Vì giai đoạn sinh từng token (Decode) bị nghẽn chủ yếu bởi **băng thông bộ nhớ VRAM (Memory Bandwidth Bound)** — lượng byte cần đọc cho mỗi token giảm 3×–4× nên tốc độ sinh token tăng mạnh.
- **05.02B:** Dùng **AWQ + vLLM** khi phục vụ nhiều người dùng song song trên server GPU; dùng **GGUF + Ollama/llama.cpp** khi chạy thử nghiệm cục bộ trên máy cá nhân (CPU hoặc Apple Silicon).
