# Các repo ứng dụng AI

Sau chặng 1–6, chuyển sang xây ứng dụng thực tế. Theo lựa chọn hiện tại, tạm dừng giáo trình chặng 7, tập trung từng repo có backend, giao diện, dữ liệu, kiểm thử và hướng dẫn đọc kiến trúc. Chạy local, chưa thêm Docker hoặc hạ tầng.

| Thứ tự | Repo / hướng ứng dụng | Công nghệ xử lý | Trạng thái |
| --- | --- | --- | --- |
| 01 | [customer-support-chatbot](01-customer-support-chatbot/README.md) | Python, Ollama, tool chính sách/đơn hàng | Đã triển khai bản local |
| 02 | [document-rag — Hỏi đáp tài liệu có nguồn](02-document-rag/README.md) | Python, TF-IDF; adapter E5 và Ollama; Vue 3 | Đã triển khai bản local, baseline chạy được |
| 03 | [document-extraction — Đọc hóa đơn/hợp đồng](03-document-extraction/README.md) | Python, pypdf, adapter PaddleOCR; Vue 3 | Đã triển khai local; OCR chưa có model để kiểm thực tế |
| 04 | [image-classification-moderation — Phân loại và duyệt ảnh](04-image-classification-moderation/README.md) | Python, PyTorch/MobileNetV3, Vue 3 | Đã chạy model phân loại local, kiểm chất lượng và duyệt thủ công; NSFW tùy chọn chưa bật |
| 05 | [semantic-search — Tìm kiếm văn bản/ảnh & Visual Search đa tầng](05-semantic-search/README.md) | MiniLM 384d, Multi-Region OpenCLIP 512d, HSV/dHash, VLM Re-rank, Vue 3 | Đã chạy local 2 luồng Offline/Online 3 tầng (18 ảnh đa chủ đề, Google Lens Crop, Multisearch, Query Expansion, Dual-Space CLIP+MiniLM, VLM Re-rank) |
| 06 | [recommendation-system — Hệ thống gợi ý](06-recommendation-system/README.md) | pandas, scikit-learn, Vue 3 | Đã triển khai local; 4 baseline, feedback, bằng chứng điểm và đánh giá thời gian trên dữ liệu mô phỏng |
| 07 | [call-processing — Xử lý cuộc gọi](07-call-processing/README.md) | FFmpeg, Whisper base, TF-IDF; adapter Ollama, Vue 3 | Đã chạy ASR và baseline local; phiên bản nguồn, đối chiếu và lịch sử; Ollama chưa inference thật |
| 08 | [csv-reporting — Phân tích CSV và báo cáo](08-csv-reporting/README.md) | Go, SQLite, Vue 3; adapter Ollama | Đã chạy local: số hữu tỷ, filter/nhóm, nguồn từng dòng, snapshot, nhận xét mẫu và export; Ollama chưa inference thật |
| 09 | [prediction-anomaly — Dự đoán và phát hiện bất thường](09-prediction-anomaly/README.md) | Python, scikit-learn, SQLite, Vue 3 | Đã train/infer thật local; baseline/RF, Isolation Forest, split thời gian và đối chiếu trên dữ liệu mô phỏng |
| 10 | [task-agent — Agent thực hiện công việc](10-task-agent/README.md) | Python, LangGraph, SQLite, Vue 3; Cloudflare AI | Order Support & Refund/Action Agent chạy live Cloudflare AI thật, 8 công cụ, duyệt sửa song song và ghi nguyên tử |
| 11 | [voice-agent — Tổng đài AI đàm thoại 2 chiều](11-voice-agent/README.md) | LiveKit WebRTC, Silero VAD, Whisper, Llama 3.3 70B, Vue 3 | Đã chạy local full LiveKit WebRTC + Silero VAD ngắt lời tức thì, xác nhận bằng lời, chống bịa đặt và 5 công cụ tổng đài |
| 12 | [video-analytics — Phân tích Video & Giám sát Khu vực AI](12-video-analytics/README.md) | YOLO11n, ByteTrack, OpenCV, FFmpeg, FastAPI, Vue 3 | Đã chạy local full YOLO11n+ByteTrack & Motion Tracker, vẽ ROI/Vạch đếm Canvas, Dwell Time, ảnh bằng chứng & video H.264 |
| 13 | [code-reviewer — AI Code Reviewer, Security & OSV CVE Auditor (Mây Guard)](13-code-reviewer/README.md) | Python AST, 16 luật tĩnh, OSV.dev CVE, Qwen2.5-Coder 32B + Llama 3.3 70B, FastAPI, Vue 3, MCP | Đã chạy local full 4 tầng đa ngôn ngữ (33+ đuôi file), `showDirectoryPicker` bỏ `node_modules`/`.output`, JSON Bundle >1.000 file, OSV.dev CVE, Golden Benchmark 6/6, CLI & MCP |
| 14 | [multi-agent-research — Nghiên cứu Sâu Đa Tác Nhân (Mây Research)](14-multi-agent-research/README.md) | Anthropic Orchestrator–Worker, Effort Scaling 2–5 SA, HITL Plan, Model Routing 70B/8B, SSE, FastAPI, Vue 3 | Đã chạy local full Mini Anthropic Deep Research, HITL duyệt kế hoạch, nén ngữ cảnh song song, Citation Verifier 0 AI & Golden Eval 4/4 |
| 15 | [browser-agent — AI Tự động hóa Trình duyệt Chrome / Cốc Cốc (Mây Pilot)](15-browser-agent/README.md) | Playwright (Chrome/Cốc Cốc có sẵn), Multimodal Vision + Set-of-Mark [1..N], HITL & CAPTCHA Handoff, FastAPI, Vue 3 | Đã chạy local full Chrome/Cốc Cốc có sẵn (0MB tải thêm), Vision ảnh Gemini/Llama 4, tiếp quản CAPTCHA & giữ cửa sổ khi xong, chống 404 URL & Golden Eval 4/4 |

