# Môi trường và kết quả đối chiếu

Đã chạy ngày **07/12/2026**, macOS arm64, Python **3.9.6**, CPU. MPS và CUDA báo không sẵn sàng trong môi trường kiểm chứng này; các lệnh chọn MPS được hướng dẫn theo khả năng runtime, chưa có báo cáo chất lượng/tốc độ MPS để so với CPU.

| Thành phần | Phiên bản đã chạy |
| --- | --- |
| Python | 3.9.6 |
| PyTorch | 2.7.1 |
| torchvision | 0.22.1 |
| NumPy | 2.0.2 |
| scikit-learn | 1.6.1 |
| Pillow | 11.3.0 |
| FastAPI | 0.128.8 |
| Pydantic | 2.13.5 |
| Matplotlib | 3.9.4 |
| pytest | 8.4.2 |
| HTTPX | 0.28.1 |

[requirements.txt](requirements.txt) cài package editable và các phụ thuộc trong pyproject; torch/torchvision/sklearn được pin. [requirements-verified-py39.txt](requirements-verified-py39.txt) lưu toàn bộ bộ phiên bản đã chạy, không chứa đường dẫn editable máy cá nhân. Đây là snapshot Python 3.9/macOS arm64, không bảo đảm một Python/OS khác dùng đúng mọi wheel/phiên bản.

Muốn đối chiếu gần hơn, từ thư mục chặng trong venv riêng:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements-verified-py39.txt
python 00-setup/check_environment.py
```

## Các kiểm tra đã thực hiện

Tám lab cơ bản chạy thành công. Lab 06 còn được chạy với `--pretrained`, nạp bộ weights ResNet18 IMAGENET1K_V1 từ PyTorch: chỉ head có 5,130 parameter trainable được cập nhật, backbone parameters và buffers giữ nguyên. Thí nghiệm bốn ảnh/một step này xác nhận cơ chế, chưa đo chất lượng transfer.

Đáp án code đạt **8/8 phần** (14 hàm). Bài của người học vẫn để các chỗ tự viết. **24 test project** đạt, kiểm tra data/split, preprocessing, gradient, mode/state, checkpoint selection, freeze, metadata và API. Tests không yêu cầu mở server.

## Lần train CNN đối chiếu

| Mục | Giá trị |
| --- | --- |
| Số ảnh train / validation / test | 1,077 / 360 / 360 |
| Số tham số TinyCNN | 34,378 |
| Thiết bị / seed | CPU / 42 |
| Optimizer / lr / batch | Adam / 0.001 / 64 |
| Epoch chạy / epoch chọn bằng validation loss | 12 / 12 |
| Test CNN accuracy | 0.9611 |
| Test CNN macro F1 | 0.9607 |
| Test logistic baseline accuracy | 0.9583 |
| Test majority baseline accuracy | 0.1000 |
| Số ảnh test sai của CNN | 14 |

Đó là kết quả trên một split của bộ chữ số nhỏ, không phải cam kết trên ảnh chụp thật. Baseline chênh một ảnh không tạo kết luận chung về kiến trúc. Score/epoch có thể thay đổi khi đổi môi trường, dữ liệu hoặc cấu hình; report của chính lần chạy là dữ liệu đối chiếu.

API dùng client trong tiến trình đã được so với offline; chưa cần và chưa tự mở một server chạy lâu. [Project README](project/README.md) có lệnh để bạn mở port 8002 khi học tới phần API.
