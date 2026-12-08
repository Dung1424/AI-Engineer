# Chặng 4 — Deep Learning từ neuron tới API ảnh

**Bắt đầu ở [01.01 Từ ML sang Deep Learning](01-neurons-and-networks/lessons/01-from-ml-to-deep-learning.md).** Học bằng số nhỏ trước, rồi đọc code PyTorch và làm project ảnh. Chưa cần tải pretrained hoặc mở server ngay buổi đầu.

Chặng gồm **8 phần, 40 bài nhỏ, 80 câu luyện có đáp án riêng, 8 lab và 14 hàm tự viết**. Cuối chặng có project CNN nhận diện chữ số với training loop, validation, checkpoint, báo cáo lỗi và API upload ảnh.

## Thứ tự học

| Phần | Đi từ đâu tới đâu | Sau phần đó tự làm được gì |
| --- | --- | --- |
| [01 Neuron và mạng](01-neurons-and-networks/README.md) | Neuron, activation, layer, logits và loss. | Tính một forward, đếm tham số, ghép output với target/loss. |
| [02 Tensor và PyTorch](02-tensors-and-pytorch/README.md) | Shape/dtype/device, broadcast, Linear, Module, DataLoader. | Đọc một batch và tìm lỗi chiều trước khi train. |
| [03 Autograd và vòng học](03-autograd-and-training/README.md) | Chain rule tính tay, gradient, optimizer, step/epoch. | Viết và giải thích một vòng học thay vì chỉ gọi fit. |
| [04 Đánh giá và debug](04-validation-and-debugging/README.md) | train/eval, checkpoint, batch nhỏ, regularization, CPU/MPS. | Chọn trạng thái tốt nhất bằng validation, tìm lỗi đường học. |
| [05 Ảnh và CNN](05-images-and-cnn/README.md) | Pixel, kernel tính tay, padding/stride/pool, CNN, augmentation. | Theo một ảnh qua từng shape và hiểu phạm vi phân loại ảnh. |
| [06 Transfer learning](06-transfer-learning/README.md) | Weights đã học, freeze/head, transforms, fine-tune. | Kiểm tra lớp nào thật sự học và thiết kế phép so phù hợp. |
| [07 Project ảnh](07-image-project/README.md) | Hợp đồng dữ liệu, các module, train/report, artifact. | Tự train, đọc lỗi và lưu/nạp đúng model đã đánh giá. |
| [08 API và kiểm chứng](08-serving-and-next-steps/README.md) | Upload, lỗi đầu vào, test, bài tổng hợp và các nhánh tiếp. | Truy request tới score/nhãn và kiểm tra offline khớp HTTP. |

Đường chính để hoàn thành project là 01–05 rồi 07–08; phần 06 là nhánh riêng để học cách tận dụng weights có sẵn. Có thể học 06 theo đúng thứ tự sau khi đã hiểu CNN. Tuần 17–22 là lịch tham khảo, không phải hạn bắt buộc khi bạn mới học.

## Mỗi bài được học thế nào

Đọc giải thích, tự tính bộ số nhỏ rồi trả lời hai câu cuối. Chạy lab của phần để đối chiếu sau khi đã dự đoán đầu ra. Đọc docstring và viết hàm trong `exercises.py`; chỉ mở `solutions.py` khi cần so lại sau khi thử. Mỗi bài có mốc đủ để đi tiếp và đường sang bài kế.

Ví dụ sau khi [cài môi trường](00-setup/README.md), từ thư mục chặng:

```bash
python 01-neurons-and-networks/example.py
python check_exercises.py --module 01
```

Checker ban đầu báo CHƯA XONG vì bài của bạn còn TODO. `--source solutions` chỉ kiểm tra đáp án, không đánh dấu bạn đã hiểu. [PROGRESS.md](PROGRESS.md) giữ các ô để bạn tự ghi nhận sau khi giải thích được.

## Hai mức thực hành

Mức nhỏ dùng neuron, đường 2x+1, batch XOR, kernel 2×2 và các tensor có thể tự tính. Mục đích là hiểu cơ chế; không dùng chúng để báo chất lượng dự đoán ngoài đời.

Hình activation, phép trượt kernel và ảnh chữ số nằm ngay trong bài liên quan. Có thể tạo lại bằng `python build_visuals.py` sau khi cài môi trường.

Project dùng [sklearn digits](data/README.md): 1,797 ảnh chữ số viết tay 8×8 đi kèm thư viện, có 10 nhãn. TinyCNN học từ đầu trên CPU, không cần tải dataset riêng hoặc có API key. Một baseline logistic regression giúp bạn thấy CNN cần được so với phương án đơn giản, không tự thắng nhờ tên Deep Learning.

Lab transfer mặc định dùng weights ngẫu nhiên để kiểm tra cấu trúc/freeze. Chỉ khi chạy `python 06-transfer-learning/example.py --pretrained` mới tải/nạp weights ResNet18 thật, lần đầu khoảng 45 MB. Một step trên bốn ảnh của lab chưa là đánh giá chất lượng transfer learning.

## Luồng cuối chặng

```mermaid
flowchart TD
    A["Ảnh và nhãn, chia train/validation/test"] --> B["Train: batch → logits → loss"]
    B --> C["Backward và optimizer step"]
    C --> D["Validation sau epoch"]
    D -->|Còn epoch| B
    D -->|Chốt theo validation| E["Khôi phục checkpoint đã chọn"]
    E --> F["Chấm test, so baseline, viết lỗi"]
    F --> G["Lưu state_dict và hợp đồng ảnh/lớp"]
    G --> H["API nạp một lần"]
    I["Ảnh PNG/JPEG mới"] --> J["Kiểm tra và cùng preprocessing"]
    J --> H
    H --> K["Eval, inference_mode, logits → score → nhãn"]
```

Luồng này giữ các nguyên tắc chặng ML, đồng thời mở rõ bên trong fit: batch, gradient và optimizer. API không tự học từ request. [Project README](project/README.md) chỉ từng module và giải thích các mã lỗi.

## Chạy project khi học tới phần 07

```bash
digit-dl-train
digit-dl-export
python -m pytest project/tests -q
```

Kết quả mặc định tại `outputs/digit-capstone/`. Khi đã đọc hướng dẫn API:

```bash
python -m uvicorn digit_dl.api:app --host 127.0.0.1 --port 8002
```

Mở http://127.0.0.1:8002/docs và dừng bằng Ctrl+C sau khi thử. Lệnh này mới mở server; các lệnh lab/checker/train không mở cổng.

## Mốc hoàn thành và giới hạn

Bạn tự tính được một neuron/gradient, giải thích tensor và training loop, chọn checkpoint bằng validation, tính shape CNN, phân biệt pretrained/fine-tune và giữ cùng preprocessing khi phục vụ. Bạn đọc được một lỗi và nêu điều kiện khiến kết quả không còn đáng tin.

Project phân loại ảnh một chữ số đã cắt; chưa phải OCR trang giấy, detection/segmentation hoặc bộ nhận diện mọi ảnh. [Bản đồ kiến trúc](ARCHITECTURE_MAP.md) đặt CNN, RNN/LSTM/GRU và Transformer vào đúng vai trò; chặng 5 sẽ tiếp tục nền LLM/RAG. Không cần tự train một model khổng lồ để hoàn thành nền này.

[Bài luyện](WORKBOOK.md) · [Đáp án](WORKBOOK_ANSWERS.md) · [Từ vựng](GLOSSARY.md) · [Tiến độ](PROGRESS.md) · [Nguồn chính thức](SOURCES.md) · [Môi trường đối chiếu](ENVIRONMENT.md)
