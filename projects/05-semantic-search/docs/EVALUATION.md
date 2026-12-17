# Kiểm đúng luồng và đo chất lượng tìm kiếm (IR Evaluation)

## 1. Phân biệt hai tầng kiểm chứng

- **Kiểm luồng ứng dụng (Deterministic tests):** dùng fake encoder và fake translator có đầu ra xác định để kiểm tra RBAC (`admin`/`editor`/`viewer`), CSRF, cách ly kho, Incremental Auto-Indexing, rollback khi xung đột revision, tìm bằng ảnh upload và chống XSS trên giao diện. Không cần tải model thật.
- **Đo chất lượng truy xuất (IR Benchmark trên model thật):** chạy `scripts/evaluate.py` với **MiniLM L12 v2** + **OpenCLIP ViT-B/32** thật qua **Warm Persistent Worker** để đo **Recall@1, Recall@3, MRR@5, nDCG@5** và độ trễ trung bình thực tế.

## 2. Kết quả đo thực tế trên model thật

Môi trường kiểm: macOS arm64, Python 3.9.6, CPU, `torch`, Warm Persistent Worker bật (`persistent_worker_enabled=True`), Incremental Auto-Indexing bật (`auto_index_on_write=True`). Bộ dữ liệu gồm 8 ghi chú tiếng Việt (có `tags`) và 4 ảnh mẫu.

### A. So sánh Văn bản: Dense-only vs Hybrid BM25 + RRF (8 truy vấn)

| Chiến lược | Recall@1 | Recall@3 | MRR@5 | nDCG@5 | Độ trễ TB (Warm Worker) |
| --- | --- | --- | --- | --- | --- |
| Dense-only (MiniLM 384d) | **0.88** (7/8) | **0.88** (7/8) | 0.875 | 0.875 | **18.1 ms** |
| Hybrid RRF (MiniLM + BM25 tiếng Việt) | **0.88** (7/8) | **1.00** (8/8) | **0.917** | **0.938** | **15.9 ms** |

| Truy vấn | Kết quả đứng đầu (Hybrid RRF) | Thứ hạng đích | Độ trễ |
| --- | --- | --- | --- |
| `Mua rồi có trả lại được không?` | Đổi trả sản phẩm | **Top-1** | 16 ms |
| `Tôi không nhớ mật khẩu đăng nhập` | Khôi phục tài khoản | **Top-1** | 14 ms |
| `Bao lâu thì nhận được hàng?` | Đổi trả sản phẩm *(kỳ vọng: Phí và thời gian giao hàng)* | **Top-3** | 15 ms |
| `Đơn từ 500.000 đồng có được miễn phí ship không?` | Phí và thời gian giao hàng | **Top-1** | 17 ms |
| `Máy bị hỏng thì được sửa miễn phí bao lâu?` | Bảo hành thiết bị | **Top-1** | 16 ms |
| `Cách tách thư viện giữa các dự án lập trình` | Chọn môi trường Python | **Top-1** | 15 ms |
| `python3 -m venv .venv` | Chọn môi trường Python | **Top-1** | 15 ms |
| `Làm thế nào để cây trồng trong chậu không bị úng?` | Chăm sóc hoa trong chậu | **Top-1** | 18 ms |

> **Ghi chú trung thực:** Ca `"Bao lâu thì nhận được hàng?"` được giữ nguyên để phản ánh giới hạn thực tế của baseline MiniLM trên câu ngắn mơ hồ (ghi chú *"Đổi trả sản phẩm"* chứa đúng 2 từ *"nhận"* và *"hàng"* còn ghi chú giao hàng dùng cụm *"được giao"*). Tài liệu đích vẫn nằm trong **Top-3 (`Recall@3 = 1.00`)**. Để vượt ngưỡng này trên tập dữ liệu thực tế lớn hơn, bước tiếp theo là bổ sung bộ đánh giá hold-out và cân nhắc mô hình retrieval chuyên sâu hơn hoặc Cross-Encoder Reranker.

### B. Tìm ảnh đa phương thức (Tiếng Anh + Tiếng Việt + Visual Upload — 6 truy vấn)

