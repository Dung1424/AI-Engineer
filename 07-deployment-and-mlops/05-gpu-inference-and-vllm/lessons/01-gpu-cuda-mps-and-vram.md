# Bài 05.01 — CPU vs GPU (CUDA / Apple MPS) & Công thức tính VRAM

## 1. Tại sao AI cần GPU (CUDA / Apple MPS)?

Một mạng Neural hay LLM về bản chất thực hiện hàng tỷ phép **nhân ma trận (`matmul`)** song song:
- **CPU (8–16 nhân mạnh):** xuất sắc ở rẽ nhánh logic phức tạp (`if/else`, HTTP routing, SQLite, xử lý JSON) nhưng chạy nhân ma trận khổng lồ chậm.
- **GPU (hàng nghìn nhân song song):** sinh ra để nhân hàng chục nghìn phần tử cùng lúc, giúp tăng tốc Deep Learning từ **10× đến >100×**.

Trong thực tế triển khai, bạn sẽ gặp 3 backend phổ biến trong PyTorch:
- **`cuda` (NVIDIA GPU):** chuẩn mặc định trên server production (T4, L4, RTX 4090, A100, H100), hỗ trợ đầy đủ `vLLM`, `FlashAttention`, `TensorRT`.
- **`mps` (Apple Silicon M1–M4):** GPU tích hợp dùng chung bộ nhớ (Unified Memory) trên máy Mac — rất tiện để dev & test local mà không cần thuê GPU cloud.
- **`cpu`:** luôn giữ làm fallback hoặc chạy model nhẹ (`scikit-learn`, `Silero VAD ONNX`, `MiniLM`).

## 2. Công thức tính VRAM thực tế để tránh lỗi `Out of Memory (OOM)`

Một chiếc GPU 16 GB VRAM **không thể** tải trọn vẹn model có trọng số 15.8 GB! Bộ nhớ GPU lúc chạy thật gồm **3 thành phần**:

$$\text{VRAM}_{\text{tổng}} \approx \text{Weights} + \text{KV Cache} + \text{Overhead (Activation + Runtime)}$$

- **Weights (trọng số):** $\text{Số tỷ tham số (B)} \times \text{Số byte mỗi tham số}$ (`FP16 = 2B`, `INT8/FP8 = 1B`, `INT4/Q4 ≈ 0.55–0.6B`).
- **KV Cache:** tăng tuyến tính theo `batch_size` (số người dùng đồng thời) và độ dài context (`seq_len`).
- **Overhead:** dự phòng tối thiểu **15%–25%** cho activation trung gian và CUDA/MPS kernel.

> **Thử ngay trên Phòng thí nghiệm Chặng 7 bên trên:** chọn tab **GPU VRAM & vLLM**, đổi kích thước model (`7B`, `14B`, `32B`, `70B`), chọn độ chính xác (`FP16`, `FP8`, `Q4`) và kéo số user đồng thời để xem model có vừa GPU 16GB / 24GB / 80GB không!

## 3. Thực hành tính toán VRAM & chọn thiết bị bằng Python

```python
def estimate_vram_gb(params_b, bytes_per_param, concurrent_users=4, context_k=8):
    weights_gb = params_b * bytes_per_param
    # Ước lượng gọn KV cache (GB): tăng theo số tham số, số user và độ dài context (nghìn token)
    kv_cache_gb = 0.015 * params_b * concurrent_users * (context_k / 4)
    overhead_gb = 1.2 + 0.1 * weights_gb
    total_gb = weights_gb + kv_cache_gb + overhead_gb
    return {
        "weights_gb": round(weights_gb, 2),
        "kv_cache_gb": round(kv_cache_gb, 2),
        "total_gb": round(total_gb, 2),
    }

for label, p, bpp in [("8B FP16", 8, 2.0), ("8B Q4", 8, 0.6), ("32B Q4", 32, 0.6), ("70B FP8", 70, 1.0)]:
    res = estimate_vram_gb(p, bpp, concurrent_users=8, context_k=8)
    print(f"{label:8s} -> Weights: {res['weights_gb']}GB | KV: {res['kv_cache_gb']}GB | Tổng: {res['total_gb']}GB")
```

## 4. Liên hệ với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** tự động ưu tiên `mps` trên Apple Silicon (hoặc `cuda` trên máy chủ NVIDIA) cho `YOLO11s/m` & `YOLO11s-Pose`, trong khi giữ 4 model khuôn mặt ONNX chạy ổn định trên CPU để không tranh chấp VRAM.

## 5. Tự kiểm tra

**05.01A.** Vì sao model 7B dạng FP16 (~14 GB trọng số) thường vẫn bị lỗi `CUDA Out of Memory` trên card GPU 16 GB khi có nhiều người dùng gọi cùng lúc?

**05.01B.** Cách viết code PyTorch chuẩn để chạy mượt cả trên Mac cá nhân lẫn server NVIDIA production mà không phải sửa tay?

---

**Đáp án ngắn:**

- **05.01A:** Vì ngoài 14 GB trọng số, GPU còn phải chứa **KV Cache** (phình to theo số user song song và độ dài context) cộng thêm activation và overhead runtime, dễ dàng vượt quá 16 GB.
- **05.01B:** Chọn thiết bị tự động theo thứ tự ưu tiên `cuda` → `mps` → `cpu` bằng `torch.cuda.is_available()` và `torch.backends.mps.is_available()`.
