# Chuẩn bị model và hiểu phạm vi

## Model phân loại chạy ngay trên Mac

Repo dùng `torch==2.7.1`, `torchvision==0.22.1` và trọng số `MobileNet_V3_Small_Weights.IMAGENET1K_V1`. Đã cài và chạy inference CPU trên Python 3.9.6/macOS arm64. Không cần GPU/MPS cho các ảnh mẫu này.

Trong `backend`, sau khi cài `.venv`:

```bash
source .venv/bin/activate
image-review prepare-model
```

Nguồn cố định: `https://download.pytorch.org/models/mobilenet_v3_small-047dcff4.pth`. CLI kiểm full SHA-256:

```text
047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f
```

Model và manifest ở `backend/runtime/classifier`. Không có hoặc hash sai thì provider trả unavailable, không chạy random weights hoặc tải ngầm. Trọng số chỉ được nạp bằng `weights_only=True`, CPU, strict state dict. API không nhận đường dẫn model hoặc URL do người dùng truyền.

Mạng nhận tensor batch `[1,3,224,224]` sau preprocess torchvision tương ứng: resize/crop trung tâm, chuẩn hóa theo bộ trọng số. Vì chỉ có crop nên không bảo đảm nhìn đủ vật thể ở mép ảnh. Nhãn gốc giữ tiếng Anh trong metadata; các nhãn có mapping hiển thị tiếng Việt, nhãn chưa dịch dùng mã lớp ImageNet. Dịch nhãn không thay đổi score.

Model này học ImageNet, chưa fine-tune cho kho ảnh của bạn và không có lớp “ảnh ngoài phạm vi” chung. Có thể tự tin đoán sai. Việc chạy inference thành công chỉ kiểm chứng giao thức, không chứng minh độ chính xác ứng dụng.

## Adapter kiểm tra nội dung NSFW tùy chọn

Mặc định **chưa bật**, **chưa cài extra safety hoặc chạy model NSFW thật trong lần kiểm**. Màn hình duyệt thủ công vẫn hoạt động và nói rõ phần nội dung chưa được model đánh giá.

Adapter hỗ trợ bundle `Falconsai/nsfw_image_detection` có hai nhãn `normal` và `nsfw`, tải theo commit cụ thể. Bộ model này không thay thế policy toàn diện về ảnh: điểm NSFW thấp không kiểm tra bản quyền, bạo lực, nội dung thù ghét hoặc các trường hợp khác.

Nếu muốn tự chuẩn bị, đọc model card và chọn **commit SHA đầy đủ 40 ký tự** từ repository chính thức. Trong `backend`:

```bash
python -m pip install -e '.[safety]'
```

Tại thư mục repo, thay placeholder bằng commit thực đã chọn:

```bash
backend/.venv/bin/python scripts/prepare_safety.py --revision COMMIT_SHA_40_CHARACTERS
```

Script tải đúng `config.json`, `preprocessor_config.json`, `model.safetensors`, ghi manifest gồm revision và SHA-256 từng file vào `runtime/safety-model`. Không dùng `main` trôi nổi, không trộn bundle vào thư mục đã có dữ liệu. Bước này có thể tải hàng trăm MB và cần mạng tới Hugging Face; chưa được thực thi như một phần kiểm model thật ở repo này.

Sau khi kiểm được bundle và inference, đặt trong `.env`:

```dotenv
LENS_SAFETY_ENABLED=true
LENS_SAFETY_DIRECTORY=runtime/safety-model
```

Khởi động lại server. Provider chỉ đọc local, kiểm manifest/hash và id2label, tắt remote code, yêu cầu safetensors. Không có bundle hoặc lỗi thì score null và tạo tín hiệu chưa đánh giá. Trạng thái “đã bật cấu hình” không chứng minh model đã chạy; xem status trong kết quả từng ảnh.

Ngưỡng NSFW 0,6 chỉ là ngưỡng tham khảo của `local-v1` để **chuyển người xem lại**, chưa được hiệu chỉnh trên dữ liệu của bạn. Không tự approved/rejected bằng ngưỡng. Khi thay model/recipe, phân tích lại ảnh để tạo snapshot mới rồi duyệt lại.

## Không đưa vào Git

`backend/runtime`, DB, `.venv`, model, cache, node_modules và build output được ignore. Khi chuyển máy, cài dependencies bằng lock/snapshot và chuẩn bị model bằng CLI; không copy nguyên thư viện Python hoặc model vào source tree được commit.
