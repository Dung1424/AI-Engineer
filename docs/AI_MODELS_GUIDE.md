# BẢN ĐỒ CÁC MÔ HÌNH AI THỰC CHIẾN (AI MODELS LANDSCAPE & PLAYBOOK)

> **Mục tiêu tài liệu:** Kết nối toàn bộ kiến thức từ Chặng 1–6 (ML cổ điển, Deep Learning, LLM/RAG, Voice AI, Computer Vision, Bounded Agents) vào **bản đồ các họ mô hình thực tế** đang chạy trong sản phẩm doanh nghiệp và trong **12 Repo AI** của lộ trình này.

---

## MỤC LỤC

1. [Bức tranh tổng thể: Dàn nhạc mô hình trong hệ thống AI thực tế](#1-bức-tranh-tổng-thể-dàn-nhạc-mô-hình-trong-hệ-thống-ai-thực-tế)
2. [Nhóm 1 — Classical ML cho dữ liệu bảng, bất thường & drift](#2-nhóm-1--classical-ml-cho-dữ-liệu-bảng-bất-thường--drift)
3. [Nhóm 2 — Frontier & Fast LLM (Cloud API)](#3-nhóm-2--frontier--fast-llm-cloud-api)
4. [Nhóm 3 — Reasoning Models (Mô hình tư duy sâu)](#4-nhóm-3--reasoning-models-mô-hình-tư-duy-sâu)
5. [Nhóm 4 — Open-Weight Models (Tự host & Fine-tune)](#5-nhóm-4--open-weight-models-tự-host--fine-tune)
6. [Nhóm 5 — Chuyên dụng cho RAG (Embedding, Reranker, Document AI)](#6-nhóm-5--chuyên-dụng-cho-rag-embedding-reranker-document-ai)
7. [Nhóm 6 — Computer Vision & Video Analytics (Edge / ONNX)](#7-nhóm-6--computer-vision--video-analytics-edge--onnx)
8. [Nhóm 7 — Real-time Voice AI Stack (VAD, STT, TTS, WebRTC)](#8-nhóm-7--real-time-voice-ai-stack-vad-stt-tts-webrtc)
9. [Bảng so sánh tổng hợp & Ánh xạ vào 12 Repo AI](#9-bảng-so-sánh-tổng-hợp--ánh-xạ-vào-12-repo-ai)
10. [Playbook chọn mô hình cho AI Engineer](#10-playbook-chọn-mô-hình-cho-ai-engineer)

---

## 1. Bức tranh tổng thể: Dàn nhạc mô hình trong hệ thống AI thực tế

Một hiểu lầm rất phổ biến là nghĩ *"ứng dụng AI chỉ cần gọi 1 con LLM to nhất là giải quyết hết"*. Trên thực tế sản xuất, hệ thống hiệu quả luôn là **sự phối hợp nhiều mô hình chuyên biệt** để tối ưu cả độ chính xác, độ trễ và chi phí:

```mermaid
flowchart TD
    User["Người dùng (Chat / Voice / Camera / Sự kiện)"] --> Cache{"1. Cache & ACL Filter<br/>Đã có câu hỏi tương tự cùng quyền?"}
    Cache -- "Hit (<10ms, 0 USD)" --> Out["Trả kết quả ngay"]
    Cache -- "Miss" --> Spec{"2. Tầng Chuyên biệt theo đầu vào"}
    Spec -- "Văn bản / RAG" --> Ret["Embedding (BGE-M3) + BM25<br/>→ Reranker → Context Packing"]
    Spec -- "Giọng nói" --> Voice["Silero VAD → STT (Whisper/Deepgram)<br/>→ DialogState → TTS Streaming"]
    Spec -- "Ảnh / Video" --> CV["YOLO11 / YuNet → Tracker / Pose<br/>→ ONNX Classifier (HSEmotion)"]
    Spec -- "Dữ liệu bảng / Log" --> ML["scikit-learn / LightGBM / IsolationForest<br/>(nhanh <5ms, không cần LLM!)"]
    Ret & Voice --> Router{"3. Model Router<br/>Dễ hay phức tạp?"}
    Router -- "Phân loại / Tóm tắt / JSON nhanh" --> Fast["Fast LLM<br/>(Gemini Flash / GPT-4.1-mini / Haiku)"]
    Router -- "Code / Agent / Suy luận sâu" --> Smart["Frontier / Reasoning LLM<br/>(Claude Sonnet / Gemini Pro / DeepSeek-R1 / o3)"]
    Fast & Smart --> Guard["4. Code Guardrails & Verification<br/>Pydantic Schema · Citation ID · Allowlist · Decimal"]
    CV & ML --> Guard
    Guard --> Out
```

---

## 2. Nhóm 1 — Classical ML cho dữ liệu bảng, bất thường & drift

**Đừng dùng LLM cho bài toán dữ liệu bảng (CSV, SQL, log số)!** Với dữ liệu có cấu trúc, ML truyền thống nhanh hơn hàng nghìn lần, rẻ gần như bằng 0 và giải thích được từng đặc trưng:

| Dòng mô hình | Đại diện tiêu biểu | Khi nào chọn? | Liên hệ lộ trình |
| --- | --- | --- | --- |
| **Tuyến tính & Regularized** | `LogisticRegression`, `Ridge`, `Lasso` | Baseline đầu tiên bắt buộc; dữ liệu ít–vừa, cần xác suất hiệu chuẩn & giải thích trọng số | Chặng 3 · Phần 03–04 |
| **Cây & Gradient Boosting** | `RandomForest`, `HistGradientBoosting`, **LightGBM**, **XGBoost**, **CatBoost** | **Vua của dữ liệu bảng** (dự đoán churn, rủi ro tín dụng, dự báo nhu cầu, ticket SLA) | Chặng 3 · Phần 05 & 08 |
| **Phát hiện bất thường & Gom cụm** | `IsolationForest`, `DBSCAN`, `KMeans`, `PCA` | Không có nhãn lỗi sẵn (log server, giao dịch dị biệt, gom cụm embedding) | Chặng 3 · Phần 07 · Repo 08 |
| **Giám sát Drift thống kê** | `PSI`, `KS-test`, `Wasserstein` | Theo dõi phân phối dữ liệu live có trôi so với tập train hay không | Repo 09 (`09-ml-drift-monitor`) |

---

## 3. Nhóm 2 — Frontier & Fast LLM (Cloud API)

Các mô hình nền tảng đầu bảng vận hành qua Cloud API (trả tiền theo token input/output). Trong sản xuất, kỹ sư luôn tách rõ **2 phân khúc: Frontier (thông minh nhất)** và **Fast/Mini (nhanh, rẻ gấp 10–30 lần)**:

| Hệ sinh thái | Dòng mạnh (Frontier) | Dòng nhanh & rẻ (Fast) | Điểm nổi bật thực chiến |
| --- | --- | --- | --- |
| **Google Gemini** | Gemini 2.5 Pro | Gemini 2.5 Flash / Flash-Lite | **Context Window cực lớn (1M–2M tokens)**, đa phương thức bản địa (đọc PDF, ảnh, audio, video trực tiếp), hỗ trợ Context Caching giảm sâu chi phí |
| **Anthropic Claude** | Claude Sonnet / Opus (3.7 / 4) | Claude Haiku | Cực mạnh về **viết code sạch, Agent, Tool Calling, tuân thủ ràng buộc Prompt/JSON**, đi đầu về chuẩn **MCP** |
| **OpenAI GPT** | GPT-4.1 / GPT-4o | GPT-4.1-mini / GPT-4o-mini | Hệ sinh thái công cụ & Structured Outputs rất hoàn thiện, độ ổn định cao, dễ tích hợp nhanh |

**Nguyên tắc chi phí:** Trong 80% tác vụ ứng dụng (phân loại ý định, tóm tắt, trích xuất JSON từ văn bản sạch, RAG câu hỏi đơn giản), dòng **Fast/Mini** đạt chất lượng rất sát Frontier nhưng rẻ hơn 10–25 lần và độ trễ thấp hơn nhiều!

---

## 4. Nhóm 3 — Reasoning Models (Mô hình tư duy sâu)

Khác với LLM chuẩn trả lời ngay lập tức, **Reasoning Models** dùng thêm token để **"suy nghĩ ngầm / tự phản biện" (Chain-of-Thought + Reinforcement Learning / GRPO)** trước khi chốt kết quả:

```text
Prompt ➔ [Suy luận nháp: Thử hướng A → Kiểm tra ngoại lệ → Sửa sai → Thử hướng B] ➔ Câu trả lời cuối
```

- **DeepSeek-R1** (và các bản distilled 7B/14B/32B): bước ngoặt mã nguồn mở dùng **GRPO**, chứng minh năng lực suy luận toán/code/logic có thể mở trọng số để tự host.
- **OpenAI o3 / o4-mini**, **Gemini 2.5 Pro (Thinking)**, **Claude Extended Thinking**: cho phép điều chỉnh mức độ suy luận (*reasoning effort / thinking budget*) tùy độ khó bài toán.
- **Khi nào KHÔNG nên dùng Reasoning Model?** Không dùng cho tổng đài thoại real-time (độ trễ đầu tiên quá lâu!) hay tác vụ tra cứu đơn giản — chỉ dùng cho **toán học, lập trình phức tạp, kiểm toán hợp đồng/chính sách nhiều tầng, lập kế hoạch đa bước**.

---

## 5. Nhóm 4 — Open-Weight Models (Tự host & Fine-tune)

Cho phép tải trọng số về tự chạy (qua **Ollama**, **vLLM**, **llama.cpp**, **SGLang**) hoặc gọi qua nhà cung cấp chi phí thấp (Cloudflare Workers AI, Groq, Together, Fireworks):

| Dòng Open-Weight | Cỡ tham số phổ biến | Điểm mạnh thực chiến |
| --- | --- | --- |
| **Alibaba Qwen (Qwen 2.5 / Qwen 3 / Qwen-Coder)** | 4B, 7B/8B, 14B, 32B, 72B (và MoE) | **Xuất sắc hàng đầu về tiếng Việt**, tokenizer gọn tiết kiệm token tiếng Việt có dấu; bản Coder cực mạnh |
| **Meta Llama (Llama 3.1 / 3.3 / 4)** | 8B, 70B (và kiến trúc MoE mới) | Hệ sinh thái hỗ trợ rộng nhất thế giới; chuẩn mực phổ biến cho fine-tuning **LoRA/QLoRA** và chạy Cloudflare AI (Repo 10–11) |
| **Google Gemma (Gemma 2 / Gemma 3)** | 2B, 4B, 12B, 27B | Gọn nhẹ, chạy mượt trên máy cá nhân / 1 GPU, hỗ trợ đa phương thức (ảnh + chữ) |
| **DeepSeek (V3 / R1)** | MoE 671B (kích hoạt ~37B/token) & bản Distill | Hiệu năng trên chi phí cực cao nhờ kiến trúc **MoE (Mixture of Experts)** và MLA |
| **Mistral / Mixtral** | 7B, 8x7B, Small 24B | Tốc độ suy luận cao, tiên phong kiến trúc MoE thực tế |

---

## 6. Nhóm 5 — Chuyên dụng cho RAG (Embedding, Reranker, Document AI)

Một hệ thống RAG mạnh không dựa vào mỗi LLM, mà dựa vào bộ 3 mô hình phụ trợ siêu nhẹ:

| Vai trò | Mô hình tiêu biểu | Ghi chú triển khai |
| --- | --- | --- |
| **Baseline từ khóa** | `TF-IDF`, `BM25` | Chạy CPU tức thì, bắt chính xác mã đơn (`ORD-901`), mã lỗi, tên riêng (Chặng 5) |
| **Embedding đa ngôn ngữ** | **BGE-M3** (local/free), `text-embedding-3-small/large`, `gemini-embedding`, `nomic-embed-text` | **BGE-M3** hỗ trợ tiếng Việt xuất sắc và hỗ trợ cả Dense + Sparse trong 1 model |
| **Cross-Encoder Reranker** | **BGE-Reranker-v2-m3**, **Cohere Rerank v3** | Chấm sâu cặp `(Query, Chunk)` trên Top-20 để lọc ra Top-3 chuẩn nhất |
| **Document Parsing / OCR** | `Docling`, `PaddleOCR`, `ColPali`, Vision LLM (Gemini Flash) | Đọc PDF scan, giữ nguyên cấu trúc bảng biểu & đơn vị (Repo 03) |

> **Luật bắt buộc:** Đổi Embedding model là phải **Reindex toàn bộ kho tài liệu** và **hiệu chỉnh lại ngưỡng `min_score` trên tập `dev`** — tuyệt đối không trộn vector của hai model khác nhau dù cùng số chiều!

---

## 7. Nhóm 6 — Computer Vision & Video Analytics (Edge / ONNX)

Không phải bài toán ảnh/video nào cũng gửi từng khung hình lên Cloud Vision LLM (vừa tốn hàng trăm USD/giờ vừa trễ 2–5 giây!). Video thời gian thực luôn dùng **mô hình CV chuyên dụng chạy cục bộ qua ONNX Runtime / PyTorch MPS / TensorRT**:

| Nhiệm vụ Thị giác | Mô hình tiêu biểu | Đặc điểm & Ứng dụng trong kho |
| --- | --- | --- |
| **Phân loại ảnh đơn** | `ResNet18`, `EfficientNet-B0`, `TinyCNN` | Phân loại ảnh sản phẩm, chữ số viết tay (Chặng 4 · Repo 04) |
| **Phát hiện vật thể (Detection)** | **YOLO11 (n/s/m)**, `RT-DETR` | Đếm xe, đếm người, đo tốc độ kết hợp **Homography** (Repo 12) |
| **Ước lượng tư thế (Pose)** | **YOLO11s-Pose** | Trích xuất 17 khớp xương cơ thể → phát hiện ngã đột ngột (`fall_safety`, Repo 12) |
| **Phát hiện mặt siêu nhẹ** | **YuNet (ONNX)** | Tốc độ cực nhanh trên CPU (~5–15ms/frame), chạy mượt Webcam trực tiếp (Repo 12) |
| **Cảm xúc & Tuổi / Giới tính** | **HSEmotion (EfficientNet ONNX)**, `Age/Gender ONNX` | Phân tích biểu cảm nhiều khuôn mặt đồng thời (yêu cầu cắt sát khuôn mặt `tight crop`) |
| **Phân vùng (Segmentation)** | `SAM 2`, `YOLO11-Seg` | Tạo mặt nạ nhãn từng pixel để tách nền, đo diện tích lỗi bề mặt |

---

## 8. Nhóm 7 — Real-time Voice AI Stack (VAD, STT, TTS, WebRTC)

Một tổng đài AI nói chuyện tự nhiên (độ trễ mục tiêu dưới `800–1200ms`, hỗ trợ ngắt lời **Barge-in**) là sự lắp ghép chính xác của **4 mảnh ghép**:

| Tầng trong chuỗi thoại | Mô hình / Công nghệ tiêu biểu | Vai trò thực tế (xem Repo 11 — Mây Voice) |
| --- | --- | --- |
| **1. Truyền tải âm thanh** | **WebRTC (LiveKit / Pipecat)** | Kênh âm thanh 2 chiều độ trễ cực thấp + khử vọng loa (AEC), thay thế HTTP gửi từng file nặng nề |
| **2. VAD (Phát hiện giọng nói)** | **Silero VAD** | Phân biệt tiếng người nói thật vs tiếng ồn nền, phát hiện lúc khách dừng câu và lúc khách **ngắt lời (barge-in)** |
| **3. STT (Speech-to-Text)** | **Whisper (large-v3 / turbo)**, **Deepgram Nova** | Chuyển âm thanh thành văn bản tiếng Việt có dấu |
| **4. TTS (Text-to-Speech)** | **Edge-TTS (Hoài My / Nam Minh)**, **ElevenLabs**, **Azure / FPT.AI** | Tổng hợp giọng tổng đài tự nhiên, cần lớp chuẩn hóa văn bản đọc (ví dụ đổi `anh/chị` → `anh chị`) |

---

## 9. Bảng so sánh tổng hợp & Ánh xạ vào 12 Repo AI

| Phân khúc | Đại diện tiêu biểu | Độ trễ điển hình | Chi phí tương đối | Đang dùng ở Repo nào? |
| --- | --- | --- | --- | --- |
| **Classical ML & Stats** | `scikit-learn`, LightGBM, `IsolationForest` | `< 5 ms` | ~0 USD (CPU) | Chặng 3, Repo 08 (AIOps), Repo 09 (Drift) |
| **Edge CV (ONNX / YOLO)** | YOLO11-Pose, YuNet, HSEmotion | `10 – 60 ms/frame` | ~0 USD (Local CPU/MPS) | Chặng 4, Repo 04 (Image), Repo 12 (Mây Vision) |
| **RAG Retrieval Stack** | TF-IDF, BGE-M3, Reranker | `5 – 50 ms` | Rất thấp / 0 USD | Chặng 5, Repo 02 (RAG), Repo 05 (Search) |
| **Fast LLM (Cloud / Edge)** | Gemini Flash, GPT-4.1-mini, Llama-3.1-8B | `0.3 – 1.5 s` | Thấp (~0.1 – 0.4 USD / 1M tok) | Repo 01, 03, 06, 07, 10, 11 |
| **Frontier / Reasoning LLM** | Claude Sonnet, Gemini Pro, DeepSeek-R1, o3 | `1.5 – 15+ s` | Trung bình – Cao | Tác vụ suy luận sâu, sinh code, audit |
| **Voice Stack (VAD+STT+TTS)** | Silero VAD + Whisper + Edge-TTS + LiveKit | `< 1.5 s` (streaming) | 0 USD (local) đến trung bình | Repo 11 (Mây Voice) |

---

## 10. Playbook chọn mô hình cho AI Engineer

Khi nhận một bài toán mới, đi đúng qua **5 câu hỏi loại trừ** sau thay vì mặc định gọi LLM đắt nhất:

```text
[1. Bài toán là dữ liệu bảng (CSV/SQL), phát hiện bất thường số hay phân tích video 30 FPS?]
    ├── Có  ➔ Dùng Classical ML (LightGBM / IsolationForest) hoặc Edge CV (YOLO11 / ONNX). KHÔNG ép dùng LLM!
    └── Không ➔ Sang câu hỏi 2.

[2. Dữ liệu có bắt buộc ở lại nội bộ (on-premise / bảo mật tuyệt đối) không?]
    ├── Có  ➔ Dùng Open-Weight tự host bằng vLLM / Ollama (Qwen 2.5/3 cho tiếng Việt, Llama 3.3, BGE-M3).
    └── Không ➔ Sang câu hỏi 3.

[3. Yêu cầu độ trễ thời gian thực (< 1 giây, như tổng đài thoại)?]
    ├── Có  ➔ Dùng Fast LLM (Flash / Mini / Llama 8B–70B tốc độ cao) + Streaming STT/TTS qua WebRTC; TRÁNH Reasoning Model chậm!
    └── Không ➔ Sang câu hỏi 4.

[4. Bài toán cần suy luận logic sâu, viết code phức tạp hay làm Agent nhiều bước?]
    ├── Có  ➔ Frontier / Reasoning Model (Claude Sonnet, Gemini Pro, DeepSeek-R1, o3) + Allowlist & Verification bằng code.
    └── Không ➔ Dùng Fast LLM (Gemini Flash / GPT-4.1-mini) để tiết kiệm 85–95% chi phí.

[5. Có cần trả lời dựa trên tài liệu nội bộ hay cập nhật thường xuyên?]
    └── Luôn tách tầng RAG: Baseline TF-IDF/BM25 + Embedding (BGE-M3) + Reranker + Kiểm Citation & Abstention.
```

> **Liên kết chéo:** Xem chi tiết dữ liệu đi qua từng tầng như thế nào tại [Cách hệ thống AI hoạt động](./AI_OPERATING_MODELS.md) và tra nhanh mọi từ khóa tại [Sổ tay thuật ngữ AI Engineer](./GLOSSARY.md).
