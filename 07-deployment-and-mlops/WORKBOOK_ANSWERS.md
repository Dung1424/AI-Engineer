# Đáp án chi tiết — Bài luyện tập tổng hợp Chặng 7

---

## Đáp án Bài 1 — Tối ưu Docker & Tránh OOM
1. **Hậu quả:** 4 worker × `700 MB` = **`2.8 GB` > giới hạn `2 GB RAM`** → hệ điều hành Linux sẽ kích hoạt **OOM Killer (`Exit Code 137`)** giết chết container ngay lúc boot hoặc khi vừa nhận request đầu tiên!
2. **Cách sửa:**
   - Hạ xuống **`--workers 2`** (tổng ~1.4 GB RAM, chừa ~600 MB đệm cho request & hệ điều hành) **hoặc** tách model Embedding sang **1 Warm Worker / Inference Service dùng chung** (như Repo 05) để các worker API không nhân bản trọng số model trong RAM.
   - Đóng gói bằng **Multi-stage Dockerfile + ONNX Runtime** thay cho PyTorch full để giảm tiếp dung lượng RAM và image.

## Đáp án Bài 2 — Tính toán VRAM GPU & Chọn Quantization
1. **Kiểm tra FP16 / FP8:**
   - `FP16`: $32 \times 2 = 64\text{ GB}$ → **Không vừa** 24 GB.
   - `FP8`: $32 \times 1 = 32\text{ GB}$ → **Vẫn không vừa** 24 GB.
2. **Dùng AWQ 4-bit + vLLM:**
   - Trọng số `Q4`: $32 \times 0.6 \approx 19.2\text{ GB}$.
   - Chỉ còn dư `~4.8 GB` cho **KV Cache + CUDA overhead** → **rất sát trần!** Nếu 8 người cùng gửi context 8k token vẫn dễ OOM.
   - **Giải pháp thực tế:** hoặc siết chặt `--max-model-len 4096`, `--max-num-seqs 4`, `--gpu-memory-utilization 0.90`; hoặc chọn **model 14B (FP8 ~14 GB / Q4 ~8.5 GB)** để dư dả KV Cache và đạt p95 mượt hơn hẳn trên 1× RTX 4090!

## Đáp án Bài 3 — Thiết kế Model Routing & Prompt Caching
- **Tầng 0 (`40%` mã đơn / nút sẵn):** Regex / endpoint tra trực tiếp SQLite (**0 AI call, <5 ms, `$0`**).
- **Tầng 1 (`45%` câu hỏi ngắn lặp lại):** Kiểm tra **Exact Cache (Redis)** có gắn khóa `(role, index_version, prompt_version)` trước; nếu cache miss thì gọi **Fast LLM 8B** với **Prefix Caching** cho phần System Prompt tĩnh ở đầu.
- **Tầng 2 (`15%` ca phức tạp):** Đẩy lên **Strong LLM (70B)** có **Circuit Breaker + Fallback** và giới hạn `max_tokens`.
- **Kết quả:** tổng số lượt phải gọi model mạnh giảm từ `100%` xuống chỉ còn **`15%`** → tiết kiệm **>80% chi phí token** trong khi độ trễ trung bình giảm mạnh!

## Đáp án Bài 4 — Nâng cấp Embedding & Phát hành không Downtime
1. **Blue-Green Index (0 downtime):**
   - Tạo chỉ mục song song `chunks_bge_v2` (1024d) trong khi production vẫn truy vấn `chunks_minilm_v1` (384d).
   - Chạy worker nền backfill đủ 80.000 chunk, đo **Recall@k & MRR** trên Golden Dataset xác nhận vượt trội bản cũ.
   - Chuyển con trỏ alias `active_index = chunks_bge_v2` nguyên tử trong 1 ms; giữ bản `v1` dự phòng 24h trước khi xóa.
2. **Tách thay đổi & Rollout:**
   - **Luôn tách riêng từng biến số** (đổi Index trước → xác nhận ổn định → mới đổi Prompt `v1.5`), nếu gộp chung mà chất lượng tụt sẽ không biết lỗi do Index hay Prompt!
   - Dùng **Shadow Mode** 24h để đối chiếu log, sau đó mở **Canary `5% → 25% → 100%`** (hash cố định theo `user_id`) kèm điều kiện auto-rollback nếu `5xx > 1%` hoặc `p95` tăng quá `30%`.

## Đáp án Bài 5 — Mini AI System Design (16 Camera bãi xe)
1. **SLA & Tải:** 16 camera × `8–10 FPS` (giao thông/bãi xe cần bắt xe chạy nhanh) = `128–160 FPS` tổng; cảnh báo xâm nhập `< 2 giây`.
2. **Model & Phần cứng:** `YOLO11s` (batched trên 1–2 GPU L4 / RTX 4090, mỗi GPU xử lý ~120–150 FPS) + `ByteTrack` / `VelocityHybridMatcher` (chống bỏ sót xe nhanh) + `FFmpeg H.264` tách nền.
3. **Luồng Online vs Background:**
   - **Online:** đọc luồng RTSP vào **Ring Buffer (Drop-frame nếu quá tải)** để luôn giữ khung mới nhất → batch inference → đánh giá luật ROI & Tripwire.
   - **Background Worker (`202` / Queue):** cắt clip 10 giây H.264 lưu ổ đĩa/S3 và cuối ca gọi LLM tổng hợp báo cáo (có fallback xác định).
4. **Chống báo động giả:** chỉ kích hoạt vùng cấm với lớp `person` (bỏ qua mèo/xe), bắt buộc **Dwell Time ≥ 2.0s** và gộp cảnh báo trùng theo `track_id` (cooldown).
5. **Khi GPU quá tải:** tự động giảm `target_fps` từ 10 → 6 FPS ở các camera ít chuyển động, bỏ khung cũ (không dồn queue làm tràn RAM) và bắn cảnh báo giám sát tải GPU.
