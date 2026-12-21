# Báo cáo triển khai Mây Knowledge
Cập nhật: 21/12/2026. Toàn bộ thay đổi nằm trong repo 2 (`projects/02-document-rag`).

## Hành vi đã triển khai
- Mở ứng dụng vào thẳng không gian làm việc cục bộ dùng chung (`local-workspace`) với đầy đủ quyền tải lên, lập chỉ mục, hỏi đáp, cập nhật phiên bản và xóa tài liệu; giữ kiểm `Origin`, giới hạn dung lượng request body, `X-Request-ID`, `Cache-Control: no-store` và `X-Content-Type-Options: nosniff`.
- Nhập TXT/Markdown/PDF có chữ, chia đoạn theo cấu trúc mục/đoạn/câu giữ trang/vị trí, chống trùng nội dung và quota.
- Embedding BGE-M3, reranker tùy chọn BGE-Reranker-Base (`RAG_RERANKER_ENABLED`) và trả lời Qwen 3.8 27B qua Cloudflare thật. Không nạp mẫu/chọn provider/chọn chế độ trích đoạn trong UI.
- Truy xuất hybrid (cosine + BM25 unigram/bigram + RRF + cứu khớp mã mạnh + đoạn liền kề) và lập chỉ mục tăng dần tái sử dụng vector của các chunk không đổi.
- Model trả từng ý cùng `evidence_ids`; backend kiểm schema, ID và ánh xạ quote nguyên văn. Thiếu nguồn thì từ chối; lỗi model được báo rõ để retry.
- Revision, index snapshot, `request_id`, lease và attempt token giữ nhất quán trước khi commit câu trả lời.
- Tạo phiên bản tài liệu mới; nguồn cũ bất biến để mở từ lịch sử. Xóa file xóa cả family và câu hỏi có nguồn liên quan.
- UI tông xanh rừng, workspace desktop/mobile, quản lý file, đọc nguồn, bảng chẩn đoán thời gian và lịch sử.

## Xác minh
| Kiểm tra | Kết quả |
| --- | --- |
| Ruff lint (`backend/src`, `backend/tests`, `backend/migrations`, `scripts`) | 0 lỗi |
| Backend (`pytest backend/tests -q`) | 79 test qua |
| Frontend (`npm test -- --run`) | 16 test qua (3 file) |
| Build frontend (`vue-tsc --noEmit && vite build`) | Qua |
| Model thật, prompt v2 (lịch sử, GLM) | Dev 5/5; regression 10/10; không có API lỗi trong lần này |

Báo cáo chi tiết và cả lần timeout/mismatch trước đó: [EVALUATION.md](EVALUATION.md). Bộ 15 câu đã biết không phải holdout độc lập. M6 chưa hoàn tất.

## Cải tiến tài liệu dài

Prompt v5 với Qwen đã hoàn tất 22/22 ca hồi quy tổng hợp trên 79 đoạn nguồn cũ, không có lỗi API trong lượt này. Trung vị 10,03 giây, P95 30,72 giây; tốc độ còn biến động. Chi tiết thay đổi, kết quả trước có lỗi và giới hạn phép đo: [LONG_DOCUMENT_REPORT.md](LONG_DOCUMENT_REPORT.md).

## Dữ liệu hiện có
Migration 0002 quản lý các cột phiên bản tài liệu (`family_id`, `version`, `is_active`, `uq_active_family`) và sao lưu SQLite trước khi nâng schema cũ. Test migration riêng xác minh backup đọc được, schema mới còn nguyên nguồn/chunk và không tạo bảng tài khoản.

Database local `backend/runtime/rag.sqlite3` đã được gộp dữ liệu hiện có về `local-workspace` (khử trùng nội dung theo `sha256`), giữ lại 9 tài liệu đang hoạt động, 103 chunk, 1 index snapshot để tái sử dụng vector tăng dần và 7 lượt hỏi; `PRAGMA foreign_key_check` và `PRAGMA integrity_check` đều hợp lệ.

## Còn lại
Đánh giá độc lập M6, tài liệu đa dạng, kiểm tải và hạ tầng production. Bản hiện tại là ứng dụng local một process dùng chung một workspace; không mô tả là production diện rộng.
