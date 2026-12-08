# Project Deep Learning — Nhận diện một chữ số trong ảnh

Đầu vào là một ảnh đã cắt chứa **một chữ số 0–9**, dạng chữ sáng/nền tối gần nguồn sklearn digits. TinyCNN trả 10 logits; service chuyển thành score và nhãn. Project dùng ảnh quan sát từ bộ dữ liệu nhỏ đi kèm thư viện, không phải model OCR cho trang giấy hoặc ảnh điện thoại bất kỳ.

Luồng chính học CNN **từ đầu**, chạy CPU và không tải dataset/weights qua mạng sau khi cài thư viện. Phần transfer có lab riêng; không gọi CNN này là model pretrained.

## Các module chịu trách nhiệm gì

Các file sau nằm trong `src/digit_dl/`:

| File | Trách nhiệm |
| --- | --- |
| `config.py` | Hợp đồng ảnh/lớp, phiên bản, giới hạn và đường dẫn mặc định. |
| `runtime.py` | Seed và chọn CPU/MPS/CUDA theo tính khả dụng. |
| `data.py` | Đọc digits, chia chỉ số tập, Dataset và DataLoader. |
| `preprocessing.py` | Giải mã/kiểm tra ảnh, xử lý EXIF/alpha, đổi tensor; dùng chung train/serve. |
| `models.py` | Kiến trúc TinyCNN, trả logits. |
| `engine.py` | Một train epoch, evaluate và chọn state theo validation. |
| `training.py` | Điều phối thí nghiệm, baseline, test cuối và xuất kết quả. |
| `evaluation.py` | Accuracy, macro F1, bảng từng lớp và confusion matrix có thứ tự. |
| `reporting.py` | Report, lịch sử, bảng lỗi, manifest, model card và hình. |
| `artifacts.py` | Lưu/nạp state_dict cùng metadata, kiểm tra hợp đồng. |
| `service.py` | Nạp checkpoint một lần, dự đoán từ bytes ảnh. |
| `schemas.py` | Response công khai. |
| `api.py` | Lifespan, route upload, health và chuyển lỗi sang HTTP. |
| `export_sample.py` | Xuất một ảnh test để thử đường offline/API. |
| `transfer.py` | Helper của lab freeze/head; chỉ tải weights khi được chọn. |

`tests/` kiểm tra hành vi giữa các module. `pyproject.toml` khai báo package và lệnh CLI. Tách module theo trách nhiệm; không tạo database/repository layer vì hiện chưa có nghiệp vụ lưu bản ghi database.

## Luồng train và lựa chọn

[Dataset](../data/README.md) gồm 1,797 ảnh 8×8. Chia stratified seed 42: **1,077 train / 360 validation / 360 test**. Các tập rời nhau theo chỉ số ảnh; cách này chưa bảo đảm độc lập theo người viết. Mục tiêu đánh giá trên người viết mới cần nguồn và cách chia khác.

Mỗi ảnh gốc có pixel 0–16, đổi thành uint8 0–255, ảnh xám resize 32×32 bilinear, ToTensor về [0,1], normalize mean/std 0.5. Biến đổi này cố định, không lấy thống kê từ test. Project chưa thêm augmentation ngẫu nhiên.

Mỗi epoch gồm 17 batch train (64 mẫu/batch trừ batch cuối). Train mode, xóa gradient, forward/loss, backward, optimizer step. Sau epoch chạy validation bằng eval/inference_mode. Tối đa 12 epoch mặc định, Adam lr 0.001; giữ bản sao state có **validation loss nhỏ nhất**, hòa chọn epoch sớm hơn. Khôi phục state đó trước đánh giá cuối. Không refit thêm train+validation.

Baseline đoán lớp phổ biến lấy lớp từ train. Baseline logistic regression dùng 64 pixel gốc và StandardScaler fit train-only, C=1 cố định từ đầu. Chỉ sau khi chốt mới chấm test CNN và các baseline đã khai báo; không dùng bảng test để chọn lại kiến trúc hoặc cấu hình.

## Kiến trúc CNN