| Loại truy vấn | Truy vấn | Kết quả đứng đầu | Thứ hạng | Độ trễ |
| --- | --- | --- | --- | --- |
| Mô tả tiếng Anh | `a pink flower in a garden` | Hoa giữa khu vườn | **Top-1** | 34 ms |
| Mô tả tiếng Anh | `a traditional Chinese building with red columns` | Sân và kiến trúc truyền thống | **Top-1** | 26 ms |
| Mô tả tiếng Anh | `a portrait of a female astronaut in an orange spacesuit` | Chân dung phi hành gia | **Top-1** | 29 ms |
| Mô tả tiếng Việt → CLIP | `bông hoa màu hồng trong vườn` | Hoa giữa khu vườn | **Top-1** | 37 ms |
| Mô tả tiếng Việt → CLIP | `phi hành gia mặc đồ màu cam` | Chân dung phi hành gia | **Top-1** | 44 ms |
| Kéo thả ảnh trực tiếp | `[visual upload: flower.jpg]` | Hoa giữa khu vườn | **Top-1** | 56 ms |

- **Tổng hợp ảnh đa phương thức:** **Recall@1 = 1.00 (6/6)**, **MRR@5 = 1.000**, **nDCG@5 = 1.000**, độ trễ trung bình **35.0 ms**.
- **Từ chối truy vấn không liên quan (Adaptive Relevance Cutoff):** **5/5 (100%)** trả về `0 kết quả` (ngưỡng tự động: văn bản `≥ 0.32`, mô tả ảnh `≥ 0.255`, tìm bằng ảnh `≥ 0.72`; người dùng vẫn có thể bấm **Xem tất cả ứng viên** để tắt lọc khi cần kiểm tra điểm thô).
- **Cải thiện độ trễ Warm Worker:** So với bản cold-start ban đầu (~8.000–12.000 ms/lượt truy vấn), kiến trúc **Warm Persistent Worker** giúp tốc độ phản hồi nhanh hơn **~500 lần** (~15.8 ms cho văn bản và ~37.7 ms cho ảnh).
- **Kiểm tra trực tiếp Cloudflare Query Translator (live):** Truy vấn `"bông hoa màu hồng trong vườn"` được dịch bởi `@cf/meta/llama-3.1-8b-instruct-fast` → `"Pink flowers in a garden"` (lần đầu ~923 ms, các lần lặp lại phục vụ từ LRU cache ~30 ms) và trả đúng `Hoa giữa khu vườn` ở vị trí #1.

## 3. Chạy lại đánh giá

Từ thư mục repo:

```bash
backend/.venv/bin/python scripts/evaluate.py
```

Script tạo database SQLite tạm, đăng ký phiên kiểm thử, nạp mẫu (tự động lập chỉ mục tăng dần), chạy toàn bộ 14 ca đo (8 văn bản Dense + Hybrid, 5 mô tả ảnh Anh/Việt, 1 Visual Upload) và xuất báo cáo JSON tại `backend/runtime/evaluation_report.json`. Dữ liệu UI đang dùng không bị ảnh hưởng.

Kiểm tra riêng việc chia đoạn văn bản dài không mất phần cuối:

```bash
backend/.venv/bin/python scripts/check_chunking.py
```

## 4. Bộ kiểm thử tự động

- **Backend (`pytest`):** **34/34 test đạt** (trong ~2.4 giây) và `ruff check` / `ruff format --check` sạch **39/39 file**. Bao phủ: ranking/BM25/RRF/tag filter, Auth/RBAC (`401`/`403` cho `viewer`, CSRF), cách ly kho theo `workspace_id`, Incremental Auto-Indexing, full rebuild rollback khi xung đột revision, Warm Persistent Worker timeout/respawn, dịch truy vấn tiếng Việt và Visual Upload không lưu rác.
- **Frontend (`vitest` + `vue-tsc` + `vite build`):** **13/13 test đạt** và build production sạch. Bao phủ: gửi multipart kèm `tags` & `X-CSRF-Token`, `/api/search/by-image`, phân quyền `canEdit` theo vai trò, bật/tắt lọc thẻ, giữ bản nháp khi lỗi, đánh dấu `<mark>` an toàn chống XSS và hiển thị thông báo dịch CLIP.

## 5. Đánh giá nghiêm túc hơn trong sản phẩm thực tế (M6)

Để đưa hệ thống vào tập dữ liệu doanh nghiệp thật, cần xây dựng **bộ đánh giá hold-out độc lập** (không nhìn kết quả trước khi gán nhãn):
- Bao gồm câu dễ, câu diễn đạt lại (paraphrase), câu chứa mã sản phẩm/SKU/lệnh kỹ thuật, câu phủ định và câu không có tài liệu phù hợp (đo tỷ lệ từ chối đúng).
- Đo thêm p50/p95 độ trễ, RAM peak của Warm Worker và so sánh thêm với Cross-Encoder Reranker hoặc mô hình embedding chuyên retrieval tiếng Việt (như BGE-M3 / E5 Multilingual).
