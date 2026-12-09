# Chuẩn bị và kiểm model

## Model thực sự đang dùng

| Kind | Model / nguồn | Không gian |
| --- | --- | --- |
| `text` | [paraphrase-multilingual-MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) | 384 chiều; cửa sổ 128 token |
| `image` | [ViT-B/32 CLIP OpenAI qua timm](https://huggingface.co/timm/vit_base_patch32_clip_224.openai) | 512 chiều; 77 token gồm token đặc biệt; ảnh 224px theo preprocessing |

Model văn bản dùng Sentence Transformers, model ảnh dùng OpenCLIP. CLIP phải dùng cấu hình **QuickGELU**, mean/std và preprocessing khớp checkpoint; một tên kiến trúc gần giống chưa đủ bảo đảm tương đương.

## Cài và tải

Sau khi cài thư viện theo README, từ `backend/`:

```bash
.venv/bin/semantic-search prepare-models --kind text
.venv/bin/semantic-search prepare-models --kind image
```

Hoặc `prepare-models` để tải cả hai. Không cần API key. Nguồn tải là HTTPS của model repository, revision đã cố định trong `providers/bundles.py`; không nhận model URL từ người dùng qua API.

| Bộ model | Revision đã cố định | SHA-256 trọng số |
| --- | --- | --- |
| MiniLM | `e8f8c211226b894fcb81acc59f3b34ba3efd5f42` | `eaa086f0ffee582aeb45b36e34cdd1fe2d6de2bef61f8a559a1bbc9bd955917b` |
| CLIP | `a6f597a30f7b82c51704746581f9a4e41421e878` | `e6d1bd7789aa45192b3bf90570a789b478bae1b74ebcce7eddd908e83a2b7c31` |

Trọng số safetensors lần lượt khoảng 470,6 MB và 605,1 MB; còn có tokenizer/config. Tải vào thư mục tạm, kiểm hash trọng số, ghi manifest kích thước/hash các file, rồi đổi tên thư mục khi hoàn tất. Mất mạng giữa chừng không tạo một bundle “ready” nửa vời; chạy lại sẽ tải lại phần bộ model chưa hoàn tất, không hỗ trợ resume từng byte.

Manifest nhận diện revision của bộ file; fingerprint chỉ mục còn nhận diện recipe chia đoạn/preprocessing. Sửa cách chia đoạn không bắt buộc tải lại cùng trọng số, nhưng phải tạo lại chỉ mục.

Manifest và metadata chỉ nằm trong `backend/runtime/models/`, được bỏ qua bởi Git. Model không được commit; người khác chạy lệnh chuẩn bị để có cùng revision.

## Khi inference

Status trên UI kiểm các file/kích thước/manifest để phản hồi nhanh. Worker kiểm hash toàn bộ bundle trước khi nạp, chỉ dùng file local, không bật `trust_remote_code`, chỉ nạp trọng số safetensors. Nếu kiểm hash hoặc inference lỗi, trả unavailable/error thay vì score giả.

Worker đặt `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`. Tạo chỉ mục và tìm kiếm không tải model tự động. Nếu tải xong trong lúc server đang chạy, bấm **Tải lại thư viện** để cập nhật badge.

## Cấu hình tùy chọn

Sao chép `backend/.env.example` thành `.env` nếu cần đổi đường dẫn. `SEARCH_MODEL_DIRECTORY` trỏ tới thư mục chứa hai thư mục con `text/`, `image/`. Đường dẫn tương đối được tính từ `backend/`, không từ terminal bất kỳ.

Khi đổi **model, tokenizer, chia đoạn, pooling hoặc preprocessing**, cập nhật recipe fingerprint và tạo lại chỉ mục. Chỉ đổi file weights nhưng giữ fingerprint cũ sẽ làm mất ý nghĩa so sánh; kiểm hash giúp phát hiện thay đổi không đúng recipe.

## Gặp lỗi thì kiểm theo thứ tự

1. **Chưa cài đúng môi trường:** dùng `.venv/bin/python -m pip check`, xác nhận Python 3.9–3.13 và package theo lock của môi trường đã kiểm. Python 3.14 không nằm trong dải repo.
2. **Mạng/chứng chỉ khi tải:** kiểm kết nối tới Hugging Face và chứng chỉ hệ thống. CLI dùng CA bundle certifi; không tắt kiểm SSL để tải cho xong. Khắc phục mạng rồi chạy lại.
3. **Bundle cũ không hợp lệ:** dừng phiên server của repo; đổi tên thư mục kind bị lỗi sang một tên dự phòng bên ngoài thư mục model, rồi chạy lại lệnh tải. Không sửa manifest để bỏ qua lỗi hash.
4. **`worker_busy` / `worker_timeout`:** đợi thao tác trước hoàn tất; giảm số dữ liệu, đóng tác vụ model khác. Có thể tăng `SEARCH_WORKER_TIMEOUT_SECONDS` tối đa 300, rồi khởi động lại server. Không tăng số API workers trên máy ít RAM.
5. **Đổi cổng:** dùng `scripts/dev.py --api-port ... --web-port ...` để cập nhật đồng thời proxy và Origin. Không chỉ sửa URL trong frontend.

Khởi động đầu tiên có thể chậm vì nạp thư viện/model. Thiết kế process theo thao tác ưu tiên giải phóng RAM và giới hạn thời gian ở bản local; dịch vụ có tải lớn thường giữ model trong worker lâu dài và dùng hàng đợi.

## Tài liệu gốc

- [Model card MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
- [Sentence Transformers: tính embedding](https://www.sbert.net/examples/sentence_transformer/applications/computing-embeddings/README.html)
- [Sentence Transformers: semantic search](https://www.sbert.net/examples/sentence_transformer/applications/semantic-search/README.html)
- [OpenCLIP: load model, encode text/image](https://github.com/mlfoundations/open_clip)
- [Model card và config checkpoint CLIP](https://huggingface.co/timm/vit_base_patch32_clip_224.openai)

Các phiên bản runtime đã kiểm được giữ trong `backend/requirements-lock.txt` và `frontend/package-lock.json`; tài liệu trực tuyến có thể mô tả API mới hơn, nên xem code đang khóa trước khi chép ví dụ mới.