| Bước | Shape đầu ra với batch N | Tham số |
| --- | --- | --- |
| Input | `[N,1,32,32]` | 0 |
| Conv2d 1→8, kernel 3, padding 1 | `[N,8,32,32]` | 80 |
| ReLU và MaxPool2d 2 | `[N,8,16,16]` | 0 |
| Conv2d 8→16, kernel 3, padding 1 | `[N,16,16,16]` | 1,168 |
| ReLU và MaxPool2d 2 | `[N,16,8,8]` | 0 |
| Flatten | `[N,1024]` | 0 |
| Linear 1024→32, ReLU, Dropout 0.1 | `[N,32]` | 32,800 |
| Linear 32→10 | `[N,10]` logits | 330 |

Tổng **34,378 tham số**. CrossEntropyLoss nhận logits và target `[N]` long, nhãn 0–9; không softmax trước loss. Softmax chỉ dùng khi cần score ở đánh giá/service.

## Cài và chạy từ thư mục chặng

Làm [00-setup](../00-setup/README.md) một lần. Các lệnh sau chạy ở **04-deep-learning**, không phải project:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/04-deep-learning
source .venv/bin/activate
digit-dl-train
digit-dl-export
```

Có thể gọi `python -m digit_dl.training` nếu muốn qua module. Muốn giữ một lần thử riêng:

```bash
digit-dl-train --epochs 12 --device cpu --output outputs/run-02
```

Chạy lại cùng output sẽ ghi đè kết quả. MPS là tùy chọn `--device mps` khi sẵn sàng; số đối chiếu hiện được đo trên CPU. Đường dẫn mặc định dựa trên checkout editable; đóng gói triển khai cần chỉ định artifact/output có chủ đích.

## Đọc các file kết quả

Mặc định trong `outputs/digit-capstone/`:

| File | Đọc để biết gì |
| --- | --- |
| `report.json` | Split, hash dữ liệu, cấu hình, epoch chọn, phiên bản/device, baseline và test metric. |
| `history.json` | Train/validation loss và validation accuracy từng epoch. |
| `errors.csv` | ID ảnh sai, nhãn thật/dự đoán và score; dùng để nhìn lại ảnh. |
| `split_manifest.csv` | ID ảnh nào thuộc train/validation/test. |
| `model_card.md` | Miền sử dụng, preprocessing, cách chọn và giới hạn. |
| `model.pt` | state_dict cùng kiến trúc/classes/preprocessing/version. |
| `training_curves.png` | Hai đường loss và accuracy validation; epoch được chọn. |
| `test_confusion_matrix.png` | Các loại nhầm của checkpoint đã chốt. |
| `sample.png` | Ảnh mẫu do `digit-dl-export` tạo để thử API. |

Lần CPU đối chiếu: epoch chọn 12, CNN test accuracy 0.9611, macro F1 0.9607, 14 lỗi; logistic baseline accuracy 0.9583. Chênh một ảnh trên test nhỏ chưa chứng minh CNN thắng chung. Xem [ENVIRONMENT.md](../ENVIRONMENT.md) để biết điều kiện; không diễn giải các số này thành chất lượng trên ảnh đời thực bất kỳ.

Sau khi dùng lỗi test để hướng dẫn thay đổi, coi đó là vòng phát triển mới. Đánh giá độc lập cuối cần protocol/dữ liệu chưa dùng để lựa chọn, không báo cùng test như chưa từng xem.

## Từ request tới response

```mermaid
sequenceDiagram
    participant U as Người gọi
    participant A as API upload
    participant S as PredictionService
    participant M as CNN đã nạp
    Note over A,M: Khởi động: nạp checkpoint, kiểm tra metadata, eval
    U->>A: POST /predict kèm file
    A->>A: Giới hạn byte và model sẵn sàng
    A->>S: Bytes ảnh
    S->>S: Kiểm tra định dạng/pixel, cùng transform
    S->>M: Tensor [1,1,32,32]
    M-->>S: Logits mười lớp
    S->>S: Softmax, argmax, ánh xạ classes
    S-->>A: Nhãn, score, phân bố và version
    A-->>U: JSON hoặc mã lỗi đã định
