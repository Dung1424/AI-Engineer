# Cấu hình AI & Kiểm duyệt cho Mây Lens (Repo 04)

## 1. Tầng 0–1 chạy tức thì không cần PyTorch (`<30 ms`)

Repo 04 đã **gỡ bỏ hoàn toàn MobileNetV3/PyTorch khỏi luồng mặc định** để tối ưu tốc độ, dung lượng và loại bỏ nhãn đoán lệch ImageNet. Tầng kiểm tra cục bộ chạy ngay sau khi cài `pip install -e '.[dev]'`:

- **Pillow + NumPy:** Chuẩn hóa JPEG canonical, xoay EXIF, xóa metadata, chặn decompression bomb, đo độ sáng/độ nét.
- **Perceptual Hash (`dHash` 64-bit):** Phát hiện ảnh gần trùng và **Blocklist** ảnh từng bị từ chối kể cả khi bị resize hay nén lại.
- **OpenCV (`opencv-python-headless` · `cv2.QRCodeDetector`):** Quét và giải mã mã QR nhúng trong ảnh để phát hiện spam/lừa đảo.

## 2. Tầng 2 — Cloudflare Vision AI (`@cf/meta/llama-4-scout-17b-16e-instruct`)

Mây Lens sử dụng **Llama 4 Scout Vision** qua Cloudflare Workers AI (OpenAI-compatible `/ai/v1/chat/completions`) để:
- Mô tả nội dung ảnh tự nhiên bằng **tiếng Việt**.
- Phân nhóm danh mục nghiệp vụ (*Thiên nhiên & Thực vật, Kiến trúc & Công trình, Đồ ăn & Thức uống, Động vật, Công nghệ & Thiết bị, Phương tiện, Đồ dùng & Thời trang, Khác*).
- Đánh giá mức độ rủi ro (`low`, `medium`, `high`) và gắn cờ ngữ nghĩa (`nsfw`, `violence`, `spam_qr`, `text_overlay`, `blurry`, `watermark`).

Cấu hình trong `backend/.env` (tham khảo `backend/.env.example`):

```dotenv
LENS_VISION_ENABLED=true
LENS_CLOUDFLARE_ACCOUNT_ID=<account_id>
LENS_CLOUDFLARE_API_TOKEN=<api_token>
LENS_CLOUDFLARE_VISION_MODEL=@cf/meta/llama-4-scout-17b-16e-instruct
```

- Không cấu hình token, rớt mạng, quá timeout hoặc hết hạn mức ngày (`4006`): hệ thống **tự fallback an toàn** về kết quả Tầng 0–1 (chất lượng, `dHash`, QR) mà không làm mất ảnh hay kẹt hàng đợi.
- Lưu ý: một số model Meta cũ (như `llama-3.2-11b-vision-instruct`) yêu cầu chấp thuận giấy phép riêng (lỗi `5016`); mặc định `@cf/meta/llama-4-scout-17b-16e-instruct` chạy trực tiếp không vướng bước này.

## 3. Adapter NSFW cục bộ (tùy chọn nâng cao)

Mặc định `LENS_SAFETY_ENABLED=false`. Nếu muốn bổ sung thêm lớp phân loại `normal`/`nsfw` chạy hoàn toàn offline trước khi gọi VLM (giúp chế độ `safety_gated` bỏ qua VLM cho ảnh sạch rõ ràng), cài extra `[safety]` và chuẩn bị bundle theo commit cố định:

```bash
cd backend
python -m pip install -e '.[safety]'
cd ..
backend/.venv/bin/python scripts/prepare_safety.py --revision COMMIT_SHA_40_CHARACTERS
```

Sau đó bật `LENS_SAFETY_ENABLED=true` trong `backend/.env` và khởi động lại server.

## 4. Bộ 6 ảnh test thực tế

Thư mục `backend/data/samples/test-cases/` có sẵn 6 ảnh kiểm thử trọn bộ luồng:
- `01-anh-sach-hoa-cuc.jpg`: ảnh sạch Làn Xanh.
- `02-anh-spam-ma-qr.jpg`: ảnh spam chèn mã QR thật + text lừa đảo.
- `03-anh-mo-thieu-chi-tiet.jpg`: ảnh mờ nặng (dừng sớm tiết kiệm VLM).
- `04-anh-nho-thieu-sang.jpg`: ảnh nhỏ `180×120` thiếu sáng.
- `05-anh-kien-truc-goc.jpg` & `06-anh-kien-truc-nen-lai-blocklist.jpg`: cặp ảnh khác `SHA-256` để test `dHash` Blocklist + Blur Guard.
