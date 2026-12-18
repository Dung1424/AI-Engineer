# Báo cáo triển khai — Mây Picks (Repo 06)

## 1. Tóm tắt hạng mục đã hoàn thành (M1–M5, M7)

1. **Auth/RBAC (`admin`/`member`) + CSRF + Migration `0002_auth_policy_telemetry_catalog`:**
   - Thêm bảng `users`, `auth_sessions`, `recommendation_policies`, `recommendation_impressions`, `custom_catalog_items`, cùng cột `profiles.preferred_categories_json` và `item_states.updated_at`.
   - Tự sao lưu SQLite trước migration, kiểm `migration_head()` động, xác thực Argon2id, kiểm CSRF constant-time và CLI `recommendation create-user`.
2. **Nâng cấp lõi xếp hạng 2 tầng (`domain/ranking.py`, `domain/profile.py`):**
   - **Per-channel Calibration + Cold-Item Adaptive Weighting:** Chuẩn hóa điểm 3 kênh về `[0, 1]` và không phạt bài mới chưa có tương tác cộng đồng — kéo `Hybrid Recall@5` từ `0.306` lên **`0.694`** và `Cold-item Recall@5` từ `0.000` lên **`0.667`**.
   - **Negative Affinity Penalty + Recency Time-Decay:** Giảm điểm bài gần với mục người dùng đã ẩn (`hidden`) và áp dụng suy giảm trọng số theo thời gian (`half_life_days`).
   - **MMR Diversity Re-ranking (`λ`) + ILD:** Cân bằng độ liên quan và độ đa dạng nội bộ (`Hit@5 = 0.917`, `MRR@5 = 0.570`, `ILD = 0.938`).
3. **Onboarding, Item-to-Item, Exposure CTR, Policy động & Live Retrain Hot-swap:**
   - Hành động `onboarding` cho người mới chọn 1–3 chủ đề cá nhân hóa ngay phiên đầu.
   - Endpoint `GET /api/items/{item_id}/similar` gợi ý bài tương tự ngay trong màn hình đọc.
   - Ghi nhận lượt hiển thị (`recommendation_impressions`) và quy chiếu ngược click/like/hide để đo **CTR, Like Rate, Hide Rate, Cold-item CTR, Avg Click Rank**.
   - Admin chỉnh Policy trực tiếp (`PUT /api/admin/policy`), thêm/xóa tài nguyên mới (`POST/DELETE /api/admin/catalog`) và bấm **Retrain Model & Hot-swap** (`POST /api/admin/retrain`) cập nhật artifact SHA-256 không cần restart server.
4. **Giao diện Vue 3 Editorial 2 cột mượt mà + Admin Studio + Hỗ trợ 1.000+ bài:**
   - Thiết kế lại `App.vue`, `ResourceCard.vue` (thẻ editorial gọn, không giật trang khi thao tác), `styles.css` (giảm từ 34.8 kB xuống 15.7 kB), thêm `AuthPanel.vue`, `AdminStudio.vue`, rail **Item-to-Item** trong `ResourceDialog.vue` và phân trang mượt cho `Kho bài`.
   - Nâng cấp `providers/model.py` sang lưu ma trận nén `.npz` + SHA-256 khi >100 bài và `domain/ranking.py` sang Stage-1 Top-120 → Stage-2 MMR; bổ sung `scripts/seed_large_catalog.py` (1.000 bài / 10 chuyên mục / 13.545 tương tác / ~6–11 ms/lượt gợi ý, hỗ trợ `--reset`).

## 2. Kết quả kiểm chứng tự động

| Hạng mục | Lệnh chạy | Kết quả |
| --- | --- | --- |
| Backend unit & integration tests | `backend/.venv/bin/pytest backend/tests -q` | **33/33 passed** (3.39s) |
| Lint & format Python | `backend/.venv/bin/ruff check backend scripts && ruff format --check backend scripts` | **0 lỗi** (36/36 files clean) |
| Frontend unit tests | `cd frontend && npm test -- --run` | **11/11 passed** (3 test files) |
| TypeScript & Vite build | `cd frontend && npm run build` | **Build sạch** (`vue-tsc` + `vite build`, 514ms) |
| Offline RecSys Benchmark | `backend/.venv/bin/python scripts/evaluate.py` | **Hybrid:** `Hit@5=0.903`, `Recall@5=0.694`, `MRR@5=0.568`, `nDCG@5=0.544`, `Cold@5=0.667`; **Hybrid+MMR:** `Hit@5=0.917`, `MRR@5=0.570`, `ILD=0.938` |
| Smoke-test live server | `http://127.0.0.1:5180/` + `http://127.0.0.1:8015/api/health/ready` | **HTTP 200**, login RBAC, `/api/items/vision-cnn/similar` & `/api/admin/analytics` hoạt động sạch |

## 3. Mục còn mở (M6)

- Chạy thử nghiệm A/B online trên lưu lượng người dùng thật để tối ưu trọng số kênh, `diversity_lambda` và đánh giá giữ chân dài hạn.
