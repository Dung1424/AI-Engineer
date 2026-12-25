# CÁCH HỆ THỐNG AI HOẠT ĐỘNG (HOW AI SYSTEMS WORK UNDER THE HOOD)

> **Mục tiêu tài liệu:** Mở nắp ca-pô của **10 kiến trúc hoạt động cốt lõi** mà một AI Engineer phải giải thích và tự tay xây dựng được — từ ML/DL cổ điển, lõi Transformer, RAG có trích dẫn, Bounded Agents có transaction cho tới Tổng đài thoại thời gian thực (Voice AI) và Phân tích Video/Webcam trực tiếp (Computer Vision).

---

## MỤC LỤC

1. [Mô hình 1: Quy trình ML & Deep Learning kiểm chứng được (Offline Train → Online Serve)](#1-mô-hình-1-quy-trình-ml--deep-learning-kiểm-chứng-được)
2. [Mô hình 2: Cơ chế lõi của LLM (Token → Embedding → Causal Attention → Sampling)](#2-mô-hình-2-cơ-chế-lõi-của-llm)
3. [Mô hình 3: Vòng đời huấn luyện một LLM hiện đại (Pre-train → SFT → Alignment → Reasoning)](#3-mô-hình-3-vòng-đời-huấn-luyện-một-llm-hiện-đại)
4. [Mô hình 4: Hệ thống RAG có nguồn, đóng gói ngữ cảnh & biết từ chối](#4-mô-hình-4-hệ-thống-rag-có-nguồn-đóng-gói-ngữ-cảnh--biết-từ-chối)
5. [Mô hình 5: Tool Calling an toàn (Model đề xuất — Server kiểm duyệt & thực thi)](#5-mô-hình-5-tool-calling-an-toàn)
6. [Mô hình 6: Bounded Agent, Durable Workflow & Giao dịch nguyên tử](#6-mô-hình-6-bounded-agent-durable-workflow--giao-dịch-nguyên-tử)
7. [Mô hình 7: Fine-tuning tiết kiệm với LoRA / QLoRA](#7-mô-hình-7-fine-tuning-tiết-kiệm-với-lora--qlora)
8. [Mô hình 8: Tổng đài Voice AI 2 chiều & Ngắt lời tức thì (WebRTC / LiveKit)](#8-mô-hình-8-tổng-đài-voice-ai-2-chiều--ngắt-lời-tức-thì)
9. [Mô hình 9: Phân tích Video & Webcam trực tiếp (Edge CV + ONNX + WebSocket)](#9-mô-hình-9-phân-tích-video--webcam-trực-tiếp)
10. [Mô hình 10: Quan sát, Giám sát Drift & Vòng lặp cải thiện có bằng chứng](#10-mô-hình-10-quan-sát-giám-sát-drift--vòng-lặp-cải-thiện)

---

## 1. Mô hình 1: Quy trình ML & Deep Learning kiểm chứng được

Đây là xương sống của **Chặng 3 (Machine Learning)** và **Chặng 4 (Deep Learning)** — mọi hệ thống học máy nghiêm túc đều tách cứng 2 thế giới **Offline (Huấn luyện & Đánh giá)** và **Online (Phục vụ API chỉ đọc)**:

```mermaid
flowchart TD
    subgraph OFF["LUỒNG OFFLINE (Huấn luyện & Kiểm chứng)"]
        D["Dữ liệu thô"] --> SP["Chia sạch Train / Val / Test<br/>(khóa split_manifest, không leakage)"]
        SP --> TR["Huấn luyện trong Pipeline / Training Loop<br/>(zero_grad → forward → loss → backward → step)"]
        TR --> VA["Chọn Model, Threshold & Best Checkpoint trên Val"]
        VA --> TE["Mở Test ĐÚNG 1 LẦN + So Baseline + Error Analysis"]
        TE --> ART["Đóng gói Artifact Bundle đồng bộ<br/>(weights/pipeline + preprocessing + classes + threshold + version)"]
    end
    subgraph ON["LUỒNG ONLINE (FastAPI Inference — KHÔNG fit lại!)"]
        REQ["Request JSON / Upload Ảnh"] --> VAL["Validate Schema & Byte thật"]
        VAL --> PRE["Dùng CHUNG module preprocessing"]
        PRE --> INF["model.eval() + torch.inference_mode()"]
        INF --> RES["Trả Score + Label + model_version"]
    end
    ART -.->|"Nạp 1 lần lúc startup"| INF
```

**3 quy tắc sống còn:**
1. Tiền xử lý (`StandardScaler`, `SimpleImputer`, `TfidfVectorizer`, `Normalize`) chỉ `fit` trên tập Train; luồng Online **không bao giờ `fit` lại**.
2. Giữ chung một module preprocessing giữa lúc train và lúc serve để triệt tiêu *Training–Serving Skew*.
3. Luôn đóng gói `weights + preprocessing + classes/threshold + model_version` cùng nhau.

---

## 2. Mô hình 2: Cơ chế lõi của LLM

Bản chất tầng lõi của mọi LLM (Gemini, Claude, GPT, Llama, Qwen) là **cỗ máy dự đoán phân phối xác suất cho token tiếp theo (Next-Token Prediction)**:

```mermaid
flowchart LR
    A["Văn bản: 'Phí thẻ năm là'"] --> B["1. Tokenizer (BPE)<br/>[1420, 88, 9102, 25]"]
    B --> C["2. Embedding + Vị trí (RoPE)<br/>Tensor [B, T, d_model]"]
    C --> D["3. N × Transformer Blocks<br/>Causal Multi-Head Attention + FFN<br/>(KV-Cache tăng tốc sinh token)"]
    D --> E["4. Logits / Temperature T → Softmax<br/>'120.000đ': 82% · 'miễn phí': 11%"]
    E --> F["5. Chọn 1 token (Sampling)<br/>→ '120.000đ'"]
    F -.->|"Nối vào cuối chuỗi (Autoregressive)"| A
```

- **Causal Mask:** Khi xử lý vị trí $t$, mặt nạ tam giác trên gán $-\infty$ cho mọi vị trí tương lai ($> t$) để token không "nhìn trộm" đáp án phía trước.
- **KV-Cache:** Khi sinh từng token mới, máy lưu lại `Key` và `Value` của các token cũ trong RAM/VRAM để không phải tính lại từ đầu — đây là lý do chạy LLM tốn nhiều bộ nhớ hơn kích thước tệp trọng số thuần.
- **Temperature $T$:** Chia logits cho $T$ trước Softmax (`T = 0.0–0.2` cho RAG/JSON ổn định; `T = 0.7–1.0` cho viết sáng tạo).
- **Giới hạn bản chất:** Một câu sinh ra nghe cực kỳ trôi chảy **không tự chứng minh đúng sự thật** (*hallucination*).

---

## 3. Mô hình 3: Vòng đời huấn luyện một LLM hiện đại

```text
[Hàng nghìn tỷ token Internet & Code]
          ↓
  1. Pre-training (Next-token loss) ➔ Base Model (giàu kiến thức nhưng chưa biết hội thoại)
          ↓
  2. SFT (Supervised Fine-Tuning)   ➔ Instruct Model (biết đóng vai trợ lý trả lời câu hỏi)
          ↓
  3. Alignment (RLHF / DPO)         ➔ Safe & Helpful Model (an toàn, biết từ chối yêu cầu độc hại)
          ↓
  4. Reasoning RL (GRPO / Verifier) ➔ Thinking Model (tự nháp, tự kiểm lỗi trước khi trả lời)
```

---

## 4. Mô hình 4: Hệ thống RAG có nguồn, đóng gói ngữ cảnh & biết từ chối

Thay vì đụng vào trọng số LLM mỗi khi tài liệu nội bộ thay đổi, **RAG** (Chặng 5 · Repo 02 & 05) tách rõ luồng lập chỉ mục và luồng truy vấn, kèm 2 chốt chặn quan trọng: **Kiểm Citation ID** và **Abstention (Từ chối khi thiếu bằng chứng)**:

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng
    participant App as RAG Service (FastAPI)
    participant Idx as Index / Vector Store
    participant LLM as LLM Generator

    Note over App,Idx: LUỒNG OFFLINE (Chạy khi tài liệu đổi → tạo index_fingerprint)
    App->>App: Ingest + Parser giữ nguyên bảng/đơn vị → Chunk + Overlap + Metadata ACL
    App->>Idx: Lập chỉ mục TF-IDF / Embedding (cùng 1 không gian vector!)

    Note over User,LLM: LUỒNG ONLINE (Mỗi câu hỏi — KHÔNG ingest/fit lại!)
    User->>App: "Phí cấp lại thẻ thành viên bị mất?"
    App->>Idx: Pre-filter quyền ACL → Hybrid Search (Lexical + Semantic) → Rerank
    Idx-->>App: Top-k ứng viên kèm điểm tương đồng
    App->>App: Lọc min_score + Greedy Context Packing trong budget
    alt Không có đoạn đủ ngưỡng
        App-->>User: Abstain có cấu trúc (HTTP 200, abstained=true)
    else Có Context (gắn khung untrusted_data + ID)
        App->>LLM: System (chỉ bám context + luật abstain) + Context đã đóng gói
        LLM-->>App: JSON {answer, citations, abstained}
        App->>App: Validate Schema + kiểm citation_id ∈ sent_context_ids
        App-->>User: Trả lời có nguồn + index_fingerprint (tách riêng lỗi provider 5xx!)
    end
```

- **Độ tương đồng Cosine:** $\cos(u, v) = \frac{u \cdot v}{\lVert u \rVert \lVert v \rVert}$. Nhớ rằng `score = 0.80` chỉ là độ gần tương đối — **không** có nghĩa câu trả lời chắc đúng 80%, và câu hỏi **gần miền không có đáp án** vẫn có thể vượt `min_score`!

---

## 5. Mô hình 5: Tool Calling an toàn

LLM **không bao giờ tự chạy code hay tự truy cập Database của bạn**. Toàn bộ quyền thực thi nằm ở **Server / Ứng dụng Python**:

```mermaid
sequenceDiagram
    autonumber
    actor User as Khách hàng
    participant App as Backend (Allowlist + Schema + Trusted Context)
    participant LLM as LLM Planner
    participant Tool as Tool Handler / SQLite

    User->>App: "Kiểm tra đơn ORD-901 và báo tổng doanh số"
    App->>LLM: Gửi yêu cầu + chỉ các Schema trong Step Allowlist
    LLM-->>App: JSON ĐỀ XUẤT {"tool": "lookup_order", "args": {"order_id": "ORD-901"}}
    Note over App: Handler CHƯA CHẠY! Server kiểm:<br/>1. Có trong Step Allowlist?<br/>2. Pydantic Schema (cấm trường thừa)?<br/>3. Tiêm Trusted Context (user_id / snapshot_path)?
    App->>Tool: Gọi hàm Python thật với Trusted Context
    Tool-->>App: Tool Result (bằng chứng cấu trúc xác định, ví dụ Decimal("91.45"))
    App->>LLM: Gửi Tool Result lại cho LLM diễn đạt
    LLM-->>App: Văn bản trả lời cuối cùng
    App->>App: Final Verification đối chiếu với Tool Result & DB
    App-->>User: Phản hồi đáng tin cậy
```

---

## 6. Mô hình 6: Bounded Agent, Durable Workflow & Giao dịch nguyên tử

Khi bài toán có nhiều bước và có **tác dụng ghi/công bố** (Chặng 6 · Repo 10), ta không để Agent chạy tự do vô hạn mà bọc nó trong **Workflow có trạng thái và các chốt chặn kỹ thuật cứng**:

```mermaid
flowchart TD
    S["Input Snapshot bất biến + Idempotency-Key"] --> B["Bounded Loop (max_turns · max_tool_calls · deadline)"]
    B -->|"Lỗi dữ liệu (trùng order_id)"| F["failed (không retry vô ích)"]
    B -->|"Lỗi tạm thời (503) hết retry"| BLK["blocked (giữ nguyên step_count → resume sau)"]
    B -->|"model_finished + Code Verification đạt"| REV{"awaiting_review<br/>(Duyệt đúng draft_hash & expected_version?)"}
    REV -- "Lệch version / hash" --> C409["409 Conflict (đọc lại state mới nhất)"]
    REV -- "Approve hợp lệ" --> TX["1 Transaction SQLite nguyên tử:<br/>INSERT publication + UPDATE completed + Outbox"]
    TX --> EXT["Worker gửi tác dụng ngoài<br/>(At-least-once + Idempotency Key phía nhận)"]
```

- **Phân biệt dứt điểm:** `Workflow cố định` (cho quy trình đã rõ luật như duyệt báo cáo/hoàn tiền) vs `Bounded Agent` (cho khám phá mở nhưng vẫn khóa Allowlist, Budget và không tự cấp quyền `publish`).
- **Tách Lock khỏi LLM Call:** Tuyệt đối không giữ khóa ghi SQLite trong lúc chờ gọi LLM nhiều giây; dùng khóa lạc quan `WHERE run_id = ? AND version = ?`.

---

## 7. Mô hình 7: Fine-tuning tiết kiệm với LoRA / QLoRA

Khi Prompt + RAG đã tối ưu nhưng bạn vẫn cần mô hình học sâu một **định dạng đầu ra, phong cách, ngôn ngữ chuyên ngành hoặc tác vụ hẹp** để chạy nhanh hơn trên model nhỏ (7B–14B):

```text
           Trọng số gốc W_0 (ĐÓNG BĂNG 100%, giữ nguyên tri thức nền)
                                 +
  ┌─────────────────────────────────────────────────────────────────┐
  │  Nhánh LoRA bổ sung: Ma trận A (d × r) × Ma trận B (r × d)      │
  │  Với r = 8..32 ➔ chỉ train ~0.1% – 1% tham số, file nặng ~50MB  │
  └─────────────────────────────────────────────────────────────────┘
```

- **QLoRA** kết hợp lượng tử hóa trọng số gốc xuống `4-bit (NF4)` trong lúc train nhánh LoRA ở `bfloat16`, giúp fine-tune model 8B–14B ngay trên 1 GPU tầm trung (~0.5 USD/giờ).
- **Nhớ kỹ:** Fine-tuning dạy **cách làm / phong cách**, **không** thay thế RAG cho tri thức thay đổi hằng ngày!

---

## 8. Mô hình 8: Tổng đài Voice AI 2 chiều & Ngắt lời tức thì

Kiến trúc thực tế đang chạy trong **Repo 11 (`projects/11-voice-support-agent` — Mây Voice)**:

```mermaid
flowchart LR
    MIC["Micro khách hàng"] -->|"WebRTC Audio (LiveKit)"| VAD["1. Silero VAD<br/>Phát hiện bắt đầu / kết thúc câu"]
    VAD -->|"Đang phát loa mà khách nói đè"| BI["Barge-in!<br/>Hủy audio đang phát tức thì"]
    VAD -->|"Kết thúc câu"| STT["2. STT (Whisper / Deepgram)<br/>Âm thanh → Chữ tiếng Việt"]
    STT --> CORE["3. DialogState + LLM + Tool DB<br/>(Tra đơn SQLite · Tạo phiếu chờ duyệt)"]
    CORE --> NORM["4. Chuẩn hóa văn bản đọc<br/>('anh/chị' → 'anh chị', đọc số tiền)"]
    NORM --> TTS["5. TTS (Edge-TTS / Streaming)<br/>Chữ → Giọng nói tổng đài"]
    TTS -->|"WebRTC Track"| SPK["Loa khách hàng"]
```

- **Chìa khóa mượt như tổng đài thật:** Streaming theo từng cụm câu nhỏ, tách `DialogState` bền vững khỏi lịch sử chat thô để bot không hỏi lại thông tin đã biết, và xử lý ngắt lời (**barge-in**) ngay khi VAD kích hoạt.

---

## 9. Mô hình 9: Phân tích Video & Webcam trực tiếp

Kiến trúc thị giác máy tính thời gian thực đang chạy trong **Repo 12 (`projects/12-video-analytics` — Mây Vision)**:

```mermaid
flowchart LR
    SRC["Video MP4 / RTSP / Webcam"] -->|"Frame BGR (OpenCV / WebSocket)"| DET{"1. Engine theo chế độ"}
    DET -- "Giao thông" --> TRF["YOLO11 + Tracker (ByteTrack)<br/>+ Ma trận Homography → đo km/h"]
    DET -- "An toàn ngã" --> POSE["YOLO11s-Pose (17 khớp xương)<br/>→ Góc thân & độ hạ hông → Cảnh báo ngã"]
    DET -- "Cảm xúc & Tuổi (Video & Webcam)" --> FACE["YuNet ONNX (tìm mặt)<br/>→ Tight Crop (pad=0.04) → HSEmotion & Age/Gender ONNX"]
    TRF & POSE & FACE --> AGG["2. Gom sự kiện, lưu lịch sử & vẽ overlay"]
    AGG --> UI["3. Trình phát kết quả / Live Webcam HUD"]
```

- **Bài học thực chiến từ Repo 12:** Tiền xử lý ảnh (**tight crop `pad_ratio=0.04`**, đúng thứ tự `RGB/BGR`, đúng `mean/std` của từng model ONNX) quyết định phần lớn độ chính xác, và chạy song song theo từng chế độ chuyên biệt giúp không bị xung đột logic giữa đếm xe nhanh, phát hiện ngã và đọc cảm xúc khuôn mặt.

---

## 10. Mô hình 10: Quan sát, Giám sát Drift & Vòng lặp cải thiện

Đưa model lên production chỉ là **điểm bắt đầu**, không phải điểm kết thúc (xem **Repo 08 AIOps** & **Repo 09 Drift Monitor**):

```mermaid
flowchart LR
    PROD["Hệ thống AI Production"] --> OBS["1. Observability<br/>Trace từng bước · Latency p95 · Chi phí token · Error rate"]
    OBS --> DRIFT["2. Drift & Anomaly Monitor<br/>PSI / KS đầu vào · Tỷ lệ Abstain · Tỷ lệ Fallback"]
    DRIFT --> ERR["3. Error Analysis theo lát cắt<br/>Đọc ca sai thật trên tập mẫu đủ cỡ n"]
    ERR --> FIX["4. Sửa đúng gốc (Upstream first)<br/>Parser / Data / Feature / Prompt / Model"]
    FIX --> EVAL["5. Chấm lại Gold Eval & Test tự động<br/>Chỉ phát hành khi vượt mốc cũ!"]
    EVAL --> PROD
```

---

## Tóm tắt nhanh: Chọn kiến trúc hoạt động nào cho bài toán nào?

| Bài toán thực tế | Kiến trúc hoạt động phù hợp | Xem thực hành ở đâu? |
| --- | --- | --- |
| Dự báo số, phân loại dữ liệu bảng, phát hiện bất thường log | **Mô hình 1 & 10** (ML Pipeline + Drift Monitor) | Chặng 3 · Repo 08, 09 |
| Phân loại ảnh, đếm xe/tốc độ, phát hiện ngã, webcam cảm xúc | **Mô hình 1 & 9** (CNN / Edge CV + ONNX + WebSocket) | Chặng 4 · Repo 04, 12 |
| Hỏi đáp tài liệu nội bộ có nguồn & biết từ chối | **Mô hình 2 & 4** (RAG + Hybrid Search + Abstention) | Chặng 5 · Repo 02, 05 |
| Trợ lý thao tác nghiệp vụ, duyệt báo cáo/khiếu nại | **Mô hình 5 & 6** (Tool Calling + Durable Workflow + HITL) | Chặng 6 · Repo 10 |
| Tổng đài AI đàm thoại 2 chiều thời gian thực | **Mô hình 8** (WebRTC/LiveKit + VAD + STT + LLM + TTS) | Repo 11 |
| Chuyên biệt hóa văn phong/format cho model tự host | **Mô hình 7** (LoRA / QLoRA) | Chặng 5 & Sổ tay thuật ngữ |
