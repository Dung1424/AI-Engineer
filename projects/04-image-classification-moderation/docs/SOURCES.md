# Tài liệu gốc và dữ liệu tham khảo

Đối chiếu ngày 08/12/2026. API provider được viết theo tài liệu của phiên bản dùng trong repo, không suy ra chất lượng ứng dụng từ benchmark ImageNet.

| Chủ đề | Nguồn |
| --- | --- |
| MobileNetV3 và preprocess | [Torchvision 0.22: mobilenet_v3_small](https://docs.pytorch.org/vision/0.22/models/generated/torchvision.models.mobilenet_v3_small.html) |
| Code định nghĩa weights/URL | [pytorch/vision: mobilenetv3.py](https://github.com/pytorch/vision/blob/v0.22.1/torchvision/models/mobilenetv3.py) |
| Model NSFW tùy chọn | [Falconsai/nsfw_image_detection model card](https://huggingface.co/Falconsai/nsfw_image_detection) và [config/id2label](https://huggingface.co/Falconsai/nsfw_image_detection/blob/main/config.json) |
| Local bundle tải theo revision | [Hugging Face Hub: download files](https://huggingface.co/docs/huggingface_hub/guides/download) |
| Xử lý EXIF/ảnh | [Pillow ImageOps](https://pillow.readthedocs.io/en/stable/reference/ImageOps.html) |
| Transaction SQLite | [SQLite transactions](https://www.sqlite.org/lang_transaction.html) |
| Nguồn/giấy phép ảnh mẫu | [backend/data/README.md](../backend/data/README.md), kèm bản attribution upstream |

Trọng số classifier được kiểm full hash và nạp weights-only. Bundle NSFW, khi người học chủ động chuẩn bị, dùng commit cụ thể, safetensors và fingerprint; không chạy remote model code. Điều đó giúp tái lập/giao ước tải model, không tự làm model chính xác hay đáp ứng mọi policy.
