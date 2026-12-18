# Kế hoạch Mây Picks — Repo 06
Bản chỉnh sau review: 1
Trạng thái: **Bản Recommender System 2 tầng chuẩn thực tế đã triển khai M1–M5 và M7; M6 thử nghiệm A/B trên lưu lượng người dùng thật còn mở**

## 1. Đích đến của bản đầu tiên
Mây Picks là hệ thống **Gợi ý nội dung cá nhân hóa 2 tầng có giải thích (Explainable 2-Stage Recommender System)** gồm phân quyền RBAC (`admin`/`member`), **Hiệu chỉnh thang điểm theo kênh (Per-channel Calibration)** + **Cold-Item Adaptive Weighting**, **Negative Affinity Penalty** từ mục đã ẩn, **Recency Time-Decay**, **MMR Diversity Re-ranking (`λ`)**, **Cold-Start Onboarding**, rail **Item-to-Item "Tương tự bài này"**, **Exposure/CTR Telemetry thật**, **Policy động**, **Catalog CRUD & Live Retrain Hot-swap** không cần restart server.

### Giới hạn phạm vi
| Thực hiện | Để sau |
| --- | --- |
| Tài khoản Argon2id, CSRF constant-time, phân quyền RBAC (`admin`/`member`) và hồ sơ bền vững | SSO doanh nghiệp và phân cụm hàng triệu người dùng |
| Offline TF-IDF + Item-Item CF (SHA-256 artifact) + Online Calibrated Hybrid + Cold-Item Adaptive | Two-Tower Neural Retrieval / Deep Learning Ranker (DIN/SASRec) trên GPU |
| Negative Affinity Penalty, Recency Time-Decay, Onboarding chủ đề, MMR Diversity Re-ranking (`λ`) | Contextual Multi-Armed Bandits / Reinforcement Learning dài hạn |
| Exposure Impressions & Online CTR Analytics, Policy động, Catalog CRUD & Hot-Swap Retrain | Pipeline Kafka/Flink streaming + Feature Store (Feast/Redis) |
| Đánh giá Offline chống rò rỉ thời gian (Hit/Recall/MRR/nDCG/Cold@5/Coverage/ILD) | A/B testing online nhiều nhóm lưu lượng thật (M6) |

### Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử
| Điểm dừng | Bắt buộc | Để sau |
| --- | --- | --- |
| Lõi RecSys 2 tầng dùng thật | Auth/RBAC, Calibrated Hybrid + Cold-item, Negative Affinity, MMR Diversity, Onboarding, Item-to-Item, Exposure CTR, Policy động, Catalog CRUD & Hot-Swap Retrain, UI For You gọn + Admin Studio | Hạ tầng streaming phân tán và Deep Learning ranker quy mô triệu item |
| Kiểm chứng & bàn giao | 33 test backend, 11 test frontend, `evaluate.py` chứng minh Hybrid vượt mọi baseline (`Recall@5=0.694`, `Cold@5=0.667`, `Hit@5 MMR=0.917`), 2 tài khoản mẫu và đồng bộ đầy đủ lên app học | Thử nghiệm A/B online trên dữ liệu thật |

### Một hành trình để nghiệm thu
1. Đăng nhập tài khoản `admin@may.vn` hoặc `member@may.vn` (`MayPicks1234!`).
2. Chọn 1–2 chủ đề trong **Cold-Start Onboarding** → bảng gợi ý lập tức cá nhân hóa thay vì chỉ hiện danh sách phổ biến chung chung.
3. Bấm **Đọc thử** một bài → xem mục **Tài nguyên tương tự bài này (Item-to-Item)**; bấm **Yêu thích** hoặc **Ẩn** để quan sát **Negative Affinity** đẩy bài cùng chủ đề bị ẩn xuống.
4. Chuyển mức **Đa dạng MMR (`λ`)** và mở **Chi tiết kỹ thuật** để xem chỉ số **ILD (Intra-List Diversity)** và trọng số từng kênh.
5. Vào **Admin Studio** (tài khoản `admin`): kiểm tra **CTR / Like Rate / Hide Rate** vừa phát sinh, chỉnh trọng số Policy, thêm 1 tài nguyên mới (Cold-item) và bấm **Retrain Model & Hot-swap** không cần restart server.

