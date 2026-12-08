# Môi trường chặng LLM và RAG

Core dùng Python 3.9–3.13, NumPy, scikit-learn, HTTPX, FastAPI và Pydantic. Bộ đối chiếu đã chạy trên Python 3.9.6/macOS arm64. Mỗi chặng có venv riêng, tránh trộn phụ thuộc với chặng trước.

## Cài một lần

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/05-llm-and-rag
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python 00-setup/check_environment.py
```

Chạy requirements **từ thư mục chặng** vì nó cài `-e ./project[dev]`. Nâng pip để bản pip cũ của Python 3.9 hỗ trợ editable project. Nếu thiếu module `library_rag`, kiểm tra venv/cwd và việc cài đã hoàn tất.

Lần cài đầu cần mạng tải thư viện. Sau đó core/corpus/lab cơ bản chạy offline, không cần API key hoặc model service. Không cài database ngoài hay LangChain/LangGraph để chạy bài này.

## Mỗi buổi mở Terminal

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/05-llm-and-rag
source .venv/bin/activate
python 01-language-model-basics/example.py
```

Không tạo lại venv mỗi lần. Thoát bằng `deactivate`, thao tác này không xóa bài/thư viện. Nếu `library-rag-index` không thấy, có thể gọi `python -m library_rag.indexing` sau khi cài đúng package.

## Nhánh neural tùy chọn

```bash
python -m pip install -e './project[neural]'
python 02-transformer-and-generation/tiny_lm.py
```

Nhánh này thêm torch 2.7.1 và dùng CPU, có thể cần tải wheel lớn. Chưa cần cho project RAG chính. Lab học ký tự trên dữ liệu lặp để quan sát loop, không là LLM pretrained. [ENVIRONMENT.md](../ENVIRONMENT.md) ghi riêng kết quả tiny LM và môi trường core.

## Model Ollama thật

Core không tự cài/chạy/tải Ollama. Khi học tới phần kết nối, xem [project README](../project/README.md). Cần runtime đang chạy, model đã có, hỗ trợ chat/schema hoặc embed phù hợp và tài nguyên máy đủ. Chưa có runtime thì báo lỗi rõ, không dùng mock làm bằng chứng model thật đã hoạt động.

## Bài tự làm

```bash
python check_exercises.py --module 01
```

CHƯA XONG ở lần đầu là bình thường: cần viết hàm trong exercises.py. Kiểm đáp án bằng `--source solutions` không tự đánh dấu tiến độ của bạn.
