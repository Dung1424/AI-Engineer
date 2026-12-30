# Học AI Engineer từng chặng

Bắt đầu ở **[Chặng 1 Python và dữ liệu](01-python-and-data/README.md)**. Mỗi chặng có thư mục riêng, đánh số theo lộ trình 36 tuần trong bản Word.

**Học qua giao diện:** [AI Path — Không gian học bằng Vue](learning-app/README.md) hiển thị đầy đủ bảy chặng (214 bài học), 7 khu thực nghiệm tương tác, tab Luyện tập trắc nghiệm & phỏng vấn, bộ Flashcard ôn tập, chế độ nền tối (Dark Mode) và bảng điều khiển 15 repo ứng dụng kèm mô phỏng luồng hoạt động trực quan. Chạy local ở `http://127.0.0.1:5176/`, có tìm kiếm, ghi chú, bài đã lưu và tiến độ cá nhân.

## Lộ trình đang học

| Chặng | Thư mục | Tuần dự kiến |
| --- | --- | --- |
| 1 | [Python và dữ liệu](01-python-and-data/README.md) | 1–4 |
| 2 | [Toán phục vụ AI](02-math-for-ai/README.md) | 5–10, linh hoạt theo nền tảng |
| 3 | [Machine Learning](03-machine-learning/README.md) | 11–16 |
| 4 | [Deep Learning](04-deep-learning/README.md) | 17–22 |
| 5 | [LLM và RAG](05-llm-and-rag/README.md) | 23–28 |
| 6 | [Công cụ và workflow](06-tools-and-workflows/README.md) | 29–32 |
| 7 | [Triển khai Production & MLOps](07-deployment-and-mlops/README.md) | 33–36 |
| Tiếp theo | [Các repo ứng dụng AI](projects/README.md) | Học lần lượt theo project |

Chặng 1–7 đã có đầy đủ bài đọc, ví dụ Python chạy được, bài tự làm, đáp án ẩn dạng Active Recall và khu mô phỏng tương tác. Song song đó là 15 repo ứng dụng AI hoàn chỉnh chạy local có giao diện.

**Đang học [repo 15 — AI Tự động hóa Trình duyệt Chrome / Cốc Cốc (Mây Pilot)](projects/15-browser-agent/README.md):** điều khiển trực tiếp Google Chrome hoặc Cốc Cốc cài sẵn trên máy (0MB tải thêm, hồ sơ tạm cách ly) theo vòng lặp `Observe (Set-of-Mark [1..N] + PNG) → Think (Multimodal Vision Gemini / Llama 4 / Ollama + Smart Heuristic) → Safety Guard (URL/SSRF Firewall + Tiếp quản CAPTCHA/Đăng nhập thủ công + HITL khoanh đỏ + URL Grounding chống 404) → Act`, hỗ trợ giữ nguyên cửa sổ khi xong để tương tác trực tiếp trên giỏ hàng, Web Sandbox (`Mây Shop` & `Mây Portal`), Step Replay, xuất JSON/CSV và Golden Eval 4/4; FastAPI `8025`, Vue `5190`. Xem [kiến trúc](projects/15-browser-agent/docs/ARCHITECTURE.md), [API](projects/15-browser-agent/docs/API.md) và [kế hoạch triển khai](projects/15-browser-agent/docs/IMPLEMENTATION_PLAN.md).

[Repo 14 — Nghiên cứu Sâu Đa Tác Nhân (Mây Research · Mini Anthropic Orchestrator–Worker)](projects/14-multi-agent-research/README.md): Lead Orchestrator (70B) tự đánh giá độ khó đẻ động 2–5 Subagent, dừng ở cổng duyệt kế hoạch HITL, thả Subagent chạy song song nén ngữ cảnh cô lập (Worker 8B + DuckDuckGo/Bing + SSRF Firewall), đẻ nhánh bổ sung `SA-FOLLOWUP` và chốt bằng Citation Verifier (0 AI) tự mở `T-FIX`; FastAPI `8024`, Vue `5189`.