## 2. Kiến trúc
```mermaid
flowchart TD
  UI["Vue For You + Onboarding + Admin Studio"] --> API["API và Auth/RBAC"]
  API --> Auth["AuthService"]
  API --> Service["RecommendationService (Hot-Swap)"]
  Service --> Rank["Domain Ranking (Calibrated Hybrid + MMR)"]
  Service --> Repo["ProfileRepository (State, Policy, CTR, Catalog)"]
  Service --> Model["Artifact JSON (SHA-256 + Read-Only NumPy)"]
  Repo -->|Retrain| Fit["Offline Fit (TF-IDF + Item-Item CF)"]
  Fit --> Model
  Auth --> AuthRepo["AuthRepository"]
  Repo --> DB["SQLite WAL"]
  AuthRepo --> DB
```

### Trách nhiệm và quy tắc phụ thuộc
| Lớp | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| Vue/composables | AuthPanel, Onboarding, For You feed tối giản, Item-to-Item reader, Admin Studio và retry giữ `request_id` | Không tự tính điểm hay dự đoán sở thích phía trình duyệt |
| API/dependencies | Hợp đồng HTTP (`/api/workspace`, `/api/feedback`, `/api/recommendations`, `/api/items/{id}/similar`, `/api/admin/*`), Origin/CSRF và kiểm vai trò RBAC | Không chạy SQL trực tiếp hay tin `owner_id` từ client |
| AuthService | Tài khoản Argon2id, phiên cookie, kiểm CSRF constant-time và quản lý thành viên | Không đọc/ghi bảng hồ sơ hay policy gợi ý |
| RecommendationService | Điều phối gợi ý, ghi Exposure Impressions, Item-to-Item, Policy động, Catalog CRUD và Retrain hot-swap dưới lock | Không sửa trực tiếp ma trận chỉ đọc của model đang chạy |
| Domain Ranking | Recency Time-Decay, Per-channel Calibration, Cold-Item Adaptive, Negative Affinity, Onboarding, MMR Diversity (`λ`) & ILD, `similar_items` | Toán thuần Python/NumPy xác định |
| Model & Dataset Providers | Chia thời gian chống leakage, fit TF-IDF & Item-Item CF (hỗ trợ gộp custom items/live events), ghi nguyên tử và kiểm SHA-256 | Không truy cập bảng người dùng hay HTTP |
| Repositories | Lưu `users`, `auth_sessions`, `profiles`, `item_states`, `feedback_events` (idempotency), `recommendation_policies`, `recommendation_impressions`, `custom_catalog_items` | Transaction ngắn `BEGIN IMMEDIATE` |
| create_app | Lắp ghép dependency, kiểm `migration_head()` động và khởi tạo readiness | Không chứa logic xếp hạng |

## 3. Các mốc
### M0 — Nền tảng tách Offline/Online, chống leakage và idempotency
**Trạng thái:** completed — Chia dữ liệu theo mốc thời gian UTC, artifact JSON có SHA-256, `request_id` idempotency, optimistic locking `revision` và giải thích theo từng thành phần điểm.

- Đảm bảo không rò rỉ dữ liệu tương lai và retry an toàn khi mạng chập chờn.

**Qua mốc:** Baseline chạy ổn định với 27 test backend và 11 test frontend. Commit dự kiến: `feat(recsys): complete m0`.

### M1 — Tài khoản Argon2id, CSRF và phân quyền RBAC (`admin`/`member`)
**Trạng thái:** completed — Migration `0002_auth_policy_telemetry_catalog` (tự sao lưu SQLite), xác thực Argon2id, cookie `HttpOnly`/`SameSite=Strict`, CSRF constant-time, tách hồ sơ theo tài khoản và CLI `create-user`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Chặn toàn bộ người dùng thường (`member`) truy cập `/api/admin/*` với mã `403`.

**Qua mốc:** Cách ly hồ sơ từng tài khoản và bảo vệ toàn bộ route quản trị. Commit dự kiến: `feat(recsys): complete m1`.

