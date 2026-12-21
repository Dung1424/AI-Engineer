# Kiến trúc và luồng xử lý — Mây Picks

## 1. Kiến trúc 2 tuyến Offline / Online & Vòng lặp dữ liệu

```mermaid
flowchart TD
  UI["Vue For You Feed + Onboarding + Studio vận hành"] --> API["FastAPI: Middleware (Origin, Body Limit) & Routes"]
  API --> Service["RecommendationService (Hot-Swap Lock)"]
  Service --> Rank["Domain Ranking (Calibrated Hybrid + Negative Affinity + MMR)"]
  Service --> Repo["ProfileRepository (Local Workspace, Policy, Impressions, Custom Catalog)"]
  Service --> Model["Model Artifact JSON/NPZ (SHA-256 Verified, Read-Only NumPy)"]
  Repo -->|Retrain Live Interactions + Custom Items| Fit["Offline Fit (TF-IDF + Item-Item CF)"]
  Fit -->|Atomic os.replace + Hot-Swap| Model
  Repo --> DB[("SQLite WAL")]
```

| Lớp | File chính | Vai trò |
| --- | --- | --- |
| Ghép dependency | `main.py`, `config.py`, `cli.py` | Kiểm `migration_head()` động, backup SQLite trước nâng cấp, nạp model, CLI `init-db` / `build-model` |
| Biên HTTP | `api/middleware.py`, `api/routes.py` | Kiểm Origin, giới hạn body 64 KiB, gắn `X-Request-ID`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, gán `owner_id = "local-workspace"` và schema strict |
| Điều phối | `services/recommendations.py` | Hồ sơ cục bộ, ghi Exposure Impressions, Item-to-Item, cập nhật Policy, Catalog CRUD & Retrain hot-swap |
| Lõi xếp hạng 2 tầng | `domain/profile.py`, `domain/ranking.py`, `domain/schemas.py` | Recency Time-Decay, Per-channel Calibration, Cold-Item Adaptive, Negative Affinity, Onboarding, MMR Diversity & ILD |
| Dữ liệu / Model | `providers/dataset.py`, `providers/model.py` | Chia thời gian chống leakage, fit TF-IDF & Item-Item CF, gộp custom catalog/live events, lưu JSON/NPZ và kiểm SHA-256 |
| Lưu trữ | `repositories/profiles.py`, `repositories/models.py` | Transaction `BEGIN IMMEDIATE`, idempotency `request_id`, optimistic locking `revision`, `recommendation_impressions`, `recommendation_policies`, `custom_catalog_items` |
| Giao diện | `App.vue`, `ResourceCard.vue`, `ResourceDialog.vue`, `ActivityPanel.vue`, `AdminStudio.vue`, `useRecommendations.ts` | Vào thẳng workspace cục bộ: Onboarding, For You feed 2 cột, bài tương tự Item-to-Item và Studio vận hành |

## 2. Xếp hạng 2 tầng (Candidate Scoring → MMR Re-ranking)

1. **Tầng 1 — Tính điểm đã hiệu chỉnh (Calibrated Scoring):**
   - **Recency Time-Decay:** Trọng số từng bài trong hồ sơ giảm dần theo chu kỳ bán rã (`recency_half_life_days`), chặn sàn `0.35` để sở thích mới mang sức nặng lớn hơn quá khứ.
   - **Per-Channel Min-Max Calibration:** Chuẩn hóa từng kênh (`content`, `collaborative`, `popular`) về `[0, 1]` trên tập ứng viên trước khi nhân trọng số, chấm dứt tình trạng kênh phổ biến/CF có thang điểm lớn đè bẹp TF-IDF.
   - **Cold-Item Adaptive Weighting:** Với tài nguyên mới chưa có tương tác cộng đồng (`counts == 0`), dùng 100% tín hiệu nội dung kèm boost đơn điệu `cold_boost * (1 - score)` để bài mới cạnh tranh công bằng mà không tạo hòa điểm giả ở trần `1.0`.
   - **Negative Affinity Penalty:** Mọi bài đã bị người dùng **Ẩn (`hidden`)** tạo lực đẩy ngược tỷ lệ với độ tương đồng nội dung (`negative_penalty * max_sim`), giảm điểm các bài cùng chủ đề gây khó chịu.
   - **Cold-Start Onboarding:** Người dùng mới chưa có lịch sử nhưng đã chọn 1–3 chủ đề khởi tạo (`preferred_categories`) nhận ngay danh sách cá nhân hóa theo chủ đề đã chọn.
2. **Tầng 2 — Tái xếp hạng đa dạng (MMR Diversity Re-ranking):**
   - Áp dụng **Maximal Marginal Relevance** trên nhóm ứng viên Top-120: $\text{MMR}(i) = \lambda \cdot \text{score}(i) - (1 - \lambda) \cdot \max_{j \in S} \text{sim}(i, j)$, đo độ đa dạng bằng **Intra-List Diversity (ILD)**.
3. **Item-to-Item ("Tương tự bài này"):**
   - Endpoint `GET /api/items/{item_id}/similar` kết hợp `0.70 * content + 0.30 * collaborative` (tự chuyển về 100% content cho Cold-item) để gợi ý ngay trong cửa sổ đọc.

## 3. Vòng lặp Exposure Telemetry & Hot-Swap Retrain

- Mỗi lần gọi `POST /api/recommendations`, backend ghi danh sách item hiển thị kèm thứ hạng và cờ `is_cold_item` vào bảng `recommendation_impressions`.
- Khi người dùng bấm **Đọc bài (`view`)**, **Thích (`like`)** hoặc **Ẩn (`hide`)**, repository quy chiếu ngược về lần hiển thị gần nhất của cặp `(owner_id, item_id)` để cập nhật `clicked` / `liked` / `hidden` → tổng hợp **CTR, Like Rate, Hide Rate, Cold-item CTR, Avg Click Rank** trong **Studio vận hành**.
- Khi người dùng thêm/xóa bài tùy chỉnh (`custom_catalog_items`) hoặc bấm **Retrain Model** trong Studio vận hành, `RecommendationService.retrain()` fit lại ma trận (tùy chọn gộp tương tác thực), ghi file artifact nguyên tử (`os.replace`) có SHA-256, xác minh lại qua `load_model()` rồi **hoán đổi nóng (atomic hot-swap)** dưới `threading.RLock` — không gián đoạn server.

## 4. Schema SQLite (Migration `0002_auth_policy_telemetry_catalog`)

| Bảng | Mục đích |
| --- | --- |
| `profiles` / `item_states` / `feedback_events` | Hồ sơ cục bộ (`local-workspace`), `revision`, `preferred_categories_json`, trạng thái xem/thích/ẩn có `updated_at` và sổ cái idempotency `request_id` |
| `recommendation_policies` | Trọng số 3 kênh, `diversity_lambda`, `negative_penalty`, `cold_item_boost`, `recency_half_life_days` cấu hình động |
| `recommendation_impressions` | Nhật ký hiển thị (exposure) & quy chiếu click/like/hide phục vụ Online CTR |
| `custom_catalog_items` | Tài nguyên tùy chỉnh hoặc seed quy mô lớn (1.000 bài) để kiểm chứng luồng Cold-item và gợi ý thực chiến |
