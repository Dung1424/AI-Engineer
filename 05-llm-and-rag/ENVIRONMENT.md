# Môi trường và phạm vi đã kiểm chứng

Ngày đối chiếu **07/12/2026**, macOS arm64, Python 3.9.6. Bạn tạo `.venv` riêng theo [setup](00-setup/README.md), không cần dùng đường dẫn môi trường tạm của người biên soạn.

| Thành phần | Phiên bản core đã chạy |
| --- | --- |
| Python | 3.9.6 |
| numpy | 2.0.2 |
| scikit-learn | 1.6.1 |
| httpx | 0.28.1 |
| fastapi | 0.128.8 |
| pydantic | 2.13.5 |
| uvicorn | 0.39.0 |
| pytest | 8.4.2 |
| matplotlib | 3.9.4 |

requirements.txt cài project editable cùng phụ thuộc; sklearn cố định 1.6.1 để đồng nhất artifact. requirements-verified-py39.txt là snapshot đầy đủ của core, không chứa đường dẫn editable máy cá nhân. Nó không bảo đảm mọi Python/OS có cùng wheel hoặc phiên bản. Các phiên bản pin được chọn để kiểm chứng, không gọi là mới nhất.

Muốn đối chiếu gần hơn, từ thư mục chặng trong venv riêng:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements-verified-py39.txt
python 00-setup/check_environment.py
```

## Phần đã chạy

**8 lab cơ bản** chạy thành công; đáp án **12 hàm** đạt **8/8 phần**. Bài exercises vẫn để người học tự viết. **38 test project** đạt: chunk/offset, index/query, context/citation, API, input lỗi, provider contract/timeout/vector và cấu hình threshold. API test dùng client trong tiến trình, không mở server chạy lâu.

Tiny LM tùy chọn chạy CPU với **torch 2.7.1/Python3.9.6**, 300 optimizer steps, 12,168 tham số. Loss trên batch validation cố định giảm khoảng **3.7621→0.1033**. Văn bản nguồn giả lập lặp cùng mẫu câu; đây là kiểm tra đường học next-character, không là benchmark ngôn ngữ/chatbot. Đã kiểm tra mask không nhìn token tương lai và backward có gradient. Torch không nằm trong snapshot core;nếu muốn cài dùng extra neural như setup.

## Report offline

| Mục | Kết quả |
| --- | --- |
| Tài liệu/chunk | 8/8 trong corpus hiện tại |
| Dev/test questions | 5/10 |
| Backend/generator | TF-IDF/offline_extractive |
| Ngưỡng minh họa | 0.18, không cam kết tối ưu |
| Test document Recall@3 / MRR@3 | 1.0 / 1.0, chỉ câu answerable |
| Test fact-term coverage proxy | 1.0, không chứng minh claim đúng |
| Test abstention accuracy | 0.7, trên 10 câu |
| Quyết định từ chối sai | test-07, test-08, test-10 |

Report chi tiết có từng câu/nguồn/answer, mẫu số answered và fingerprint. Bộ tự biên soạn nhỏ có thiên lệch; metric retrieval/ID/từ khóa không chứng minh toàn hệ tốt. Không dùng các số này làm chất lượng LLM.

## Phần chưa có số đo model thật

Máy chưa có Ollama server tại địa chỉ local lúc kiểm tra. Adapter chat/embed được test bằng MockTransport,**chưa có đánh giá generation/semantic retrieval với model Ollama thực**. Project không tự tải model lớn hoặc chuyển mode ngầm. [Project README](project/README.md) hướng dẫn cấu hình/kết nối và chấm dev trước khi dùng test.