### M2 — Sửa lõi xếp hạng 2 tầng: Calibrated Hybrid, Cold-Item Adaptive, Negative Affinity & MMR
**Trạng thái:** completed — Chuẩn hóa điểm theo từng kênh, cứu bài mới bằng Cold-Item Adaptive Weighting, bổ sung phạt Negative Affinity từ mục đã ẩn, Recency Time-Decay và tái xếp hạng MMR Diversity (`λ`) + ILD.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Kéo `Hybrid Recall@5` từ `0.306` lên `0.694`, `Cold-item Recall@5` từ `0.000` lên `0.667` và `Hybrid+MMR Hit@5` lên `0.917`.

**Qua mốc:** Hybrid vượt trội mọi baseline đơn lẻ trên bộ đánh giá theo thời gian. Commit dự kiến: `feat(recsys): complete m2`.

### M3 — Onboarding, Item-to-Item, Exposure CTR, Policy động, Catalog CRUD & Hot-Swap Retrain
**Trạng thái:** completed — Thêm hành động `onboarding`, endpoint `GET /api/items/{id}/similar`, bảng `recommendation_impressions` quy chiếu click/like/hide cho CTR thật, chỉnh Policy động và thêm/xóa tài nguyên kèm Retrain hot-swap không cần restart server.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Khép kín vòng lặp dữ liệu thực tế từ gợi ý → tương tác → đo CTR → cập nhật model.

**Qua mốc:** Thêm bài mới lập tức được gợi ý đúng người nhờ Cold-item Adaptive và Retrain hot-swap thành công. Commit dự kiến: `feat(recsys): complete m3`.

### M4 — Giao diện "For You" tối giản, Onboarding & Admin Studio (Vue 3)
**Trạng thái:** completed — Làm gọn giao diện tập trung vào bảng gợi ý cá nhân hóa, thẻ Onboarding chọn chủ đề, cửa sổ đọc kèm rail **Tài nguyên tương tự**, bộ chọn mức đa dạng MMR, chi tiết kỹ thuật gập gọn và tab **Admin Studio** đầy đủ.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Giữ trọn vẹn chống XSS bằng nội suy Vue và cơ chế retry giữ nguyên `request_id`.

**Qua mốc:** `vue-tsc --noEmit && vite build` và `11/11` test `vitest` đạt sạch. Commit dự kiến: `feat(recsys): complete m4`.

### M5 — Kiểm thử tự động và Đánh giá Offline chuẩn RecSys
**Trạng thái:** completed — 33/33 test backend (`pytest`), 11/11 test frontend (`vitest`), `ruff` sạch 36/36 file và `scripts/evaluate.py` đo đủ 7 chỉ số (**Hit@5, Recall@5, MRR@5, nDCG@5, Cold@5, Coverage, ILD**).

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- So sánh minh bạch cả 5 cấu hình (`popular`, `content`, `collaborative`, `hybrid`, `hybrid_mmr`).

**Qua mốc:** Toàn bộ test và benchmark pass sạch. Commit dự kiến: `feat(recsys): complete m5`.

### M6 — Thử nghiệm A/B online và hiệu chỉnh trên lưu lượng người dùng thật
**Trạng thái:** in_progress — Cần thu thập đủ lượt hiển thị thực tế của nhiều nhóm người dùng để chạy A/B test giữa các mức `diversity_lambda` / trọng số Hybrid và theo dõi giữ chân dài hạn.

- Đánh giá trực tiếp tác động lên CTR, thời gian đọc và độ hài lòng dài hạn.

**Qua mốc:** Báo cáo A/B online có ý nghĩa thống kê. Commit dự kiến: `feat(recsys): complete m6`.

### M7 — Tài liệu, Tài khoản kiểm thử và Đồng bộ app học
**Trạng thái:** completed — Cập nhật toàn bộ tài liệu Repo 06, tạo sẵn 2 tài khoản RBAC mẫu (`admin@may.vn`, `member@may.vn`) và đồng bộ sơ đồ, hướng dẫn, blueprint lên `learning-app`.

Báo cáo triển khai: [Báo cáo hiện tại](IMPLEMENTATION_REPORT.md)

- Kiểm chứng `learning-app` pass 100% test và chạy lại sạch trên cổng `5176`.

**Qua mốc:** Tài liệu và ứng dụng học khớp 100% với code chạy thật. Commit dự kiến: `docs(recsys): sync learning-app`.