[Repo 13 — AI Code Reviewer, Security & OSV CVE Auditor (Mây Guard)](projects/13-code-reviewer/README.md): kiến trúc lai 4 tầng đa ngôn ngữ (33+ đuôi file), chọn thư mục dự án tức thì bằng `showDirectoryPicker` (tự bỏ `node_modules`/`.git`/`.output`/`public/`/`tests/` và file minified) + kéo thả `.zip` / link GitHub / JSON Bundle vượt trần 1.000 file, AST Blast Radius $O(N)$ trong RAM, 16 nhóm luật tĩnh 0 AI + Python AST nhiều dòng + tra CVE thư viện thật qua **OSV.dev** (8 loại manifest), **Model Routing Cloudflare** (`Qwen2.5-Coder 32B` 4 lô song song soi lỗi IDOR/Race Condition + `Llama 3.3 70B` viết Tổng quan), Grounding Verifier chống lỗi ảo, Golden Benchmark 6/6, CLI CI/CD & MCP Server JSON-RPC 2.0; FastAPI `8023`, Vue `5187`.

[Repo 12 — Phân tích Video & Giám sát Khu vực AI (Mây Vision)](projects/12-video-analytics/README.md): nhận diện & bám vết đa đối tượng bằng **YOLO11n + ByteTrack** và **Motion Centroid Tracker**, vẽ trực tiếp **Vùng cấm (ROI Polygon)** & **Vạch đếm 2 chiều (In/Out)** trên HTML5 Canvas, lọc báo động giả theo *Dwell Time* & *Cooldown*, cắt ảnh bằng chứng JPEG, xuất video overlay H.264 tua theo sự kiện và tóm tắt Cloudflare AI; FastAPI `8022`, Vue `5186`.

[Repo 11 — Tổng đài AI đàm thoại 2 chiều (Mây Voice)](projects/11-voice-agent/README.md): đàm thoại 2 chiều thời gian thực qua **LiveKit WebRTC** (`7880`), **Silero VAD** phía máy chủ ngắt lời tức thì, **Cloudflare Whisper v3 Turbo** + **Llama 3.3 70B** Zero-Regex NLU, xác nhận bằng lời, chống bịa đặt và Google Neural TTS streaming; FastAPI `8020`, Vue `5185`.

[Repo 10 — Agent thực hiện công việc](projects/10-task-agent/README.md): Order Support & Refund/Action Agent xử lý khiếu nại & đơn hàng có nguồn, kho đơn SQLite, 8 công cụ Cloudflare AI, điểm dừng duyệt sửa song song, checkpoint và biên nhận nguyên tử; cổng 8019/5184.

[Repo 09 — Dự đoán và phát hiện bất thường](projects/09-prediction-anomaly/README.md) có Random Forest/Isolation Forest, split thời gian, so baseline, kiểm cảnh báo và dự đoán theo model đã lưu; cổng 8018/5183. Dữ liệu mô phỏng minh họa cả ca tốt và thất bại khi cơ chế dữ liệu thay đổi.

[Repo 08 — Phân tích CSV và báo cáo có nguồn](projects/08-csv-reporting/README.md) dùng Go kiểm dữ liệu, lọc/nhóm và tính bằng số hữu tỷ, snapshot gắn dòng nguồn, nhận xét theo fact và xuất CSV/JSON; SQLite, API 8017, Vue 5182. Mẫu nhận xét chạy local; Ollama chỉ có adapter chưa inference thật.

[Repo 07 — Xử lý cuộc gọi có nguồn](projects/07-call-processing/README.md) dùng FFmpeg/Whisper local, hiệu chỉnh theo phiên bản, ghi chú dẫn nguồn và nghe lại để đối chiếu; cổng 8016/5181. Ollama tùy chọn chưa inference thật.

[Repo 06 — Hệ thống gợi ý có giải thích](projects/06-recommendation-system/README.md) có hồ sơ xem/thích/ẩn, 4 baseline, giải thích thành phần điểm và đánh giá trên dữ liệu mô phỏng; cổng 8015/5180.

[Repo 05 — Tìm kiếm văn bản và ảnh](projects/05-semantic-search/README.md) có MiniLM/OpenCLIP chạy local, chỉ mục có phiên bản, cosine và nguồn đối chiếu; cổng 8014/5179.

