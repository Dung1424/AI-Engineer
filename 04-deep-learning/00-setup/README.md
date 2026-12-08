# Môi trường PyTorch trên Mac

Chặng có môi trường riêng, không dùng chung `.venv` của chặng 3. Bộ đối chiếu dùng Python 3.9.6/macOS arm64; project khai báo Python 3.9–3.13, torch 2.7.1 và torchvision 0.22.1. Đây là bộ phiên bản được chọn để kiểm chứng bài học, không gọi là mới nhất.

## Cài một lần

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/04-deep-learning
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python 00-setup/check_environment.py
```

Nếu Python ngoài khoảng hỗ trợ, dùng bản phù hợp để tạo venv. Nâng pip trước để Python 3.9 với pip cũ cài được package editable. `requirements.txt` cài cả các thư viện lẫn `digit_dl` từ `project/src`.

Lần cài đầu cần mạng và dung lượng cho PyTorch cùng phụ thuộc. Sau đó các bài cốt lõi và dataset chữ số chạy offline. Không cần torchaudio, CUDA toolkit hoặc API key cho chặng này.

## Mỗi lần mở Terminal

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/04-deep-learning
source .venv/bin/activate
python 01-neurons-and-networks/example.py
```

Không tạo lại venv hoặc cài lại toàn bộ mỗi buổi. `deactivate` chỉ thoát môi trường, không xóa bài hoặc thư viện. Nếu thiếu module, kiểm tra đúng venv và chạy lại lệnh pip trong thư mục chặng.

## CPU trước, MPS sau

Project mặc định CPU để dễ đối chiếu và đủ cho dataset nhỏ. MPS là tùy chọn khi `torch.backends.mps.is_available()` báo True; CUDA không phải backend GPU cho Mac M1. Nếu chọn `--device mps` nhưng không sẵn sàng, đổi về `--device cpu`.

Dùng float32 cho input/model ở luồng MPS; ví dụ đạo hàm float64 trong bài tự làm chạy CPU. Chưa cần mixed precision hoặc nhiều DataLoader worker để làm các bài nền.

Lab transfer mặc định không tải model. `--pretrained` mới yêu cầu weights thật từ nguồn PyTorch, lần đầu khoảng 45 MB, cache trong `.torch-cache`. Nó không cần cho project TinyCNN từ đầu.

## Kiểm tra bài làm

```bash
python check_exercises.py --module 01
```

Ban đầu báo CHƯA XONG là đúng vì cần tự điền hàm. Đáp án có thể kiểm tra riêng bằng `--source solutions`, không dùng nó thay bài của mình. Xem [ENVIRONMENT.md](../ENVIRONMENT.md) nếu muốn đối chiếu bộ phiên bản đã chạy.