Mỗi repo có folder riêng để sau này có thể tách thành repository độc lập. Danh sách kế hoạch chưa đồng nghĩa các repo đó đã có code. Tên code/file dùng tiếng Anh; mô tả và giao diện dùng tiếng Việt.

**Đang làm repo 15:** [Chạy thử](15-browser-agent/README.md) · [Kiến trúc](15-browser-agent/docs/ARCHITECTURE.md) · [API](15-browser-agent/docs/API.md) · [Kế hoạch triển khai](15-browser-agent/docs/IMPLEMENTATION_PLAN.md) · [Báo cáo triển khai](15-browser-agent/docs/IMPLEMENTATION_REPORT.md). Dùng 8025/5190; điều khiển trực tiếp Google Chrome hoặc Cốc Cốc đã cài sẵn trên máy bằng hồ sơ tạm cách ly (không tải thêm 180MB Chromium), gắn nhãn Set-of-Mark `[1..N]`, 3 lớp an toàn (URL/SSRF Firewall, cổng duyệt HITL khoanh đỏ, CAPTCHA & Loop Guard), Web Sandbox tích hợp (`/sandbox/`, `/sandbox/portal`), Live Browser Viewport + Step Replay và Golden Eval 4/4.

Repo 14 dùng 8024/5189; kiến trúc Mini Anthropic Orchestrator–Worker với Effort Scaling (2–5 Subagent), cổng duyệt kế hoạch HITL, nén ngữ cảnh song song (70B/8B), nhánh bổ sung `SA-FOLLOWUP` và Citation Verifier 0 AI tự mở `T-FIX`.

Repo 13 dùng 8023/5187; quét nguyên repo đa ngôn ngữ (33+ đuôi file) qua `showDirectoryPicker` (tự bỏ `node_modules`/`.git`/`.output` không hiện popup xác nhận hàng trăm nghìn file), `.zip`, link GitHub hoặc dán code thuần; AST Callers $O(N)$ trong RAM, 16 luật tĩnh 0 AI + Python AST nhiều dòng + tra CVE thư viện thật qua **OSV.dev**, Model Routing (`Qwen2.5-Coder 32B` + `Llama 3.3 70B`), Grounding Verifier, Golden Benchmark 6/6, CLI CI/CD và MCP Server JSON-RPC 2.0.

Repo 12 dùng 8022/5186; phân tích video CCTV (3 mẫu H.264 + upload MP4), bám vết YOLO11n+ByteTrack, vẽ Vùng cấm/Vạch đếm trên Canvas, lọc báo động giả Dwell Time/Cooldown, ảnh bằng chứng, tua video đúng giây và tóm tắt Cloudflare AI.

Repo 11 dùng 7880/8020/5185; tổng đài AI đàm thoại 2 chiều qua LiveKit WebRTC + Silero VAD, Cloudflare Whisper STT, Llama 3.3 70B Zero-Regex NLU, xác nhận bằng lời, chống bịa đặt và Google Neural TTS streaming.

Repo 10 dùng 8019/5184; phân công ticket & xử lý hoàn tiền có nguồn, kho đơn hàng SQLite, điểm dừng duyệt sửa song song, checkpoint và biên nhận nguyên tử.

Repo 09 dùng 8018/5183; huấn luyện baseline/Random Forest và Isolation Forest, chia thời gian, kiểm test/cảnh báo và dự đoán theo model đã lưu. Hai mẫu mô phỏng minh họa cả dự đoán tốt và thất bại khi dữ liệu thay đổi.

Repo 08 dùng 8017/5182; Go kiểm dữ liệu, lọc/nhóm/tính bằng số hữu tỷ, mở dòng nguồn, lưu snapshot và xuất CSV/JSON. AI tùy chọn chỉ chọn fact đã tính, chưa dùng Eino hoặc agent câu hỏi tự do. Ollama chưa inference thật.

Repo 07 dùng 8016/5181; FFmpeg/Whisper chép lời, hiệu chỉnh theo phiên bản, ghi chú có nguồn và đối chiếu. Mẫu giọng máy Việt/Anh; chưa diarization/chấm điểm nhân viên; Ollama chưa inference thật.

Repo 06 dùng 8015/5180; hồ sơ xem/thích/ẩn, baseline phổ biến/content/collaborative/hybrid, giải thích thành phần điểm và đánh giá trên cộng đồng mô phỏng theo thời gian.

Repo 05 dùng 8014/5179, tìm văn bản tiếng Việt, tìm ảnh bằng mô tả tiếng Anh và ảnh tương tự; chỉ mục có revision/model fingerprint, cosine và nguồn đối chiếu.

Repo 04 dùng 8013/5178, phân loại ảnh bằng model thật, tín hiệu chất lượng, quyết định có lý do và snapshot/lịch sử; không tự duyệt bằng nhãn ImageNet.

Repo 03 dùng 8012/5177, đọc hóa đơn/hợp đồng có chữ thành các trường có nguồn rồi đối chiếu/xuất JSON. PaddleOCR đã cài nhưng chưa tải được model trong môi trường đã kiểm.

Repo 01 dùng 8010/5174; repo 02 dùng 8011/5175; trang học dùng 5176. Model neural/LLM của repo 02 có adapter nhưng chưa được tải/chạy thật trong môi trường đã kiểm.