[Repo 04 — Phân loại và duyệt ảnh](projects/04-image-classification-moderation/README.md) có model PyTorch/MobileNetV3, kiểm chất lượng ảnh, duyệt có lý do và lịch sử/snapshot; cổng 8013/5178. Adapter NSFW tùy chọn chưa bật.

[Repo 03 — Đọc hóa đơn và hợp đồng](projects/03-document-extraction/README.md) có trích trường theo nhãn kèm nguồn, đối chiếu, kiểm tổng tiền/ngày, xác nhận và xuất JSON; cổng 8012/5177. OCR có adapter, chưa tải được model trong lần kiểm trước.

[Repo 02 — Hỏi đáp tài liệu có nguồn](projects/02-document-rag/README.md) đã có kho TXT/MD/PDF có chữ, chỉ mục, retrieval, nguồn đối chiếu và baseline TF-IDF + trích đoạn chạy local; adapter E5/Ollama cần cấu hình/model riêng.

[Repo 01 — Chatbot chăm sóc khách hàng](projects/01-customer-support-chatbot/README.md) đã có bản local với hội thoại, tool chính sách/đơn hàng, nguồn đối chiếu và ticket. Mỗi repo có môi trường, cổng và database riêng.

[Chặng 6 Tool và workflow](06-tools-and-workflows/README.md) có 32 bài, 64 câu luyện và project báo cáo có state/retry/chống trùng để ôn cơ chế điều phối trước khi làm agent ứng dụng.

[Chặng 5 LLM và RAG](05-llm-and-rag/README.md) có 32 bài, 64 câu luyện và project hỏi đáp tài liệu có nguồn để ôn gọi model, embeddings, truy xuất và đánh giá trước khi sang điều phối tool.

[Chặng 4 Deep Learning](04-deep-learning/README.md) có 40 bài, 80 câu luyện và project CNN/API để ôn tensor, gradient, train/eval và checkpoint trước khi đọc Transformer.

[Chặng 3 Machine Learning](03-machine-learning/README.md) có 41 bài, 82 câu luyện và project pipeline/API để ôn split, baseline, metric và lựa chọn model trước khi sang mạng nơ ron.

Nếu cần ôn, [Chặng 2 Toán phục vụ AI](02-math-for-ai/README.md) có 6 phần, 34 bài nhỏ và 68 câu luyện. Mỗi bài ML chỉ ra khái niệm cần dùng; không cần học thuộc hết toán nâng cao trước khi thử model đầu tiên.

Phần Python có thêm [project CRUD với API và giao diện](01-python-and-data/07-crud-web-app/README.md), dùng FastAPI, SQLAlchemy và SQLite; backend được tách các lớp để học luồng xử lý một yêu cầu.

## Bắt đầu buổi học đầu tiên

Mở [00 Chuẩn bị môi trường](01-python-and-data/00-setup/README.md), thực hiện các lệnh rồi sang [01 Python cơ bản](01-python-and-data/01-python-basics/README.md). Đọc một bài, chạy ví dụ, tự làm và kiểm tra trước khi chuyển bài.

## Tài liệu tham khảo

Các cẩm nang tổng hợp trong `docs/` (đọc trực tiếp tại mục **Kho kiến thức** trên App học):
- [Bản đồ các mô hình AI](docs/AI_MODELS_GUIDE.md)
- [Cách hệ thống AI hoạt động](docs/AI_OPERATING_MODELS.md)
- [Sổ tay thuật ngữ AI Engineer](docs/GLOSSARY.md)
- [Lộ trình AI Engineer mở rộng](docs/AI%20Engineer%20Roadmap.md)
- [Chi phí, Độ trễ & Chọn Stack AI](docs/AI_COST_LATENCY_STACK.md)
- [Cẩm nang Gỡ lỗi Hệ thống AI](docs/AI_DEBUGGING_PLAYBOOK.md)
- [Đánh giá & Bảo mật Hệ thống AI](docs/AI_EVAL_AND_SECURITY.md)
