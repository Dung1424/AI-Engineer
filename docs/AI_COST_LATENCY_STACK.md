# Cẩm nang Tính Chi phí, VRAM, Độ trễ & Chọn Stack AI

Tài liệu tra cứu nhanh cho AI Engineer khi thiết kế kiến trúc, ước tính ngân sách phần cứng / API và chọn công nghệ phù hợp cho bài toán thực tế — tránh bẫy *"bài toán nào cũng gọi LLM lớn"*.

---

## 1. Ma trận chọn hướng tiếp cận (Prompting vs RAG vs Fine-tuning vs ML cổ điển)

Trước khi mở ví gọi LLM hoặc thuê GPU, hãy đối chiếu nhanh theo bảng quyết định sau:

| Bài toán / Nhu cầu thực tế | Hướng nên chọn | Vì sao | Ví dụ trong 12 Repo |
| --- | --- | --- | --- |
| Dữ liệu bảng, dự báo số, phát hiện bất thường, gợi ý dưới 10 ms | **ML cổ điển** (`scikit-learn`, `LightGBM`, `TF-IDF + CF`) | Rẻ, chạy CPU < 10 ms, giải thích rõ, không bịa số | Repo 06 (Gợi ý), Repo 09 (Dự báo & Drift) |
| Phép cộng tài chính, báo cáo bảng biểu, kiểm quy tắc cứng | **Code xác định + LLM viết nhận xét sau** | LLM không phải máy tính bỏ túi; khóa số trước rồi mới tóm tắt | Repo 08 (`Go big.Rat`), Repo 03 (Kiểm VAT/MST) |
| Hỏi đáp trên tài liệu nội bộ thay đổi hằng ngày, cần trích nguồn | **RAG (Hybrid Search + Rerank + Citation)** | Cập nhật tri thức tức thì không cần train lại, kiểm soát quyền RBAC | Repo 02 (Document RAG) |
| Chuẩn hóa giọng văn, định dạng JSON đặc thù, hoặc nén model nhỏ cho tác vụ hẹp lặp lại triệu lần | **Fine-tuning (LoRA / QLoRA)** | Giảm prompt dài, tăng độ ổn định đầu ra và hạ chi phí suy luận dài hạn | Chặng 5 & Chặng 7 (LoRA/QLoRA) |
| Điều phối nhiều bước, tra DB, tạo phiếu có kiểm soát tác động | **Bounded Agent + Allowlist + HITL** | Giới hạn tool theo trạng thái, dừng duyệt tay ở thao tác nhạy cảm | Repo 01, Repo 10 (LangGraph), Repo 11 (Voice) |
| Xử lý ảnh / video tốc độ cao (nhận diện xe, người, ROI, tốc độ) | **CV chuyên biệt** (`YOLO11`, `ByteTrack`, `ONNX`, `dHash`) | Đạt 15–60 FPS ngay trên GPU/MPS/CPU, chi phí gần như bằng 0 | Repo 04 (dHash + Vision), Repo 12 (Video Vision) |

> **Nguyên tắc vàng:** Luôn bắt đầu từ **Code xác định / ML nhẹ → Prompt + Structured Output → RAG → Fine-tune** chỉ khi đã có tập đánh giá (Eval) chứng minh bước trước chưa đủ.

---

## 2. Công thức nhẩm nhanh VRAM GPU khi tự host LLM

Một kỹ sư AI cần nhẩm được trong 10 giây xem một model có vừa chiếc GPU đang có hay không.

### Công thức ước tính trọng số (Weights)

$$\text{VRAM}_{\text{weights}} \approx \text{Số tỷ tham số (B)} \times \text{Số byte mỗi tham số}$$

- **FP16 / BF16**: `2 byte / tham số`
- **INT8 / FP8**: `1 byte / tham số`
- **INT4 (AWQ / GPTQ / Q4_K_M)**: `~0.55–0.6 byte / tham số` *(tính cả hệ số scale)*

> **Cộng thêm 20%–35% bộ nhớ dự phòng** cho **KV Cache** (tăng tuyến tính theo độ dài context và số người dùng đồng thời) + activation + CUDA/MPS overhead.

### Bảng tra nhanh kích thước model & GPU tối thiểu

| Kích thước Model | FP16 (2B/param) | INT8 / FP8 (1B) | Q4 / AWQ (~0.6B) | Phần cứng thực tế gợi ý (chạy Q4 / FP8) |
| --- | --- | --- | --- | --- |
| **3B** (SLM nhẹ) | ~6 GB | ~3 GB | ~2.2 GB | Laptop RAM 8–16 GB / CPU / Apple Silicon |
| **7B – 8B** (Llama 3.1 8B, Qwen 7B) | ~16 GB | ~8 GB | ~5.5 GB | RTX 3060 12GB / T4 16GB / MacBook 16GB |
| **14B** (Qwen 2.5 14B) | ~28 GB | ~14 GB | ~9.5 GB | RTX 4090 24GB / L4 24GB / MacBook 24GB |
| **27B – 32B** (Qwen 27B/32B) | ~64 GB | ~32 GB | ~20 GB | 1× A100 40GB (Q4) hoặc 2× 24GB / Mac 36GB+ |
| **70B** (Llama 3.3 70B) | ~140 GB | ~70 GB | ~42 GB | 1× H100 80GB (FP8/Q4) hoặc 2× A100 40GB / Cloud API |

### Cảnh báo hay gặp về KV Cache

