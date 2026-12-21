# Báo cáo triển khai — Mây Picks (Repo 06)

## 1. Tóm tắt hạng mục đã hoàn thành (M1–M5, M7)

1. **Không gian làm việc cục bộ (`local-workspace`) + Migration `0002_auth_policy_telemetry_catalog`:**
   - Gọn nhẹ hoàn toàn cho trải nghiệm học và vận hành local: mở ứng dụng là vào thẳng giao diện toàn quyền (`scope: "local_workspace"`), giữ đầy đủ bảo vệ biên HTTP (Origin, TrustedHost, giới hạn body 64 KiB, `X-Request-ID`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`).
   - Migration bổ sung bảng `recommendation_policies`, `recommendation_impressions`, `custom_catalog_items`, cùng cột `profiles.preferred_categories_json` và `item_states.updated_at`, kèm tự sao lưu SQLite trước nâng cấp và kiểm `migration_head()` động.
2. **Nâng cấp lõi xếp hạng 2 tầng (`domain/ranking.py`, `domain/profile.py`):**
   - **Per-channel Calibration + Cold-Item Adaptive Weighting:** Chuẩn hóa điểm 3 kênh về `[0, 1]` và không phạt bài mới chưa có tương tác cộng đồng — kéo `Hybrid Recall@5` từ `0.306` lên **`0.694`** và `Cold-item Recall@5` từ `0.000` lên **`0.667`**.
   - **Negative Affinity Penalty + Recency Time-Decay:** Giảm điểm bài gần với mục người dùng đã ẩn (`hidden`) và áp dụng suy giảm trọng số theo thời gian (`half_life_days`).
   - **MMR Diversity Re-ranking (`λ`) + ILD:** Cân bằng độ liên quan và độ đa dạng nội bộ (`Hit@5 = 0.917`, `MRR@5 = 0.570`, `ILD = 0.938`).
3. **Onboarding, Item-to-Item, Exposure CTR, Policy động & Live Retrain Hot-swap:**
   - Hành động `onboarding` cho người mới chọn 1–3 chủ đề cá nhân hóa ngay phiên đầu.
   - Endpoint `GET /api/items/{item_id}/similar` gợi ý bài tương tự ngay trong màn hình đọc.
   - Ghi nhận lượt hiển thị (`recommendation_impressions`) và quy chiếu ngược click/like/hide để đo **CTR, Like Rate, Hide Rate, Cold-item CTR, Avg Click Rank**.
   - Trong **Studio vận hành**, chỉnh Policy trực tiếp (`PUT /api/admin/policy`), thêm/xóa tài nguyên mới (`POST/DELETE /api/admin/catalog`) và bấm **Retrain Model & Hot-swap** (`POST /api/admin/retrain`) cập nhật artifact SHA-256 không cần restart server.
4. **Giao diện Vue 3 Editorial 2 cột mượt mà + Studio vận hành + Hỗ trợ 1.000+ bài:**
   - Thiết kế lại `App.vue`, `ResourceCard.vue` (thẻ editorial gọn, không giật trang khi thao tác), `styles.css` (14.57 kB), `AdminStudio.vue`, rail **Item-to-Item** trong `ResourceDialog.vue` và phân trang mượt cho `Kho bài`.
   - Nâng cấp `providers/model.py` sang lưu ma trận nén `.npz` + SHA-256 khi >100 bài và `domain/ranking.py` sang Stage-1 Top-120 → Stage-2 MMR; bổ sung `scripts/seed_large_catalog.py` (1.000 bài / 10 chuyên mục / 13.545 tương tác / ~6–11 ms/lượt gợi ý, hỗ trợ `--reset`).

## 2. Kết quả kiểm chứng tự động

| Hạng mục | Lệnh chạy | Kết quả |
| --- | --- | --- |
| Backend unit & integration tests | `backend/.venv/bin/pytest backend/tests -q` | **32/32 passed** |
| Lint & format Python | `backend/.venv/bin/ruff check backend/src backend/tests backend/migrations scripts && backend/.venv/bin/ruff format --check backend/src backend/tests backend/migrations scripts` | **0 lỗi** (32/32 files clean) |
| Frontend unit tests | `npm --prefix frontend test -- --run` | **11/11 passed** (3 test files) |
| TypeScript & Vite build | `npm --prefix frontend run build` | **Build sạch** (`vue-tsc` + `vite build`) |
| Offline RecSys Benchmark | `backend/.venv/bin/python scripts/evaluate.py` | **Hybrid:** `Hit@5=0.903`, `Recall@5=0.694`, `MRR@5=0.568`, `nDCG@5=0.544`, `Cold@5=0.667`; **Hybrid+MMR:** `Hit@5=0.917`, `MRR@5=0.570`, `ILD=0.938` |
| Smoke-test live app (DB 1.000 bài) | `/api/health/ready`, `/api/workspace`, `/api/items/vision-cnn/similar`, `/api/admin/analytics` | **HTTP 200**, `scope: "local_workspace"`, 1.000 tài nguyên & 561 impressions giữ nguyên toàn vẹn |

## 3. Mục còn mở (M6)

- Chạy thử nghiệm A/B online trên lưu lượng người dùng thật để tối ưu trọng số kênh, `diversity_lambda` và đánh giá giữ chân dài hạn.
