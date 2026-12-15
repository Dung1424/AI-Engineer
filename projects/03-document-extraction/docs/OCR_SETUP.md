# Bật OCR tiếng Việt (PP-OCRv5 + VietOCR) trên máy local

OCR chỉ cần cho PNG/JPEG hoặc trang PDF scan không trích được chữ. PDF đã có lớp chữ dùng `pypdf` để giữ văn bản gốc, không OCR lại mọi trang.

## Kiến trúc OCR hai giai đoạn cho tiếng Việt

1. **Phát hiện khung chữ (`PP-OCRv5_mobile_det`)**: tìm tọa độ chính xác của từng dòng chữ và ô bảng trên hóa đơn/hợp đồng (lưu cache tại `backend/runtime/paddlex/official_models/`).
2. **Nhận dạng dấu tiếng Việt (`VietOCR · vgg_seq2seq`)**: cắt từng vùng chữ và đọc đầy đủ dấu chồng tiếng Việt (`ệ, ờ, ử, đ, ắ, ấ`), khắc phục lỗi mất dấu của model `latin` mặc định của PaddleOCR (trọng số lưu tại `backend/runtime/vietocr/vgg_seq2seq.pth`).
3. **Gom dòng bảng 2D theo tọa độ `(x, y)` (`reconstruct_layout_lines`)**: gom các ô bảng cùng hàng ngang thành dòng `STT | Tên hàng hóa | ...` kèm union bounding box và gộp cặp `Nhãn:` + `Giá trị` bị tách ngang, giúp trích được cả bảng dòng hàng hóa (`line_items`) từ ảnh chụp.

## Cài đặt và chuẩn bị model

Thực hiện trong `projects/03-document-extraction/backend` và kích hoạt `.venv`:

```bash
source .venv/bin/activate
python -m pip install -e '.[ocr]'
python -m pip install torch torchvision einops gdown lmdb prefetch-generator
python -m pip install --no-deps vietocr
HF_HUB_DISABLE_XET=1 document-intake prepare-ocr
```

`prepare-ocr` tải model phát hiện chữ `PP-OCRv5_mobile_det`, trọng số `vgg_seq2seq.pth` (~89.6 MB) và ghi marker `runtime/ocr-ready.json` (`PP-OCRv5+VietOCR`). Khi ngôn ngữ khác `vi` hoặc chưa cài `vietocr`, hệ thống tự lùi về `PaddleOCR` tiêu chuẩn.

Sau khi chuẩn bị xong, bật trong `backend/.env`:

```dotenv
INTAKE_OCR_ENABLED=true
INTAKE_OCR_LANGUAGE=vi
INTAKE_PARSE_TIMEOUT_SECONDS=120
```

Khởi động lại `python3 scripts/dev.py` và thử upload ảnh mẫu [hoa-don-chup-vat-8-ocr.png](../backend/data/samples/realistic/hoa-don-chup-vat-8-ocr.png) (trích đủ `9/9` trường, `3/3` dòng hàng hóa, kèm khung SVG bounding box trên ảnh).

## Kiểm chứng bằng ảnh của chính bạn

1. Dùng ảnh in rõ, thẳng, dưới 12 triệu điểm ảnh; không vượt quá 4 MiB/file.
2. So từng dòng ở chế độ **Văn bản đã đọc** và **Ảnh & khung OCR** (bấm vào nút nguồn ở từng trường để xem khung SVG tô sáng đúng vùng chữ trên ảnh).
3. Kiểm các lỗi nhầm chữ/số (`0/O`, `1/I`, dấu chấm nghìn) và tab **Kiểm tra** trước khi bấm **Phê duyệt**.