```

Service dùng CPU eval/inference_mode và giữ weights/buffers. Không gọi backward hoặc optimizer trong request. Dữ liệu mới chưa nhãn không tự làm model học thêm.

## Chạy API và thử ảnh

```bash
python -m uvicorn digit_dl.api:app --host 127.0.0.1 --port 8002
```

Mở http://127.0.0.1:8002/docs hoặc dùng Terminal thứ hai:

```bash
curl http://127.0.0.1:8002/health
curl -X POST http://127.0.0.1:8002/predict \
  -F 'file=@outputs/digit-capstone/sample.png'
```

Response mẫu rút gọn về ý nghĩa: `label` là chuỗi chữ số, `predicted_probability` là score lớn nhất, `probabilities` có đủ khóa `"0"` tới `"9"`, `model_version` xác định model đang phục vụ. Trên ảnh mẫu mặc định ở lần đối chiếu, nhãn thật và dự đoán đều là 5, score khoảng 0.9908. Đây là một ví dụ kiểm tra đường đi; không dùng một ảnh làm báo cáo chất lượng.

PNG/JPEG được xác định theo nội dung, không tin riêng tên file/Content-Type. Giới hạn 2 MiB và 1,048,576 pixel. File không được lưu theo tên do người dùng gửi. Ảnh có alpha được ghép nền đen trước đổi xám; EXIF orientation được xử lý.

| Tình huống | Mã HTTP |
| --- | --- |
| Ảnh hợp lệ, model đã có | 200 |
| Thiếu file hoặc ảnh hỏng/không giải mã được | 422 |
| File quá byte hoặc pixel | 413 |
| Ảnh thật nhưng định dạng không hỗ trợ, ví dụ GIF | 415 |
| Chưa có checkpoint lúc khởi động | 503 |

Checkpoint hỏng/sai giao ước làm startup thất bại. Train sau khi đã khởi động API chưa model cần khởi động lại. Dừng server bằng **Ctrl+C**. Muốn nạp checkpoint khác, đặt `DIGIT_DL_CHECKPOINT` trước khi chạy:

```bash
export DIGIT_DL_CHECKPOINT="$PWD/outputs/run-02/model.pt"
python -m uvicorn digit_dl.api:app --host 127.0.0.1 --port 8002
```

Giới hạn trong route không thay giới hạn request của proxy/server; multipart có thể được parser nhận trước bước kiểm tra này. Khi triển khai thật còn cần giới hạn tài nguyên/lưu lượng, auth, monitoring và quy trình cập nhật/rollback.

## Checkpoint và tính nhất quán

Loader dùng `torch.load(..., weights_only=True, map_location="cpu")`, tạo đúng TinyCNN, kiểm tra metadata và load state strict. Chỉ nạp checkpoint từ nguồn kiểm soát; weights_only giảm phạm vi giải tuần tự nhưng không phải bảo đảm cho mọi file lạ. API không có chức năng upload model.

Giữ cùng phiên bản torch và giao ước khi nạp. Chuyển phiên bản cần kiểm chứng lại, không sửa metadata để qua lỗi. Artifact này phục vụ inference; chưa chứa optimizer/RNG/scheduler state để resume chính xác một buổi train bị ngắt.

## Test

```bash
python -m pytest project/tests -q
```

Bộ kiểm tra gồm split rời nhau, tensor dataset/API trùng nhau, gradient đúng tính tay, evaluate không đổi state, step có đổi weights, khôi phục đúng best epoch, metric đủ lớp, backbone/buffers freeze đúng, artifact sai metadata và hành vi API. Test API dùng client trong tiến trình nên không mở cổng. Test cơ chế có thể dùng model khởi tạo; chất lượng model thật được đo riêng bằng report.

Softmax chưa được hiệu chuẩn; model chưa có bộ từ chối ngoài miền. Nó có thể ép ảnh mèo/trang giấy vào một chữ số với score cao. Nêu rõ giới hạn này khi mô tả sản phẩm, và bổ sung dữ liệu/protocol riêng nếu muốn mở rộng.

[Học từng bước của project](../07-image-project/README.md) · [Mục lục chặng](../README.md)
