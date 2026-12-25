# SỔ TAY THUẬT NGỮ AI ENGINEER (GLOSSARY)

> Cuốn từ điển tra cứu toàn diện các khái niệm cốt lõi từ **Chặng 1 tới Chặng 6** và **12 Repo AI thực chiến** — bao phủ đầy đủ Classical ML, Deep Learning, Thị giác máy tính, Voice AI, LLM, RAG, Agents, Durable Workflows và LLMOps.  
> **Đọc kèm:** [Cách hệ thống AI hoạt động](./AI_OPERATING_MODELS.md) · [Bản đồ các mô hình AI](./AI_MODELS_GUIDE.md)

---

## MỤC LỤC

1. [Nền tảng Machine Learning, Đánh giá & Dữ liệu](#1-nền-tảng-machine-learning-đánh-giá--dữ-liệu)
2. [Deep Learning, Thị giác máy tính (CV) & Voice AI](#2-deep-learning-thị-giác-máy-tính-cv--voice-ai)
3. [Bản chất LLM & Kiến trúc Transformer](#3-bản-chất-llm--kiến-trúc-transformer)
4. [Prompt Engineering, Structured Output & Bảo mật](#4-prompt-engineering-structured-output--bảo-mật)
5. [RAG & Tìm kiếm thông minh (Retrieval)](#5-rag--tìm-kiếm-thông-minh-retrieval)
6. [AI Agents, Tool Calling, MCP & Durable Workflows](#6-ai-agents-tool-calling-mcp--durable-workflows)
7. [Đánh giá & Kiểm thử hệ thống AI (Evaluation)](#7-đánh-giá--kiểm-thử-hệ-thống-ai-evaluation)
8. [Triển khai, Tối ưu hóa, Fine-tuning & MLOps / LLMOps](#8-triển-khai-tối-ưu-hóa-fine-tuning--mlops--llmops)

---

## 1. Nền tảng Machine Learning, Đánh giá & Dữ liệu

### Train / Validation / Test Split & Split Manifest
- **Khái niệm:** Tách dữ liệu thành 3 tập không giao nhau: `Train` để học tham số, `Validation` (`dev`) để chọn siêu tham số/ngưỡng/checkpoint, và `Test` khóa kín chỉ mở 1 lần để đo khách quan cuối cùng.
- **`split_manifest.json`:** Tệp lưu danh sách ID từng tập giúp chứng minh giao nhau bằng rỗng (0 mẫu trùng giữa Train và Test).

### Data Leakage (Rò rỉ dữ liệu)
- **Khái niệm:** Thông tin từ tương lai hoặc từ tập Validation/Test lọt ngược vào quá trình huấn luyện (ví dụ: gọi `StandardScaler.fit()` trên cả tập dữ liệu trước khi chia, đưa cột chỉ có sau khi sự kiện kết thúc vào làm feature, hoặc chia ngẫu nhiên các frame của cùng một video vào cả Train lẫn Test).
- **Cách chặn:** Bọc toàn bộ tiền xử lý vào `Pipeline` nằm trong từng fold của Cross-Validation và chia theo thời gian (`TimeSeriesSplit`) hoặc theo nhóm (`GroupKFold`).

### Bias–Variance Tradeoff (Underfit vs Overfit)
- **Underfit (High Bias):** Mô hình quá đơn giản nên điểm yếu ở **cả Train lẫn Validation**.
- **Overfit (High Variance):** Mô hình học thuộc lòng nhiễu của tập Train nên Train rất cao nhưng Validation tụt mạnh.

### Regularization (L1 / Lasso, L2 / Ridge, Weight Decay, Dropout)
- **Khái niệm:** Các kỹ thuật phạt độ phức tạp của mô hình để chống Overfit. **Ridge (L2)** co đều trọng số nhỏ lại; **Lasso (L1)** có thể đẩy trọng số của feature nhiễu về đúng `0`; **Dropout** tạm tắt ngẫu nhiên một tỷ lệ neuron khi `train()`.

### Confusion Matrix, Precision, Recall, F1 & PR-AUC
- **4 ô kết quả:** `TP` (bắt đúng dương), `FP` (báo nhầm), `FN` (bỏ sót ca dương), `TN` (đoán đúng âm).
- **Precision** $= \frac{TP}{TP + FP}$ (trong số báo động, bao nhiêu phần trăm là thật?).
- **Recall** $= \frac{TP}{TP + FN}$ (trong số ca thật, hệ thống bắt được bao nhiêu phần trăm?).
- **F1 & PR-AUC (`Average Precision`):** Thước đo bắt buộc khi dữ liệu **lệch lớp** (vì `Accuracy` dễ gây ảo giác khi lớp dương chỉ chiếm 2–5%).

### Decision Threshold & Probability Calibration
- **Decision Threshold:** Ngưỡng cắt biến điểm xác suất liên tục (`predict_proba`) thành hành động `0/1` — phải chọn trên tập `Validation` theo chi phí nghiệp vụ của FP vs FN, và lưu chung vào artifact bundle với pipeline.
- **Calibration:** Mức độ xác suất mô hình dự đoán khớp với tần suất thực tế (ví dụ trong các ca dự báo `0.7`, có đúng ~70% thực sự là lớp dương không).

### Data Drift, Concept Drift & PSI
- **Data Drift:** Phân phối đặc trưng đầu vào $P(X)$ thay đổi theo thời gian (ví dụ khách hàng đổi hành vi, góc camera đổi ánh sáng). Đo phổ biến bằng **PSI (Population Stability Index)** hoặc kiểm định **KS**.
- **Concept Drift:** Quy luật quan hệ giữa đầu vào và nhãn $P(Y \mid X)$ thay đổi (ví dụ chính sách duyệt thay đổi, gian lận đổi thủ đoạn).

### Isolation Forest & Anomaly Detection
- **Khái niệm:** Phát hiện các điểm dị biệt không cần nhãn lỗi bằng cách dựng cây cắt ngẫu nhiên — điểm bất thường đứng rìa nên bị cô lập sau rất ít nhát cắt. Nhãn `-1` chỉ nghĩa là khác phân bố thường gặp, không tự đồng nghĩa lỗi nhập liệu.

---

## 2. Deep Learning, Thị giác máy tính (CV) & Voice AI

### Tensor, Shape (`NCHW` vs `HWC`) & Broadcasting
- **Tensor:** Mảng đa chiều chạy trên CPU/GPU (`cpu`, `cuda`, `mps`) kèm kiểu dữ liệu (`float32` cho đặc trưng/trọng số; `torch.long` cho nhãn lớp của `CrossEntropyLoss`).
- **`NCHW` vs `HWC`:** PyTorch dùng `[Batch, Channel, Height, Width]`, còn OpenCV/Pillow đọc ảnh `[Height, Width, Channel]`. Đổi trục bắt buộc dùng **`permute(2, 0, 1)`** (không dùng `reshape` vì sẽ trộn nát 3 kênh màu!).
- **Broadcasting:** Tự mở rộng trục có kích thước `1` từ phải sang trái khi cộng/trừ tensor khác shape (chú ý tránh bẫy `[N, 1] - [N]` phình thành `[N, N]`).

### Activation, Logits & Softmax
- **Activation (`ReLU`, `GELU`, `SiLU`, `Sigmoid`, `Tanh`):** Phép biến đổi phi tuyến giúp xếp nhiều lớp mạng không sụp về một lớp tuyến tính duy nhất.
- **Logits:** Điểm số thô đầu ra ở lớp cuối trước Softmax/Sigmoid. Luôn truyền **logits thô** vào `CrossEntropyLoss` hoặc `BCEWithLogitsLoss` (tránh áp Softmax/Sigmoid hai lần!).
- **Softmax OOD trap:** Tổng xác suất Softmax luôn bằng `1.0` trên tập lớp đóng nên mô hình vẫn có thể tự tin `0.99` ngay cả với ảnh ngoài miền (Out-of-Distribution).

### Backpropagation & Autograd
- **Khái niệm:** Tính đạo hàm ngược qua đồ thị tính toán bằng quy tắc dây chuyền. Trong PyTorch phải gọi **`optimizer.zero_grad()`** mỗi bước (vì `.grad` mặc định cộng dồn), dùng `loss.item()` khi ghi log để tránh rò rỉ RAM, và `optimizer.step()` mới thực sự cập nhật trọng số.

### `model.train()`, `model.eval()` & `torch.inference_mode()`
- Hai công tắc độc lập: `model.eval()` tắt Dropout và khóa `running_mean/running_var` của BatchNorm; `torch.inference_mode()` (hoặc `no_grad()`) tắt Autograd để tiết kiệm bộ nhớ và tăng tốc suy luận. Khi phục vụ API hoặc Validation luôn bật **cả hai**.

### CNN, Convolution (`Conv2d`), Padding, Stride & Pooling
- **Conv2d:** Trượt một bộ lọc nhỏ (kernel) dùng chung trọng số khắp ảnh 2D để trích xuất đặc trưng cạnh, góc, hình khối mà tốn ít tham số hơn nhiều so với `Linear`.
- **Transfer Learning (Freeze vs Fine-tune):** Tận dụng trọng số pretrained (như ResNet, YOLO, EfficientNet). Khi đóng băng backbone phải vừa tắt `requires_grad` vừa đặt BatchNorm ở `.eval()`; khi unfreeze cần tạo lại `optimizer` với `lr` nhỏ hơn cho các lớp backbone.

### Object Detection, Tracking, Homography & Pose Estimation
- **Detection (YOLO11, YuNet):** Tìm tọa độ khung bao `[x, y, w, h]` và nhãn của nhiều đối tượng trong một khung hình.
- **Multi-Object Tracking (ByteTrack):** Gắn ID xuyên suốt các khung hình liên tiếp cho từng xe/người để đếm lượt qua vạch mà không đếm trùng.
- **Homography:** Phép biến đổi phối cảnh ánh xạ tọa độ pixel 2D trên hình camera về tọa độ mét thực trên mặt đường để đo tốc độ (`km/h`).
- **Pose Estimation (YOLO11-Pose):** Dự đoán tọa độ các khớp xương (`keypoints`) để phát hiện tư thế bất thường như té ngã.

### ONNX Runtime
- **Khái niệm:** Định dạng trao đổi mô hình trọng số chuẩn hóa (an toàn hơn `pickle`/`joblib`) và bộ thực thi tối ưu tốc độ suy luận trên CPU/GPU/Edge mà không cần mang theo toàn bộ framework huấn luyện cồng kềnh.

### VAD, STT, TTS, WebRTC & Barge-in (Voice AI)
- **VAD (Voice Activity Detection — ví dụ Silero VAD):** Phát hiện chính xác thời điểm người dùng bắt đầu và kết thúc lời nói.
- **STT / TTS:** Chuyển giọng nói sang văn bản (`Whisper`, `Deepgram`) và tổng hợp văn bản sang giọng nói (`Edge-TTS`, `ElevenLabs`).
- **WebRTC (LiveKit) & Barge-in:** Truyền tải âm thanh 2 chiều độ trễ thấp có khử vọng loa, cho phép người dùng **ngắt lời (barge-in)** ngay khi AI đang nói.

---

## 3. Bản chất LLM & Kiến trúc Transformer

### Token & Tokenizer (BPE)
- **Khái niệm:** Tokenizer tách văn bản thành mảnh nhỏ (**token**) rồi ánh xạ thành **Token ID** rời rạc. Độ dài `len(text)` ký tự không bằng số token (tiếng Việt có dấu thường tốn ~1.8–2.5× token so với cùng ý tiếng Anh); Token ID chỉ là số thứ tự từ điển, không mang quan hệ độ lớn.

### Context Window & KV-Cache
- **Context Window:** Dung lượng token tối đa LLM xử lý trong một lượt suy luận. Đưa tài liệu vào Context chỉ giúp đọc tạm thời, **không** cập nhật trọng số (`weights`).
- **KV-Cache:** Bộ nhớ đệm lưu ma trận Key/Value của các token đã xử lý để sinh token kế tiếp nhanh chóng; chiếm phần lớn RAM/VRAM khi context dài hoặc nhiều người dùng đồng thời.

### Transformer, Causal Self-Attention & Multi-Head
- **Self-Attention:** Mỗi token tính tích vô hướng giữa `Query` của nó với `Key` các token khác, chia $\sqrt{d_k}$, qua Softmax để lấy trọng số trộn `Value`.
- **Causal Mask:** Che các vị trí tương lai bằng $-\infty$ trong mô hình sinh ngôn ngữ (decoder-only).
- **Multi-Head:** Chia `d_model` thành nhiều head song song để quan sát nhiều mối quan hệ ngữ cảnh cùng lúc.

### Temperature, Top-k, Top-P & Seed
- **Temperature ($T$):** Chia logits cho $T$ trước Softmax (`0.0–0.2` cho trích xuất/RAG ổn định; `0.7–1.0` cho viết đa dạng).
- **Top-k / Top-P (Nucleus Sampling):** Giới hạn tập token ứng viên khi lấy mẫu để tránh bốc phải từ đuôi xác suất cực thấp gây lạc đề.

### Reasoning Models, Chain-of-Thought (CoT) & MoE
- **Reasoning Models (DeepSeek-R1, o3, Thinking):** Mô hình được huấn luyện thêm bằng học tăng cường (như **GRPO**) để tự sinh chuỗi suy luận nháp và tự phản biện trước khi đưa ra đáp án.
- **MoE (Mixture of Experts):** Kiến trúc gồm nhiều mạng chuyên gia nhưng mỗi token chỉ kích hoạt một phần nhỏ (ví dụ 2/8 chuyên gia), giúp mô hình rất lớn nhưng chạy nhanh và rẻ.

---

## 4. Prompt Engineering, Structured Output & Bảo mật

### System / User Roles & Few-shot Prompting
- Tách bạch chỉ dẫn vai trò, ràng buộc và lối thoát từ chối (`system`) khỏi dữ liệu và câu hỏi đầu vào (`user`). **Few-shot** cung cấp 2–3 ví dụ mẫu định dạng, nhưng không bao giờ thay thế bộ đánh giá độc lập.

### Structured Output & Schema Validation (Pydantic)
- Ép LLM trả JSON đúng định dạng và kiểm tra lại bằng code (`Pydantic` với `extra="forbid"`). **Nhớ 3 tầng:** JSON đúng cú pháp ≠ Schema hợp lệ ≠ Nội dung đúng sự thật!

### Hallucination & Abstention
- **Hallucination:** Model sinh nội dung trôi chảy nhưng sai sự thật hoặc không có trong nguồn.
- **Abstention (Chủ động từ chối):** Cơ chế cho phép và bắt buộc hệ thống trả `abstained: true` có cấu trúc khi kho tài liệu không chứa đủ bằng chứng — luôn tách biệt khỏi lỗi kỹ thuật của nhà cung cấp (`provider_timeout / 5xx`).

### Prompt Injection (Direct & Indirect) & Trusted Context
- **Indirect Prompt Injection:** Kẻ xấu giấu câu lệnh giả mạo bên trong tài liệu RAG, file CSV hay email khách hàng để đánh lừa LLM.
- **Phòng thủ chuẩn:** Mọi nội dung tài liệu/người dùng đều là **untrusted data**, không có quyền ra lệnh. Các thông tin nhạy cảm (`user_id`, `snapshot_path`, quyền vai trò) phải do server cấp qua **`TrustedContext`**, không để LLM tự điền.

### Prompt Caching & Semantic Caching
- **Prompt Caching:** Nhà cung cấp API cache lại tiền tố prompt dài (system prompt, tài liệu cố định) để giảm 50–80% chi phí và giảm độ trễ.
- **Semantic Caching:** Ứng dụng tự cache câu trả lời theo câu hỏi tương tự ngữ nghĩa — **bắt buộc gắn khóa cache kèm quyền người dùng (`ACL roles`) và phiên bản dữ liệu (`index_fingerprint`)** để không rò rỉ tài liệu mật hoặc trả thông tin hết hạn!

---

## 5. RAG & Tìm kiếm thông minh (Retrieval)

### RAG (Retrieval-Augmented Generation) & Hai luồng Offline / Online
- Tách riêng **Luồng Offline** (Ingest → Parser → Chunking → Indexing → lưu artifact + `index_fingerprint`) và **Luồng Online** (chỉ `transform` query, tuyệt đối không `fit` lại trên query!).

### Chunking, Overlap & Offset Provenance
- Chia tài liệu dài thành các đoạn nhỏ kèm phần gối lặp (`overlap`) để không cắt đứt vế điều kiện ngoại lệ, lưu kèm `doc_id` và khoảng `[start, end)` để dẫn nguồn chính xác. Lưu ý `max_chars` (ký tự) khác với số `token`.

### Embedding Space, Lexical (TF-IDF/BM25), Hybrid Search & Reranking
- **Lexical (`TF-IDF`, `BM25`):** Mạnh với mã đơn, từ khóa chính xác.
- **Dense Embedding (`BGE-M3`):** Mạnh với từ đồng nghĩa và diễn đạt tự nhiên. Luôn giữ query và document trong **cùng một không gian vector của cùng một model**!
- **Hybrid Search (RRF) + Cross-Encoder Reranker:** Kết hợp từ khóa + ngữ nghĩa lấy Top-20 rồi dùng Reranker chọn lại Top-3–5 đoạn đắt giá nhất (nhớ: Reranker không cứu được đoạn đã bị sót ngoài Top-20!).

### Context Packing, ACL Pre-filtering & Lost in the Middle
- **Context Packing:** Đóng gói các đoạn có điểm cao nhất trong giới hạn `budget` mà không cắt ngang điều kiện; model chỉ được phép trích dẫn các ID nằm trong context thực sự đã gửi.
- **ACL Pre-filtering:** Lọc tài liệu theo quyền người dùng ngay trước khi xếp hạng tìm kiếm.
- **Lost in the Middle:** Hiện tượng LLM dễ bỏ sót thông tin quan trọng nằm ở đoạn giữa khi nhồi context quá dài.

---

## 6. AI Agents, Tool Calling, MCP & Durable Workflows

### Function / Tool Calling (Model Proposes, App Executes)
- LLM chỉ sinh JSON **đề xuất** tên hàm và tham số; ứng dụng mới kiểm tra **Step Allowlist**, validate Schema, tiêm `TrustedContext` và thực thi handler Python thật. **Tool result** là bằng chứng cấu trúc đáng tin, khác hẳn với đoạn văn diễn đạt lại của model.

### Bounded Agent, ReAct Loop & Budget
- Thay vì để Agent chạy tự do vô hạn, luôn áp **vòng lặp có giới hạn**: `max_turns`, `max_tool_calls` (nhớ 1 turn có thể gọi nhiều tool), `deadline_s`, và bước **Final Verification bằng code** sau khi `model_finished`.

### MCP (Model Context Protocol)
- Giao thức mở chuẩn hóa cách ứng dụng AI khám phá và gọi công cụ/tài nguyên (`tools`, `resources`) từ các server bên ngoài. **MCP là giao thức kết nối tool — không phải là Agent Planner hay lớp phân quyền thay cho server của bạn.**

### State Machine, Snapshot & Human-in-the-loop (HITL)
- Mô hình hóa quy trình nhiều bước bằng trạng thái và cạnh chuyển hợp lệ (`created → validated → drafted → awaiting_review → completed / rejected / blocked / failed`).
- **Draft Hash Approval:** Lệnh duyệt của con người phải gửi kèm `draft_hash` và `expected_version` của đúng bản vừa xem để chống lỗi duyệt nhầm (*TOCTOU*).

### Retry, Exponential Backoff & Client Timeout
- Chỉ retry có giới hạn (`max_attempts`) với **lỗi tạm thời (`503`, `429`)** trên thao tác an toàn; không retry lỗi dữ liệu tất định (như trùng `order_id`).
- **Client Timeout:** Chỉ có nghĩa client ngừng chờ — **không chứng minh thao tác ghi bên ngoài chưa xảy ra!**

### Idempotency Key, Optimistic Locking (409), Transaction & Outbox
- **Idempotency Key:** Mã duy nhất gắn cho mỗi ý định yêu cầu (giữ nguyên qua các lần retry) để chống tạo trùng; trùng key nhưng khác payload phải trả `409 Conflict`.
- **Optimistic Concurrency Control (`expected_version`):** Cập nhật có điều kiện `WHERE id = ? AND version = ?` để ngăn hai request đồng thời ghi đè nhau (trả `409 stale version`).
- **Atomic Transaction & Transactional Outbox:** Gom các ghi cục bộ (như `publication` + `completed` + sự kiện outbox) vào đúng 1 transaction DB; với tác dụng ngoài (gửi email/thanh toán), Outbox đảm bảo *at-least-once* và cần thêm idempotency key ở hệ thống ngoài.

---

## 7. Đánh giá & Kiểm thử hệ thống AI (Evaluation)

### Gold Dataset (`dev / test`) & Deterministic Assertions
- Không đánh giá bằng cảm tính (*vibe check*). Dùng bộ kiểm thử chuẩn tách riêng `dev` (để tune ngưỡng/prompt) và `test` (khóa kín).
- Mọi tiêu chí xác định (tổng tiền `Decimal("91.45")`, đúng schema, đúng 1 bản ghi `publication`, tỷ lệ abstain đúng) phải **chấm cứng bằng code** — không giao cho LLM Judge.

### Retrieval & RAG Metrics (`Recall@k`, `MRR`, `Faithfulness`)
- **`Recall@k`:** Tỷ lệ tài liệu đúng lọt vào Top-k (cần phân biệt rõ Document-level vs Chunk-level).
- **`MRR` (Mean Reciprocal Rank):** Trung bình nghịch đảo thứ hạng của tài liệu đúng đầu tiên.
- **Giới hạn Metric Proxy:** Citation ID hợp lệ không tự chứng minh `Faithfulness`; `ROUGE` cao vẫn có thể sai số tiền hoặc mất từ phủ định; `Recall = 1.0` vẫn có thể đi kèm `Abstention` kém trên câu hỏi gần miền!

### Fault Injection & LLM-as-a-Judge
- **Fault Injection:** Chủ động tiêm lỗi mạng, Fake Clock (kiểm deadline 60s không cần `sleep`), và crash trước `commit` trong unit test để chứng minh đường phục hồi thực sự hoạt động.
- **LLM-as-a-Judge:** Dùng LLM mạnh chấm theo Rubric rõ ràng cho các khía cạnh định tính (độ rõ ràng, mạch lạc, bám ý), luôn cần hiệu chuẩn so với nhãn người chấm.

---

## 8. Triển khai, Tối ưu hóa, Fine-tuning & MLOps / LLMOps

### Quantization (INT8, INT4, GGUF, AWQ)
- Kỹ thuật giảm độ chính xác lưu trữ trọng số từ `16-bit` xuống `8-bit` hoặc `4-bit` để giảm 2–4× dung lượng RAM/VRAM và tăng tốc độ sinh token mà chất lượng giảm rất ít.

### Ollama vs vLLM & PagedAttention
- **Ollama:** Cực tiện để chạy và thử nghiệm mô hình open-weight cục bộ trên laptop/desktop.
- **vLLM:** Động cơ phục vụ LLM chuẩn Production hỗ trợ **PagedAttention** (quản lý bộ nhớ KV-Cache theo trang không lãng phí) và Continuous Batching giúp tăng thông lượng gấp nhiều lần.

### Fine-tuning, PEFT, LoRA & QLoRA
- **LoRA / QLoRA:** Đóng băng trọng số gốc và chỉ huấn luyện hai ma trận hạng thấp bổ sung (~0.1%–1% tham số), tiết kiệm VRAM và tránh quên kiến thức nền.

### Observability, Audit Trace & Guardrails
- **Tracing (OpenTelemetry, LangSmith, Phoenix):** Ghi vết đầy đủ mọi bước (input, retrieval IDs, tool requested vs confirmed, latency từng chặng, số token & chi phí) — nhớ loại bỏ mật khẩu/PII trước khi ghi log.
- **Guardrails:** Phòng thủ nhiều lớp bằng code ở cả đầu vào lẫn đầu ra (lọc nội dung cấm, kiểm schema, giới hạn ngân sách, Allowlist và Human-in-the-loop).
