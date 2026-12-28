# Phần 05 — GPU, Quantization & Suy luận tốc độ cao (vLLM / ONNX)

Hiểu rõ bản chất phần cứng chạy AI: vì sao GPU (CUDA / Apple MPS) nhanh hơn CPU hàng chục lần, cách tính chính xác **VRAM** để không bị tràn bộ nhớ (OOM), kỹ thuật **Quantization (FP16 → FP8/INT8 → Q4)**, cơ chế **KV Cache & PagedAttention (vLLM)** và **ONNX Runtime** cho Edge/CPU.

## Các bài học trong phần này

1. [Bài 05.01 — CPU vs GPU (CUDA / Apple MPS) & Công thức tính VRAM](lessons/01-gpu-cuda-mps-and-vram.md)
2. [Bài 05.02 — Quantization: FP16/BF16, INT8/FP8 và INT4 (AWQ / GGUF)](lessons/02-quantization-fp16-int8-q4.md)
3. [Bài 05.03 — KV Cache, PagedAttention & vLLM Continuous Batching](lessons/03-kv-cache-and-vllm-serving.md)
4. [Bài 05.04 — ONNX Runtime & Tối ưu suy luận nhẹ trên CPU/Edge](lessons/04-onnx-tensorrt-and-edge-serving.md)
