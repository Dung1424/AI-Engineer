# Kiến trúc và luồng xử lý — Mây Picks

## 1. Kiến trúc 2 tuyến Offline / Online & Vòng lặp dữ liệu

```mermaid
flowchart TD
  UI["Vue For You Feed + Onboarding + Admin Studio"] --> API["FastAPI: Auth/RBAC, CSRF, Routes"]
  API --> Auth["AuthService (Argon2id + RBAC)"]
  API --> Service["RecommendationService (Hot-Swap Lock)"]
  Service --> Rank["Domain Ranking (Calibrated Hybrid + Negative Affinity + MMR)"]
  Service --> Repo["ProfileRepository (State, Policy, Impressions, Custom Catalog)"]
  Service --> Model["Model Artifact JSON (SHA-256 Verified, Read-Only NumPy)"]
  Repo -->|Retrain Live Interactions + Custom Items| Fit["Offline Fit (TF-IDF + Item-Item CF)"]
  Fit -->|Atomic os.replace + Hot-Swap| Model
  Auth --> AuthRepo["AuthRepository"]
  Repo --> DB[("SQLite WAL")]
  AuthRepo --> DB
```

| Lớp | File chính | Vai trò |
| --- | --- | --- |
| Ghép dependency | `main.py`, `config.py`, `cli.py` | Kiểm `migration_head()` động, backup SQLite trước nâng cấp, nạp model, CLI `create-user` |
| Biên HTTP & bảo mật | `api/middleware.py`, `api/dependencies.py`, `api/auth_routes.py`, `api/routes.py` | Cookie phiên `HttpOnly`/`SameSite=Strict`, CSRF constant-time, RBAC (`admin`/`member`), schema strict |
| Xác thực | `services/auth.py`, `services/passwords.py`, `repositories/auth.py` | Băm Argon2id, bảng `users` & `auth_sessions`, quản lý thành viên |
| Điều phối | `services/recommendations.py` | Hồ sơ cá nhân, ghi Exposure Impressions, Item-to-Item, cập nhật Policy, Catalog CRUD & Retrain hot-swap |
| Lõi xếp hạng 2 tầng | `domain/profile.py`, `domain/ranking.py`, `domain/schemas.py` | Recency Time-Decay, Per-channel Calibration, Cold-Item Adaptive, Negative Affinity, Onboarding, MMR Diversity & ILD |
| Dữ liệu / Model | `providers/dataset.py`, `providers/model.py` | Chia thời gian chống leakage, fit TF-IDF & Item-Item CF, gộp custom catalog/live events, lưu/kiểm SHA-256 |
| Lưu trữ | `repositories/profiles.py`, `repositories/models.py` | Transaction `BEGIN IMMEDIATE`, idempotency `request_id`, optimistic locking `revision`, `recommendation_impressions`, `recommendation_policies`, `custom_catalog_items` |
| Giao diện | `App.vue`, `AuthPanel.vue`, `ResourceCard.vue`, `ResourceDialog.vue`, `AdminStudio.vue`, `useRecommendations.ts` | Onboarding, For You feed gọn, bài tương tự Item-to-Item và Admin Studio |

## 2. Xếp hạng 2 tầng (Candidate Scoring → MMR Re-ranking)

1. **Tầng 1 — Tính điểm đã hiệu chỉnh (Calibrated Scoring):**
   - **Recency Time-Decay:** Trọng số từng bài trong hồ sơ giảm dần theo chu kỳ bán rã (`recency_half_life_days`), chặn sàn `0.35` để sở thích mới mang sức nặng lớn hơn quá khứ.
   - **Per-Channel Min-Max Calibration:** Chuẩn hóa từng kênh (`content`, `collaborative`, `popular`) về `[0, 1]` trên tập ứng viên trước khi nhân trọng số, chấm dứt tình trạng kênh phổ biến/CF có thang điểm lớn đè bẹp TF-IDF.
   - **Cold-Item Adaptive Weighting:** Với tài nguyên mới chưa có tương tác cộng đồng (`counts == 0`), dùng 100% tín hiệu nội dung kèm boost đơn điệu `cold_boost * (1 - score)` để bài mới cạnh tranh công bằng mà không tạo hòa điểm giả ở trần `1.0`.
   - **Negative Affinity Penalty:** Mọi bài đã bị người dùng **Ẩn (`hidden`)** tạo lực đẩy ngược tỷ lệ với độ tương đồng nội dung (`negative_penalty * max_sim`), giảm điểm các bài cùng chủ đề gây khó chịu.
   - **Cold-Start Onboarding:** Người dùng mới chưa có lịch sử nhưng đã chọn 1–3 chủ đề khởi tạo (`preferred_categories`) nhận ngay danh sách cá nhân hóa theo chủ đề đã chọn.
2. **Tầng 2 — Tái xếp hạng đa dạng (MMR Diversity Re-ranking):**
   - Áp dụng **Maximal Marginal Relevance**: $\text{MMR}(i) = \lambda \cdot \text{score}(i) - (1 - \lambda) \cdot \max_{j \in S} \text{sim}(i, j)$, đo độ đa dạng bằng **Intra-List Diversity (ILD)**.
3. **Item-to-Item ("Tương tự bài này"):**
   - Endpoint `GET /api/items/{item_id}/similar` kết hợp `0.70 * content + 0.30 * collaborative` (tự chuyển về 100% content cho Cold-item) để gợi ý ngay trong cửa sổ đọc.

## 3. Vòng lặp Exposure Telemetry & Hot-Swap Retrain

- Mỗi lần gọi `POST /api/recommendations`, backend ghi danh sách item hiển thị kèm thứ hạng và cờ `is_cold_item` vào bảng `recommendation_impressions`.
- Khi người dùng bấm **Đọc thử (`view`)**, **Yêu thích (`like`)** hoặc **Ẩn (`hide`)**, repository quy chiếu ngược về lần hiển thị gần nhất của cặp `(owner_id, item_id)` để cập nhật `clicked` / `liked` / `hidden` → tổng hợp **CTR, Like Rate, Hide Rate, Cold-item CTR, Avg Click Rank** trong Admin Studio.
- Khi Admin thêm/xóa bài tùy chỉnh (`custom_catalog_items`) hoặc bấm **Retrain Model**, `RecommendationService.retrain()` fit lại ma trận (tùy chọn gộp tương tác thực), ghi file artifact nguyên tử (`os.replace`) có SHA-256, xác minh lại qua `load_model()` rồi **hoán đổi nóng (atomic hot-swap)** dưới `threading.RLock` — không gián đoạn server.

## 4. Schema SQLite (Migration `0002_auth_policy_telemetry_catalog`)

| Bảng | Mục đích |
| --- | --- |
| `users` / `auth_sessions` | Tài khoản Argon2id (`admin`/`member`), cookie phiên hash và CSRF token |
| `profiles` / `item_states` / `feedback_events` | Revision, `preferred_categories_json`, trạng thái xem/thích/ẩn có `updated_at` và sổ cái idempotency `request_id` |
| `recommendation_policies` | Trọng số 3 kênh, `diversity_lambda`, `negative_penalty`, `cold_item_boost`, `recency_half_life_days` cấu hình động |
| `recommendation_impressions` | Nhật ký hiển thị (exposure) & quy chiếu click/like/hide phục vụ Online CTR |
| `custom_catalog_items` | Tài nguyên do Admin thêm mới để kiểm chứng luồng Cold-item trực tiếp |
