# Các repo ứng dụng AI

Sau chặng 1–6, chuyển sang xây ứng dụng thực tế. Theo lựa chọn hiện tại, tạm dừng giáo trình chặng 7, tập trung từng repo có backend, giao diện, dữ liệu, kiểm thử và hướng dẫn đọc kiến trúc. Chạy local, chưa thêm Docker hoặc hạ tầng.

| Thứ tự | Repo / hướng ứng dụng | Công nghệ xử lý | Trạng thái |
| --- | --- | --- | --- |
| 01 | [customer-support-chatbot](01-customer-support-chatbot/README.md) | Python, Ollama, tool chính sách/đơn hàng | Đã triển khai bản local |
| 02 | [document-rag — Hỏi đáp tài liệu có nguồn](02-document-rag/README.md) | Python, TF-IDF; adapter E5 và Ollama; Vue 3 | Đã triển khai bản local, baseline chạy được |
| 03 | [document-extraction — Đọc hóa đơn/hợp đồng](03-document-extraction/README.md) | Python, pypdf, adapter PaddleOCR; Vue 3 | Đã triển khai local; OCR chưa có model để kiểm thực tế |
| 04 | [image-classification-moderation — Phân loại và duyệt ảnh](04-image-classification-moderation/README.md) | Python, PyTorch/MobileNetV3, Vue 3 | Đã chạy model phân loại local, kiểm chất lượng và duyệt thủ công; NSFW tùy chọn chưa bật |
| 05 | [semantic-search — Tìm kiếm văn bản/ảnh](05-semantic-search/README.md) | Sentence Transformers/MiniLM, OpenCLIP, Vue 3 | Đã chạy local cả ba mode bằng model thật; có báo cáo ca đúng và ca sai |
| 06 | [recommendation-system — Hệ thống gợi ý](06-recommendation-system/README.md) | pandas, scikit-learn, Vue 3 | Đã triển khai local; 4 baseline, feedback, bằng chứng điểm và đánh giá thời gian trên dữ liệu mô phỏng |
| 07 | [call-processing — Xử lý cuộc gọi](07-call-processing/README.md) | FFmpeg, Whisper base, TF-IDF; adapter Ollama, Vue 3 | Đã chạy ASR và baseline local; phiên bản nguồn, đối chiếu và lịch sử; Ollama chưa inference thật |
| 08 | [csv-reporting — Phân tích CSV và báo cáo](08-csv-reporting/README.md) | Go, SQLite, Vue 3; adapter Ollama | Đã chạy local: số hữu tỷ, filter/nhóm, nguồn từng dòng, snapshot, nhận xét mẫu và export; Ollama chưa inference thật |
| 09 | [prediction-anomaly — Dự đoán và phát hiện bất thường](09-prediction-anomaly/README.md) | Python, scikit-learn, SQLite, Vue 3 | Đã train/infer thật local; baseline/RF, Isolation Forest, split thời gian và đối chiếu trên dữ liệu mô phỏng |
| 10 | [task-agent — Agent thực hiện công việc](10-task-agent/README.md) | Python, LangGraph, SQLite, Vue 3; Cloudflare AI | Order Support & Refund/Action Agent chạy live Cloudflare AI thật, 8 công cụ, duyệt sửa song song và ghi nguyên tử |
| 11 | [voice-agent — Tổng đài AI đàm thoại 2 chiều](11-voice-agent/README.md) | LiveKit WebRTC, Silero VAD, Whisper, Llama 3.3 70B, Vue 3 | Đã chạy local full LiveKit WebRTC + Silero VAD ngắt lời tức thì, xác nhận bằng lời, chống bịa đặt và 5 công cụ tổng đài |
| 12 | [video-analytics — Phân tích Video & Giám sát Khu vực AI](12-video-analytics/README.md) | YOLO11n, ByteTrack, OpenCV, FFmpeg, FastAPI, Vue 3 | Đã chạy local full YOLO11n+ByteTrack & Motion Tracker, vẽ ROI/Vạch đếm Canvas, Dwell Time, ảnh bằng chứng & video H.264 |
| 13 | [code-reviewer — AI Code Reviewer, Security & OSV CVE Auditor (Mây Guard)](13-code-reviewer/README.md) | Python AST, 16 luật tĩnh, OSV.dev CVE, Qwen2.5-Coder 32B + Llama 3.3 70B, FastAPI, Vue 3, MCP | Đã chạy local full 4 tầng đa ngôn ngữ (33+ đuôi file), `showDirectoryPicker` bỏ `node_modules`/`.output`, JSON Bundle >1.000 file, OSV.dev CVE, Golden Benchmark 6/6, CLI & MCP |
| 14 | [multi-agent-research — Phòng Nghiên cứu & Chiến lược Đa Tác Nhân (Mây Crew)](14-multi-agent-research/README.md) | CrewAI 5 Agent, Cloudflare Llama 3.3 70B, DuckDuckGo, Python Decimal, SSE, FastAPI, Vue 3 | Đã chạy local full 5 Agent CrewAI (1A ∥ 1B song song + Analyst Decimal + Critic Reflection tự tạo Task T-06), Auto Kanban 4 cột, Live Simulation SSE, Golden Eval 4/4 |

Mỗi repo có folder riêng để sau này có thể tách thành repository độc lập. Danh sách kế hoạch chưa đồng nghĩa các repo đó đã có code. Tên code/file dùng tiếng Anh; mô tả và giao diện dùng tiếng Việt.

**Đang làm repo 14:** [Chạy thử](14-multi-agent-research/README.md) · [Kiến trúc](14-multi-agent-research/docs/ARCHITECTURE.md) · [API](14-multi-agent-research/docs/API.md) · [Kế hoạch triển khai](14-multi-agent-research/docs/IMPLEMENTATION_PLAN.md) · [Báo cáo triển khai](14-multi-agent-research/docs/IMPLEMENTATION_REPORT.md). Dùng 8024/5189; tổ đội 5 Agent CrewAI chạy song song 1A+1B (DuckDuckGo + tường lửa SSRF + tài liệu nội bộ), hội tụ tính 3 kịch bản tài chính bằng Python `Decimal`, lập chiến lược 30–60–90 ngày có mã `[S#]`/`[CALC]`, Critic tự kiểm định & tự sinh Task sửa `T-06`, hiển thị Sân khấu Mô phỏng trực tiếp & Bảng Auto Kanban qua SSE.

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
