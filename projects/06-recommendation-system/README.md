# Repo 06 — Mây Picks (Hệ thống gợi ý cá nhân hóa chuẩn RecSys)

**Mục tiêu:** xây dựng một **Hệ thống gợi ý có giải thích 2 tầng (2-Stage Explainable Recommender System)** gần chuẩn thực tế: tách biệt Offline Training & Online Serving, **Hiệu chỉnh điểm theo kênh (Per-channel Calibration)** + **Cold-Item Adaptive Weighting** (kéo Hybrid từ `Recall@5 = 0.306` lên **`0.694`** và `Cold-item Recall@5` từ `0.000` lên **`0.667`**), **Negative Affinity Penalty** từ mục đã ẩn, **Recency Time-Decay**, **MMR Diversity Re-ranking (`λ`)**, **Cold-Start Onboarding**, rail **"Tài nguyên tương tự (Item-to-Item)"**, **Exposure/CTR Analytics thật**, **Catalog CRUD + Live Retrain Hot-swap**, và **Auth/RBAC** (`admin` / `member`).

## 1. Học được gì từ repo này?

| Hạng mục | Kiến thức RecSys thực chiến |
| --- | --- |
| Offline Train → Artifact SHA-256 → Online Serving | Tách biệt huấn luyện nền với phục vụ realtime (<2 ms, không tốn token LLM) |
| Hiệu chỉnh kênh & Cold-Item Adaptive | Giải quyết lỗi lệch thang điểm giữa TF-IDF/CF/Popularity và nạn đói bài mới (Cold-Item Starvation) |
| Negative Affinity & Recency Decay | Học từ thao tác **Ẩn** để giảm điểm bài tương tự; tương tác mới nặng hơn tương tác cũ |
| MMR Diversity Re-ranking (`λ`) | Chống "bong bóng lọc" (Filter Bubble), cân bằng liên quan + đa dạng và đo bằng **ILD** |
| Onboarding & Item-to-Item | Cá nhân hóa ngay phiên đầu cho người mới và giữ chân người đọc bằng bài tương tự |
| Exposure Telemetry, Policy động & Hot-Swap Retrain | Ghi lượt hiển thị (`impressions`) đo **CTR / Like Rate / Hide Rate** thật; Admin chỉnh Policy, thêm bài mới và Retrain không cần restart server |
| Temporal Split Evaluation | Đánh giá chống rò rỉ tương lai bằng **Hit@5, Recall@5, MRR@5, nDCG@5, Cold@5, Coverage, ILD** |

## 2. Chạy trên máy

### Bước A — Backend

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/06-recommendation-system/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements-lock.txt
python -m pip install -e '.[dev]' --no-deps
```

### Bước B — Frontend

```bash
cd ../frontend
npm ci
```

### Bước C — Mở ứng dụng

```bash
cd ..
python3 scripts/dev.py
```

- **Giao diện:** http://127.0.0.1:5180/
- **API & Swagger:** http://127.0.0.1:8015/api/docs
- Dừng: `Ctrl+C`.

### Tài khoản RBAC mẫu (đã tạo sẵn trong database local)

| Vai trò | Email | Mật khẩu | Quyền chính |
| --- | --- | --- | --- |
| Quản trị (`admin`) | `admin@may.vn` | `MayPicks1234!` | Đầy đủ tính năng + tab **Admin Studio** (CTR Analytics, Policy, Thêm bài mới, Retrain Hot-swap, Quản lý tài khoản) |
| Thành viên (`member`) | `member@may.vn` | `MayPicks1234!` | Hồ sơ sở thích riêng: Onboarding, Dành cho bạn, Đọc thử + Bài tương tự, Thích/Ẩn (bị chặn `403` ở `/api/admin/*`) |

Tạo thêm tài khoản qua CLI:

```bash
backend/.venv/bin/recommendation create-user --email ten@may.vn --name "Tên" --role member
```

## 3. Thử một vòng trong 5 phút

1. Đăng nhập `admin@may.vn` / `MayPicks1234!` tại http://127.0.0.1:5180/.
2. Ở màn hình trống (Cold-Start), chọn 1–2 chủ đề trong **Onboarding** (ví dụ *Thị giác máy tính*) rồi bấm **Áp dụng chủ đề** — danh sách gợi ý cá nhân hóa ngay tức thì.
3. Bấm **Đọc thử** một bài → xem mục **Tài nguyên tương tự bài này (Item-to-Item)** ngay trong cửa sổ đọc; bấm **Yêu thích** hoặc **Ẩn** một bài để thấy **Negative Affinity** đẩy các bài gần mục bị ẩn xuống.
4. Đổi bộ chọn **Đa dạng MMR** giữa `λ=1.0`, `λ=0.78`, `λ=0.58` và mở **Chi tiết kỹ thuật** cuối trang để theo dõi chỉ số **ILD (Intra-List Diversity)**.
5. Mở tab **Admin Studio**: xem chỉ số **CTR / Like Rate / Hide Rate** thật vừa ghi nhận từ chính thao tác của bạn, chỉnh trọng số Policy, thêm 1 tài nguyên mới (Cold-item) rồi kiểm tra nó lập tức xuất hiện trong gợi ý **không cần restart server**, hoặc bấm **Retrain Model & Hot-swap**.

## 4. Kết quả đánh giá Offline (Temporal Split, Top-5)

Chạy kiểm chứng trên model thật (`scripts/evaluate.py`, 72 hồ sơ, 348 sự kiện train trước `2026-02-01` → 132 sự kiện tương lai):

| Phương pháp | Hit@5 | Recall@5 | MRR@5 | nDCG@5 | Cold-item Recall@5 | Coverage | ILD |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Phổ biến (`popular`) | 0.250 | 0.132 | 0.117 | 0.096 | 0.000 | 0.417 | 0.946 |
| Nội dung (`content`) | 0.847 | 0.618 | 0.537 | 0.494 | 0.600 | 1.000 | 0.930 |
| Cộng đồng (`collaborative`) | 0.542 | 0.319 | 0.365 | 0.282 | 0.000 | 0.750 | 0.951 |
| **Hybrid mới (Calibrated + Cold-Item)** | **0.903** | **0.694** | **0.568** | **0.544** | **0.667** | **1.000** | 0.932 |
| **Hybrid + MMR (`λ=0.78`)** | **0.917** | **0.681** | **0.570** | **0.536** | **0.633** | **1.000** | **0.938** |

Xem chi tiết tại [Đánh giá](docs/EVALUATION.md), [Kiến trúc](docs/ARCHITECTURE.md), [Kế hoạch triển khai](docs/IMPLEMENTATION_PLAN.md) và [Báo cáo hiện tại](docs/IMPLEMENTATION_REPORT.md).

## 5. Kiểm tra tự động & Thử dữ liệu lớn (1.000 bài)

```bash
backend/.venv/bin/pytest backend/tests -q
backend/.venv/bin/ruff check backend scripts
backend/.venv/bin/ruff format --check backend scripts
backend/.venv/bin/python scripts/evaluate.py
cd frontend && npm test -- --run && npm run build
```

Để thử nghiệm trải nghiệm gợi ý ở quy mô lớn (**1.000 bài thuộc 10 chuyên mục**, ~13.500 tương tác cộng đồng xuyên danh mục, ~81 Cold-items, lưu artifact `.npz` nén chỉ ~4,2 MB và phản hồi ~6–11 ms):

```bash
backend/.venv/bin/python scripts/seed_large_catalog.py --total 1000
# Khôi phục lại 24 bài mẫu gốc bất cứ lúc nào:
backend/.venv/bin/python scripts/seed_large_catalog.py --reset
```
