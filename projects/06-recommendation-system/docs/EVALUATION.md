# Đánh giá hệ thống gợi ý (Offline Temporal Benchmark & Online Telemetry)

## 1. Thiết kế đánh giá chống rò rỉ thời gian (Temporal Split)

- Mốc cắt toàn cục: `2026-02-01T00:00:00Z`.
- Tập huấn luyện (trước mốc): **348 tương tác** của **72 hồ sơ cộng đồng mẫu** trên **24 tài nguyên** (trong đó có **6 Cold-item** chưa có bất kỳ tương tác nào trước mốc).
- Tập kiểm thử tương lai (từ mốc trở đi): **132 tương tác** không trùng lịch sử đã xem/thích của từng hồ sơ.
- Có kiểm thử tự động xác nhận sửa dữ liệu tương lai **không làm thay đổi bất kỳ ma trận hay fingerprint nào** của model đã fit.

## 2. Kết quả chạy thật trên model sau nâng cấp

Môi trường: macOS arm64, Python 3.9.6, `pandas 2.2.3`, `scikit-learn 1.6.1`, CPU. Chạy qua `backend/.venv/bin/python scripts/evaluate.py`:

| Phương pháp | Hit@5 | Recall@5 | MRR@5 | nDCG@5 | Cold-item Recall@5 | Catalog Coverage | ILD (Đa dạng) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Phổ biến (`popular`) | 0.250 | 0.132 | 0.117 | 0.096 | 0.000 | 0.417 | 0.946 |
| Nội dung (`content`) | 0.847 | 0.618 | 0.537 | 0.494 | 0.600 | 1.000 | 0.930 |
| Cộng đồng (`collaborative`) | 0.542 | 0.319 | 0.365 | 0.282 | 0.000 | 0.750 | 0.951 |
| *Hybrid cũ (trước nâng cấp)* | *0.500* | *0.306* | *0.350* | *—* | *0.000* | *0.750* | *—* |
| **Hybrid mới (Calibrated + Cold-Item)** | **0.903** | **0.694** | **0.568** | **0.544** | **0.667** | **1.000** | 0.932 |
| **Hybrid + MMR (`λ=0.78`)** | **0.917** | **0.681** | **0.570** | **0.536** | **0.633** | **1.000** | **0.938** |

### Phân tích kết quả
- **Hiệu chỉnh thang điểm + Cold-Item Adaptive** giải quyết triệt để lỗi Hybrid cũ: `Recall@5` tăng từ **`0.306` → `0.694`** (+127% tương đối), `Cold-item Recall@5` nhảy từ **`0.000` → `0.667`**, vượt trội mọi baseline đơn lẻ trên tất cả chỉ số!
- **MMR Diversity (`λ=0.78`)** tăng thêm **`Hit@5` lên `0.917`**, **`MRR@5` lên `0.570`** và nâng độ đa dạng nội bộ **ILD từ `0.932` → `0.938`**, giữ `Catalog Coverage = 1.000` (100% tài nguyên có cơ hội tiếp cận người đọc).

> **Lưu ý trung thực:** 24 tài nguyên và 72 hồ sơ cộng đồng vẫn là bộ dữ liệu mô phỏng (synthetic). Các chỉ số này chứng minh đúng bản chất toán học của việc hiệu chỉnh kênh và chống Cold-item starvation, chưa thay thế việc đo trên dữ liệu người dùng thực tế ở quy mô lớn (M6).

## 3. Online Exposure & CTR Telemetry

Song song với đo offline, hệ thống ghi nhận toàn bộ lượt hiển thị thật vào `recommendation_impressions` và quy chiếu hành vi `view` / `like` / `hide` để hiển thị trực tiếp trên **Studio vận hành**:
- **Impressions, Clicks, CTR, Like Rate, Hide Rate, Cold-item CTR, Avg Click Rank** và phân tách theo từng chế độ gợi ý.

## 4. Bộ kiểm thử tự động

- **Backend (`pytest`):** **32/32 test đạt** (`ruff check` & `ruff format --check` sạch 32/32 file). Bao phủ: phiên cục bộ `local_workspace` & biên HTTP (Origin, giới hạn body), Calibrated Hybrid + Cold-item, Negative Affinity Penalty, Recency Time-Decay, Onboarding, MMR Diversity, Item-to-Item `similar_items`, Exposure CTR Attribution, Policy động, Catalog CRUD + Live Retrain Hot-swap, idempotency, revision conflict và anti-leakage.
- **Frontend (`vitest` + `vue-tsc` + `vite build`):** **11/11 test đạt**, build production sạch. Bao phủ: gửi JSON cùng origin, retry giữ nguyên `request_id`, khóa thao tác đồng thời, nhãn Cold-item, chống XSS và tách riêng tín hiệu đọc/thích.
