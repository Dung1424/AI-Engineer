# Repo 03 · Mây Documents — Đọc, trích xuất & phê duyệt hóa đơn, hợp đồng (IDP)

Hệ thống xử lý chứng từ cục bộ theo kiến trúc **IDP (Intelligent Document Processing)** gồm **Vue 3 + TypeScript**, **FastAPI**, **SQLAlchemy/SQLite**, **Alembic**, **PaddleOCR** (tùy chọn) và **Cloudflare Workers AI** (trích xuất hybrid có bằng chứng).

**Mở ứng dụng:** [Giao diện local](http://127.0.0.1:5177/) · [API và schema](http://127.0.0.1:8012/api/docs). Chỉ hoạt động khi server đang chạy.

## Những gì dự án đã hoàn thiện (M1–M5)

1. **Tài khoản, phân quyền RBAC & quy trình duyệt chuẩn kế toán (M1):**
   - Đăng ký/đăng nhập bằng `Argon2id` + `DUMMY_HASH`, session cookie `HttpOnly`/`SameSite=Strict` lưu hash, chống CSRF (`Origin` + `X-CSRF-Token` constant-time) xoay theo phiên.
   - Ba vai trò trong cùng kho: **Admin** (toàn quyền + thêm thành viên qua UI/CLI), **Reviewer** (đối chiếu, phê duyệt `approved`, từ chối `rejected` kèm lý do), **Clerk** (tải file, sửa bản nháp; không được phê duyệt/từ chối hoặc xóa bản đã duyệt).
   - Chống ghi đè bằng Optimistic Concurrency (`revision` → `409 revision_conflict`) và lưu lịch sử kiểm toán đầy đủ `actor_email`, `actor_role`, `note`, `before/after`.

2. **Trích xuất Hybrid & tự phân loại có căn cứ nguồn (M2):**
   - Hỗ trợ chọn **Tự nhận diện (`auto`)** hoặc chọn thủ công Hóa đơn / Hợp đồng.
   - Kết hợp bộ **Quy tắc xác định (`rules-v2`)** với **Cloudflare Workers AI (`hybrid-llm-v1`)**: backend đánh số từng dòng nguồn (`L1..Ln`), model trả JSON kèm `evidence_line_ids`, backend ánh xạ ngược ra đúng `page / start / end / quote / ocr_score / box`.
   - Không nhận giá trị LLM thiếu căn cứ (`ungrounded`); khi quy tắc và LLM mâu thuẫn, giữ cả hai nguồn và để trống cho người duyệt chọn. Khi chưa cấu hình token hoặc gặp lỗi tạm thời/hết quota ngày (`4006`), tự fallback về quy tắc và ghi rõ vào `extraction_meta`.

3. **Nghiệp vụ chứng từ Việt Nam, OCR 2 giai đoạn & dòng hàng hóa (M3):**
   - Hỗ trợ tải **PDF có chữ, DOCX (đoạn văn + bảng, chặn zip bomb), TXT, MD, PNG, JPEG** trong subprocess cô lập có timeout.
   - Ảnh chụp/scan tiếng Việt dùng pipeline **PP-OCRv5_mobile_det + VietOCR (`vgg_seq2seq`)** kết hợp **gom dòng bảng 2D theo tọa độ `(x, y)`** để đọc đúng dấu tiếng Việt và khôi phục bảng dòng hàng hóa kèm union bounding box.
   - Hóa đơn hỗ trợ **bảng dòng hàng hóa (`line_items`)** (cả bảng `|` từ DOCX/OCR lẫn bảng tách khoảng trắng từ PDF) với kiểm tra chéo `SL × đơn giá = thành tiền`, `Σ thành tiền = tiền trước thuế`, `tiền trước thuế + thuế = tổng thanh toán`, kiểm thuế suất VAT phổ biến VN (`0%, 5%, 8%, 10%`), chuẩn hóa **Mã số thuế VN** (`10` hoặc `10-3` chữ số), **ngày tiếng Việt**, **đa tiền tệ** (`VND`, `USD`, `EUR` bằng `Decimal`) và phát hiện **trùng hóa đơn theo nghiệp vụ**.
   - Có sẵn bộ 5 tài liệu mẫu sát thực tế (PDF hóa đơn điện tử, PDF hóa đơn sai lệch, DOCX hợp đồng có bảng, PDF hợp đồng 2 trang USD, PNG hóa đơn VAT 8%) trong `backend/data/samples/realistic/`.

4. **Giao diện đối chiếu IDP & xuất dữ liệu (M4):**
   - Chế độ xem song song **Văn bản đã đọc** và **Ảnh & khung OCR** (vẽ SVG bounding box trực tiếp lên ảnh/trang PDF khi bấm vào trường).
   - Tab chỉnh sửa **Dòng hàng hóa**, luồng **Phê duyệt / Từ chối kèm lý do**, nút **Xóa tài liệu** trực tiếp ở sidebar và thanh tiêu đề (tôn trọng RBAC & `revision`), bộ lọc **Từ chối**, quản lý nhóm RBAC, xuất **JSON**, **CSV (UTF-8 BOM cho Excel)** đơn lẻ và hàng loạt.

## Cài đặt và chạy nhanh

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/03-document-extraction/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp -n .env.example .env
document-intake init-db
```

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/03-document-extraction/frontend
npm ci
```

Chạy cả backend (8012) và frontend (5177):

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/03-document-extraction
python3 scripts/dev.py
```

Tạo thêm tài khoản theo vai trò qua CLI (ngoài nút **Nhóm** trên giao diện Admin):

```bash
backend/.venv/bin/document-intake create-user --email clerk@may.vn --name "Nhân viên nhập liệu" --role clerk --workspace-owner ketoan@may.vn
```

## Kiểm thử & đánh giá đa tầng

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/03-document-extraction/backend
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check src tests migrations
.venv/bin/python -m ruff format --check src tests migrations
cd ../frontend
npm test && npm run build
cd ..
backend/.venv/bin/python scripts/evaluate.py
```

Xem thêm [ARCHITECTURE.md](docs/ARCHITECTURE.md), [API.md](docs/API.md), [IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) và [OCR_SETUP.md](docs/OCR_SETUP.md).
