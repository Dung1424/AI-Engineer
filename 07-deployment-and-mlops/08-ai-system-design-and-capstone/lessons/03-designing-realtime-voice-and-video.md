# Bài 08.03 — Case Study: Thiết kế Hệ thống Voice WebRTC (<800ms) & Video Multi-Camera

## 1. Case Study A — Tổng đài Voice AI 2 chiều độ trễ `< 800 ms` (Từ Repo 11)

Khác hoàn toàn với Chatbot chữ, trong thoại trực tiếp chỉ cần chậm `1.8 giây` là người nghe đã tưởng đứt máy và nói đè lên AI.

**Ngân sách độ trễ chuẩn tổng đài (từ lúc khách ngừng nói → âm thanh đầu tiên của AI phát ra):**
- **Silero VAD (End-of-Speech):** `~180–250 ms` (chạy ONNX cục bộ trên server)
- **Streaming STT (Deepgram / Whisper Turbo):** `~150–250 ms`
- **Streaming LLM (TTFT):** `~180–250 ms` (cắt ngay theo dấu câu vế đầu tiên!)
- **Streaming TTS (First Audio Chunk):** `~100–150 ms` (phát trực tiếp PCM 24kHz qua **LiveKit WebRTC**)
- **Tổng:** **`~650–850 ms`**, kèm **Server-side Barge-in** hủy tức thì hàng đợi TTS trong `< 80 ms` ngay khi Silero VAD nghe khách cắt lời!

```mermaid
flowchart LR
    MIC["Mic Khách (WebRTC 16kHz)"] --> VAD["Silero VAD ONNX<br/>Bắt giọng & Barge-in"]
    VAD --> STT["Streaming STT"] --> LLM["Streaming LLM<br/>Tách từng vế câu"]
    LLM --> NORM["Speech Normalizer<br/>(ORD-901 · tiền tệ)"] --> TTS["Streaming TTS 24kHz<br/>Prefetch song song"]
    TTS -->|"WebRTC Audio Track"| SPK["Loa Khách (<800ms)"]
```

## 2. Case Study B — Hệ thống Giám sát Video nhiều Camera RTSP (Từ Repo 12)

Bài toán: Giám sát **20 camera nhà xưởng/bãi xe cùng lúc** (`1080p @ 25 FPS`), phát hiện xâm nhập vùng cấm ROI, đếm xe & đo tốc độ, cảnh báo té ngã và lưu clip bằng chứng.

**3 nguyên tắc sống còn để không làm sập máy chủ:**
1. **Tách Decoding & Inference bằng Ring Buffer (Drop-frame khi quá tải):** không bao giờ xếp hàng vô hạn khung hình cũ — luôn ưu tiên xử lý **khung hình mới nhất** để giữ thời gian thực.
2. **Adaptive Frame Stride theo nghiệp vụ:** camera bãi xe chạy nhanh lấy `12–15 FPS` + `VelocityHybridMatcher`; camera kho hàng kiểm xâm nhập vùng cấm chỉ cần `4–5 FPS` + `Dwell Time ≥ 2.0s` (giảm 3× tải GPU!).
3. **Bám vết nhẹ & Snapshot bất đồng bộ:** chạy `YOLO11s` theo batch trên GPU (1 GPU L4/RTX 4090 xử lý mượt 12–20 luồng ở 5–10 FPS), tách việc nén video bằng chứng **H.264 (FFmpeg)** và viết **Tóm tắt ca trực (LLM)** ra worker nền!

## 3. Thực hành tính tải GPU cho hệ thống Multi-Camera bằng Python

```python
def plan_camera_cluster(num_cameras, target_fps=8, gpu_throughput_fps=120):
    total_fps_needed = num_cameras * target_fps
    gpus_needed = (total_fps_needed + gpu_throughput_fps - 1) // gpu_throughput_fps
    utilization_pct = round((total_fps_needed / (gpus_needed * gpu_throughput_fps)) * 100, 1)
    return {
        "total_fps_needed": total_fps_needed,
        "gpus_needed": gpus_needed,
        "avg_gpu_utilization_pct": utilization_pct,
    }

print("12 cam @ 6 FPS (kho hàng)  :", plan_camera_cluster(12, target_fps=6, gpu_throughput_fps=120))
print("24 cam @ 12 FPS (giao thông):", plan_camera_cluster(24, target_fps=12, gpu_throughput_fps=120))
```

## 4. Tự kiểm tra

**08.03A.** Vì sao trong tổng đài Voice AI, ta phải tách câu trả lời của LLM theo **từng vế câu (sentence chunking) + Prefetch TTS** thay vì chờ LLM viết xong cả đoạn dài mới đọc?

**08.03B.** Khi phân tích luồng camera sống RTSP mà GPU tạm thời xử lý chậm hơn tốc độ khung hình đến, nên đẩy dồn toàn bộ khung vào hàng đợi chờ hay bỏ bớt khung cũ (Ring Buffer / Drop-frame)? Vì sao?

---

**Đáp án ngắn:**

- **08.03A:** Để âm thanh đầu tiên phát tới tai khách ngay sau ~700 ms (song song lúc LLM vẫn đang sinh vế sau), thay vì bắt khách im lặng chờ 3–5 giây cho cả câu dài hoàn tất.
- **08.03B:** Nên **bỏ bớt khung cũ (Drop-frame)** để luôn lấy khung mới nhất — nếu dồn hàng đợi không giới hạn thì độ trễ cảnh báo sẽ trượt dần thành trễ 30 giây – vài phút và làm tràn RAM.
