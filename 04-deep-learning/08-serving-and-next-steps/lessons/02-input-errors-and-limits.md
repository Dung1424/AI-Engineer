# Bài 08.02 — Giao ước upload và các lỗi có thể thử

## 1. Đừng bao giờ tin đuôi tệp `.png` — hãy xác thực nội dung thật!

Một sai lầm bảo mật và ổn định rất phổ biến khi xây API nhận ảnh là chỉ kiểm tra `filename.endswith(".png")` hoặc tin vào header `Content-Type: image/png`.

Nếu ai đó tạo một tệp văn bản `"xin chao"` rồi đổi tên thành `fake.png` và gửi lên:
- Đuôi tệp là `.png`, nhưng **các byte bên trong hoàn toàn không phải định dạng ảnh PNG hợp lệ!**
- Cách xử lý đúng chuẩn trong FastAPI:
  1. **Kiểm tra giới hạn dung lượng (max bytes)** trước để chống tràn RAM (trả **`413 Payload Too Large`** nếu vượt ngưỡng).
  2. **Kiểm tra tệp rỗng** (trả **`400 Bad Request`**).
  3. **Giải mã thật sự bằng thư viện ảnh (như `PIL.Image.open(...).verify()` / `load()`):** nếu tệp text giả danh `.png` hoặc ảnh hỏng byte → bắt ngoại lệ rõ ràng và trả **`400` / `422`** với thông báo dễ hiểu thay vì sập server với **`500 Internal Server Error`**!

| Tình huống upload | Mã HTTP kỳ vọng | Vì sao quan trọng? |
| --- | :---: | --- |
| Ảnh PNG/JPEG hợp lệ | `200 OK` | Chạy suy luận thành công (nhưng **CHƯA xác nhận nhãn dự đoán là đúng sự thật!**) |
| Tệp rỗng hoặc text đổi tên `.png` | `400` / `422` | Báo rõ lỗi từ phía đầu vào, không để crash `500` |
| Tệp quá lớn (ví dụ > 5 MB) | `413` | Chống tấn công làm tràn bộ nhớ server |
| Thiếu field `file` trong form | `422` | FastAPI/Pydantic tự chặn sai hợp đồng request |

## 2. Nhắc lại phân biệt quan trọng: `HTTP 200` ≠ "Dự đoán đúng sự thật"

- `HTTP 200` chỉ là tín hiệu **tầng giao thức web**: ảnh giải mã được, model chạy không lỗi và trả về JSON đúng định dạng.
- Chữ số thật trên ảnh có khớp với `predicted_label` hay không là chuyện **chất lượng mô hình** — chỉ biết được khi có nhãn thật (ground truth) để đối chiếu!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây kiểm tra chữ ký byte đầu tệp (*magic bytes* của PNG là `\x89PNG\r\n\x1a\n` và JPEG là `\xff\xd8\xff`) để phát hiện ngay tệp text giả danh `.png`:

```python
def inspect_image_header(filename: str, raw_bytes: bytes, max_bytes: int = 2_000_000) -> tuple[int, str]:
    if not raw_bytes:
        return 400, "Tệp rỗng."
    if len(raw_bytes) > max_bytes:
        return 413, "Tệp vượt quá dung lượng cho phép."
    is_png = raw_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    is_jpeg = raw_bytes.startswith(b"\xff\xd8\xff")
    if not (is_png or is_jpeg):
        return 400, f"Tệp '{filename}' không có chữ ký ảnh PNG/JPEG hợp lệ!"
    return 200, "Định dạng byte hợp lệ (bước tiếp theo: giải mã đầy đủ bằng Pillow)."


cases = [
    ("fake.png", b"day la file text doi ten thanh png"),
    ("empty.png", b""),
    ("real_header.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"),
]
for name, data in cases:
    status, msg = inspect_image_header(name, data)
    print(f"{name:16s} -> HTTP {status} | {msg}")
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** Khi nhận tệp MP4 upload vào kho video, backend vừa giới hạn dung lượng, vừa mở thử bằng OpenCV/ffprobe để xác nhận video có luồng hình hợp lệ trước khi lưu vào thư viện — nhờ đó tệp rác đổi đuôi `.mp4` bị chặn sạch ngay ở cửa ngõ.

## 5. Tự kiểm tra

**08.02A.** File text đổi tên .png có được coi là PNG hợp lệ không?

**08.02B.** HTTP 200 có xác nhận dự đoán đúng nhãn thật không?

---

**Đáp án ngắn:**

- **08.02A:** **Không.** Chỉ đổi đuôi tên tệp không làm dữ liệu bên trong trở thành ảnh PNG hợp lệ; API phải kiểm tra và giải mã nội dung ảnh thật sự (và trả lỗi 4xx nếu hỏng).
- **08.02B:** **Không.** `HTTP 200` chỉ xác nhận request hợp lệ và server trả về dự đoán thành công về mặt kỹ thuật, không hề chứng minh nhãn dự đoán trùng với nhãn thật của bức ảnh.

[Mục lục phần](../README.md) · [Bài trước](../../08-serving-and-next-steps/lessons/01-upload-api-flow.md) · [Bài tiếp](../../08-serving-and-next-steps/lessons/03-tests-and-serving-consistency.md)
