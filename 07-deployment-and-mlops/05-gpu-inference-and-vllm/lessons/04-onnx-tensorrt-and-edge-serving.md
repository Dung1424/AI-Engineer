# Bài 05.04 — ONNX Runtime & Tối ưu suy luận nhẹ trên CPU/Edge

## 1. Khi nào KHÔNG nên mang cả PyTorch (2–4 GB) lên Production?

PyTorch cực kỳ tuyệt vời để nghiên cứu và huấn luyện vì có Autograd và đồ thị động. Nhưng khi đem lên production để **chỉ suy luận (inference)** cho các model nhỏ/vừa (Embedding, VAD giọng nói, nhận diện khuôn mặt, cảm xúc, phân loại ảnh nhỏ):
- Image Docker chứa PyTorch nặng **2–4 GB**, kéo chậm CI/CD và Cold Start.
- Overhead Python của PyTorch làm tăng độ trễ trên từng request nhỏ chạy CPU.

**ONNX (Open Neural Network Exchange)** + **ONNX Runtime (ORT)** giải quyết triệt để vấn đề này:
1. Xuất đồ thị tính toán tĩnh của model sang 1 file `.onnx` gọn nhẹ.
2. **ONNX Runtime** thực thi bằng lõi C++ tối ưu (tự gộp phép toán Operator Fusion: `Conv + BatchNorm + ReLU` thành 1 kernel duy nhất), kích thước thư viện chỉ ~**80–150 MB** và chạy nhanh hơn PyTorch CPU thường từ **1.5×–4×**.

```mermaid
flowchart LR
    PT["PyTorch Model (Train)<br/>Image ~3 GB · Có Autograd"] -->|"torch.onnx.export()"| ONNX["model.onnx (Đồ thị tĩnh)"]
    ONNX --> ORT["ONNX Runtime (C++ Engine)<br/>Image ~150 MB · Operator Fusion<br/>Chạy mượt trên CPU / Edge / GPU"]
```

## 2. Những model nào trong thực tế chạy ONNX cực sướng?

- **Silero VAD ONNX (Repo 11 — Tổng đài Voice AI):** chạy liên tục từng khung âm thanh 32 ms trên CPU máy chủ với độ trễ < 2 ms và chỉ tốn vài chục MB RAM.
- **YuNet + HSEmotion + Age/Gender ONNX (Repo 12 — Video Vision):** phân tích khuôn mặt, tuổi, giới tính và 8 cảm xúc trên từng khung hình với tốc độ **6–12 ms/khuôn mặt** ngay trên CPU mà không tranh chấp VRAM GPU với YOLO11.
- **Embedding nhỏ (`all-MiniLM`, `bge-small`) & Cross-Encoder Reranker:** chạy ONNX INT8 trên CPU cho độ trễ chỉ 10–25 ms/câu mà không tốn tiền thuê GPU.

## 3. Thực hành kiểm tra Contract đầu vào & Warmup cho phiên suy luận ONNX bằng Python

Khi nạp session ONNX lên production, có 3 lỗi kinh điển cần chặn ngay lúc khởi động:
1. Quên giới hạn số luồng (`intra_op_num_threads`) khiến 4 worker FastAPI tranh nhau toàn bộ CPU dẫn tới chậm ngược.
2. Quên **Warmup 1 lần chạy giả** lúc boot khiến request đầu tiên của khách thật bị chậm gấp 5×.
3. Không xác minh **shape / dtype (`float32`)** và **SHA-256** file `.onnx`.

```python
import hashlib

def configure_ort_session(cpu_cores, workers, model_bytes):
    # Chia đều luồng CPU cho mỗi worker để tránh context-switching tranh chấp lõi
    threads_per_worker = max(1, cpu_cores // max(1, workers))
    digest = hashlib.sha256(model_bytes).hexdigest()[:12]
    return {
        "intra_op_num_threads": threads_per_worker,
        "inter_op_num_threads": 1,
        "warmup_required": True,
        "artifact_sha256_prefix": digest,
    }

cfg = configure_ort_session(cpu_cores=8, workers=4, model_bytes=b"fake-onnx-graph-v1")
print("Cấu hình ONNX Runtime an toàn:", cfg)
```

## 4. TensorRT khi nào cần?

Nếu bạn chạy model Vision (như YOLO11) trên **GPU NVIDIA chuyên dụng** (Jetson Edge hoặc T4/L4) và cần ép tốc độ từ 30 FPS lên 100+ FPS, có thể biên dịch từ `.onnx` sang **TensorRT Engine (`.engine` FP16/INT8)**. Điểm đánh đổi: file `.engine` gắn chặt với đúng dòng GPU & phiên bản CUDA đã biên dịch, không copy chéo máy khác được như `.onnx`.

## 5. Tự kiểm tra

**05.04A.** Vì sao chạy 4 Uvicorn worker cùng nạp ONNX Runtime trên máy 8 nhân CPU mà không chỉnh `intra_op_num_threads` lại thường chậm hơn chạy 2 worker?

**05.04B.** Nêu 2 lợi ích lớn nhất của việc dùng ONNX Runtime thay vì đóng gói cả PyTorch cho các model nhỏ như Silero VAD hay nhận diện cảm xúc.

---

**Đáp án ngắn:**

- **05.04A:** Vì mặc định mỗi phiên ONNX Runtime có thể mở tối đa số luồng bằng toàn bộ số nhân CPU (8 luồng × 4 worker = 32 luồng tranh chấp 8 nhân), gây nghẽn chuyển ngữ cảnh (thread contention) làm tăng mạnh độ trễ p95.
- **05.04B:** (1) Giảm kích thước Docker image & RAM tiêu thụ xuống gấp nhiều lần (không cần gói PyTorch ~2–3 GB); (2) Tăng tốc suy luận CPU nhờ lõi C++ tối ưu và gộp toán tử (Operator Fusion).