- Khi mở rộng `max_model_len` từ `4.096` lên `32.768` hoặc chạy `batch = 16` người dùng song song, **KV Cache có thể ngốn nhiều VRAM hơn cả trọng số model**.
- Khi phục vụ nhiều người dùng trên production, ưu tiên **vLLM** (PagedAttention + Continuous Batching) thay vì chạy vòng lặp `transformers.generate()` tuần tự.

---

## 3. Công thức tính Chi phí Token API (Cloud API vs Self-host)

### Ước tính nhanh số token tiếng Việt

- **Tiếng Anh**: 1 token ≈ 0.75 từ (~4 ký tự).
- **Tiếng Việt có dấu**: tốn nhiều token hơn — thường **1 từ tiếng Việt ≈ 1.5–2.2 token** tùy tokenizer. Luôn đo thật bằng tokenizer của model trước khi chốt ngân sách!

### Công thức tính chi phí hằng tháng

$$\text{Chi phí/tháng} = N_{\text{req}} \times \left(\frac{T_{\text{in}}}{10^6} \times P_{\text{in}} + \frac{T_{\text{out}}}{10^6} \times P_{\text{out}}\right)$$

- $N_{\text{req}}$: tổng số lượt gọi mỗi tháng.
- $T_{\text{in}}, T_{\text{out}}$: số token đầu vào (system prompt + context RAG + lịch sử) và đầu ra trung bình mỗi lượt.
- $P_{\text{in}}, P_{\text{out}}$: giá mỗi 1 triệu token input / output. Lưu ý **$P_{\text{out}}$ thường đắt gấp 3×–5× so với $P_{\text{in}}$**.

### 5 đòn bẩy giảm 50%–85% chi phí AI ngay lập tức

1. **Model Routing theo độ khó**: câu chào hỏi/tra mã đơn dùng code xác định (**0 AI call** như Repo 01) hoặc model nhỏ 8B; chỉ ca phức tạp mới gọi 70B/frontier model.
2. **Prompt Caching**: khóa phần System Prompt + tài liệu tĩnh ở đầu prompt để hưởng chiết khấu cache input (thường giảm 50%–90%).
3. **Semantic / Exact Cache trong SQLite/Redis**: các câu hỏi lặp hoặc batch phân loại cột CSV giống nhau trả thẳng từ cache (như Repo 08).
4. **Cắt gọn Context & Giới hạn `max_tokens`**: truyền Top-4 chunk sau rerank thay vì nhồi cả 20 chunk; bắt buộc trả JSON ngắn gọn.
5. **Tự host khi lưu lượng ổn định cao**: nếu hóa đơn API vượt chi phí thuê 1–2 GPU cố định (~$400–$1.500/tháng) với tải đều 24/7, mới cân nhắc chuyển sang self-host `vLLM`.

---

## 4. Ngân sách Độ trễ (Latency Budget) theo từng loại ứng dụng

Người dùng không cảm nhận độ trễ trung bình — họ cảm nhận **TTFT (Time To First Token)** và **p95 / p99**.

| Loại ứng dụng | Mục tiêu độ trễ | Chỉ số quan trọng nhất | Kỹ thuật tối ưu cốt lõi |
| --- | --- | --- | --- |
| **Gợi ý / Phân loại ML cổ điển** | `< 20 ms` | p95 tổng thời gian | Giữ ma trận/model trong RAM, nhân NumPy vectorized (Repo 06) |
| **Tìm kiếm ngữ nghĩa (Text/Image)** | `< 80 ms` | p95 truy vấn | Warm Persistent Worker giữ model trong RAM, tránh cold start (Repo 05) |
| **Chatbot / RAG có Streaming** | TTFT `< 800 ms`, tổng `< 3 s` | **TTFT** | Streaming token (SSE), lọc nhẹ trước rerank, chạy Embed + BM25 song song |
| **Tổng đài Voice AI 2 chiều** | `< 800 ms` đầu-cuối | **Turn-end → First Audio** | WebRTC (LiveKit) + Silero VAD cục bộ + Streaming LLM + Prefetch TTS từng vế (Repo 11) |
| **Phân tích Video / Camera sống** | `10–30 FPS` (`33–100 ms/frame`) | FPS ổn định, không rớt khung | Tăng tốc GPU/MPS, chọn `frame_stride` phù hợp tốc độ xe, tách tracking nhẹ (Repo 12) |
| **Xử lý lô (OCR, QA cuộc gọi, Báo cáo)** | Bất đồng bộ (`202 Accepted`) | Throughput & khả năng retry | Đẩy sang Background Worker / Subprocess + thanh tiến độ, không khóa HTTP request (Repo 03, 04, 07) |

---

## 5. Bảng chọn Stack triển khai thực chiến theo quy mô

| Thành phần | Quy mô MVP / Cá nhân (1 máy) | Quy mô Production vừa (10k–500k req/ngày) |
| --- | --- | --- |
| **Backend & Orchestrator** | FastAPI (Python) hoặc Go HTTP | FastAPI / Go + Worker hàng đợi (Celery / RQ / Temporal) |
| **Lưu trữ & Vector** | SQLite + NumPy / FAISS / `sqlite-vec` | PostgreSQL + `pgvector` (hoặc Qdrant) + Redis Cache |
| **Suy luận LLM** | Cloud API (Cloudflare / OpenAI / Gemini) hoặc Ollama | Cloud API có Fallback Router hoặc **vLLM** trên GPU riêng |
| **Voice thời gian thực** | LiveKit local + Silero VAD ONNX | LiveKit Cloud/Self-host + Streaming STT (Deepgram) + Streaming TTS |
| **Giám sát & Eval** | Log JSON + bộ test Pytest/Vitest | OpenTelemetry + Langfuse/Phoenix + PSI Drift + Golden Eval CI |
