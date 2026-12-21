# Mây Knowledge — hỏi đáp tài liệu có nguồn

Mây Knowledge giúp người dùng tải tài liệu của mình, hỏi bằng tiếng Việt và mở đúng đoạn nguồn để kiểm tra câu trả lời. Ứng dụng mở thẳng vào một không gian làm việc cục bộ dùng chung (`local-workspace`), không cần đăng nhập hay tạo tài khoản.

Đây là **ứng dụng RAG dùng model thật**, không phải huấn luyện LLM. Backend gửi văn bản đến Cloudflare Workers AI để tạo vector bằng BGE-M3; khi hỏi, backend chọn đoạn liên quan rồi gửi riêng các đoạn đó đến Qwen 3.8 27B để trả lời. Không tự chuyển sang câu trả lời mẫu khi model lỗi.

## Chạy dự án

Đã cài môi trường thì chạy từ gốc repo:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/02-document-rag
python3 scripts/dev.py
```

Lệnh này nâng migration rồi chạy cả backend **8011** và frontend **5175**. Mở http://127.0.0.1:5175 để vào thẳng giao diện làm việc. Dùng Ctrl+C để dừng cả hai server do script tạo.

Nếu cổng đang được dùng, xem process trước khi dừng:

```bash
lsof -nP -iTCP:8011 -iTCP:5175 -sTCP:LISTEN
```

Để dừng các process đang nghe hai cổng của repo 2 rồi chạy lại:

```bash
for port in 8011 5175; do
  pids=$(lsof -tiTCP:$port -sTCP:LISTEN)
  if [ -n "$pids" ]; then echo "$pids" | xargs kill; fi
done
python3 scripts/dev.py
```

## Cài lần đầu

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
# Điền RAG_CLOUDFLARE_ACCOUNT_ID và RAG_CLOUDFLARE_API_TOKEN trong .env
cd ../frontend
npm ci
cd ..
python3 scripts/dev.py
```

Máy Python 3.9 có thể dùng bộ phiên bản đã ghi nhận trong backend/requirements-verified-py39.txt. Token chỉ nằm ở backend, không đưa vào Git hoặc biến VITE_. Xem [MODEL_SETUP.md](docs/MODEL_SETUP.md).

## Sử dụng

1. Mở http://127.0.0.1:5175 để vào thẳng kho tài liệu `local-workspace` với đầy đủ quyền thao tác.
2. Tải TXT, Markdown hoặc PDF có lớp chữ. Mở tài liệu để xem văn bản trích xuất.
3. Chọn **Lập chỉ mục**. Chỉ mục là bản vector của một phiên bản kho; chưa có chỉ mục hoặc chỉ mục cũ thì chưa hỏi được.
4. Chọn tài liệu cần dùng và nhập câu hỏi cụ thể. Mỗi câu hỏi độc lập; lịch sử chưa được gửi lại thành hội thoại nhiều lượt.
5. Đọc câu trả lời và bấm nguồn cạnh từng ý để mở đoạn văn trên đúng trang.
6. Dùng nút cập nhật của tài liệu để tạo phiên bản mới. Phiên bản cũ vẫn mở được từ lịch sử; lập lại chỉ mục trước khi hỏi tiếp.
7. Xóa tài liệu sẽ xóa toàn bộ phiên bản và các lượt hỏi đã truy xuất chúng.

Màn chính không có nút nạp tài liệu mẫu, chọn provider hay chọn chế độ trích đoạn. TF-IDF, E5 local và Ollama được giữ làm adapter đối chứng/kiểm thử; mặc định API chặn các chế độ offline.

## Những gì backend kiểm soát

- Mọi yêu cầu hoạt động trên một workspace cục bộ cố định (`local-workspace`) được middleware gắn ở backend; không nhận workspace từ client hoặc model.
- Kiểm tra `Origin` theo allowlist local, giới hạn kích thước request body, gắn `X-Request-ID`, `Cache-Control: no-store` và `X-Content-Type-Options: nosniff`.
- Embedding và LLM chạy ngoài transaction. Chỉ công bố chỉ mục khi revision và active index còn khớp.
- Idempotency theo `request_id`, lease và attempt token để retry mà không ghi trùng.
- Model trả các ý có mã bằng chứng do backend cấp. Backend lấy quote nguyên văn từ nguồn và kiểm ID/vị trí trước khi lưu.
- Từ chối khi thiếu context; model lỗi trả lỗi rõ ràng, không âm thầm dùng nội dung dựng sẵn.
- Trước khi commit câu trả lời, kiểm lại revision và attempt token.

Quote có thật **không chứng minh mọi diễn giải đều đúng**. Người đọc vẫn cần đối chiếu; đánh giá ngữ nghĩa độc lập chưa hoàn tất.

## Dữ liệu và giới hạn

SQLite, một API process; được thiết kế để chạy trực tiếp ở môi trường local cá nhân, không có hệ thống tài khoản hay phân quyền. Giới hạn 2 lời gọi AI đồng thời nằm trong process. TXT/MD/PDF tối đa 3 MiB/file, PDF 20 trang, quota tối đa 40 phiên bản tài liệu, 1.000 chunk và 400.000 ký tự/kho. Các phiên bản được giữ cũng tính quota; số trên giao diện là tài liệu/đoạn **đang dùng**.

Chưa có OCR, streaming câu trả lời hoặc vector database ANN. Đã có hybrid retrieval (BM25 unigram/bigram + cosine/RRF + cứu ngữ cảnh khớp mã/từ khóa mạnh), reranker tùy chọn qua Cloudflare (`RAG_RERANKER_ENABLED=true`, mặc định tắt), lập chỉ mục tăng dần (tái dùng vector các đoạn không đổi) và bổ sung đoạn liền kề. Readiness chỉ xác nhận DB/cấu hình (`scope: "local_workspace"`), không thực hiện inference để kiểm model.

Migration 0002 bổ sung cột quản lý phiên bản tài liệu (`family_id`, `version`, `is_active`) và tự sao lưu SQLite trước khi nâng schema. Bản sao lưu và runtime chứa nội dung tài liệu riêng: không đưa vào Git.

## Kiểm tra

```bash
backend/.venv/bin/pytest backend/tests -q
backend/.venv/bin/ruff check backend/src backend/tests backend/migrations scripts
npm --prefix frontend test -- --run
npm --prefix frontend run build
```

Benchmark offline dùng tài liệu tổng hợp trong DB tạm:

```bash
backend/.venv/bin/python scripts/evaluate.py --engine baseline --split dev
```

Benchmark model thật cũng dùng DB tạm và fixture tổng hợp, có tiêu thụ quota Cloudflare:

```bash
backend/.venv/bin/python scripts/evaluate.py --engine cloudflare --split dev
```

Bộ test cũ không phải holdout độc lập. Xem [EVALUATION.md](docs/EVALUATION.md), [IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md), [ARCHITECTURE.md](docs/ARCHITECTURE.md), [API.md](docs/API.md).

## Cải tiến cho tài liệu dài

File nhập mới được chia theo cấu trúc mục, đoạn và câu — hỗ trợ cả tiêu đề Markdown (`#`) lẫn tiêu đề cấu trúc phổ biến trong TXT/PDF (`Chương`, `Mục`, `Điều`, đánh số `1.1`, dòng tiêu đề in hoa). Bộ tìm nguồn gộp hạng gần nghĩa với từ khóa tổng quát (unigram + bigram trong cùng mệnh đề, giữ mã định danh và mốc giờ), cứu đoạn khớp mã/từ khóa mạnh dưới ngưỡng cosine, có thể bật thêm Cloudflare reranker (`@cf/baai/bge-reranker-base`) rồi bổ sung đoạn liền kề trong giới hạn ngữ cảnh. Khi thêm/sửa/xóa tài liệu và lập chỉ mục lại, backend tự tái sử dụng vector của các chunk không đổi khi cùng recipe và model embedding.

Câu trả lời mặc định ngắn, model chỉ chọn ID bằng chứng; backend tách span giữ nguyên dòng bảng, tránh cắt nhầm chữ viết tắt và chỉ khử trùng trong cùng phạm vi tài liệu/trang/mục. Bảng bên phải có thời gian embedding, xếp hạng, HTTP AI và token usage khi provider trả. Query embedding có cache 5 phút; cache không bỏ qua bộ lọc tài liệu hoặc snapshot.

Kiểm tra trên cẩm nang tổng hợp dài trong database tạm:

```bash
backend/.venv/bin/python scripts/evaluate_long.py --layout structured
backend/.venv/bin/python scripts/evaluate_long.py --layout legacy --only long-08
```

Các lệnh này gửi tài liệu tổng hợp tới Cloudflare và dùng quota. Kết quả, các lần lỗi và giới hạn được ghi trong docs/LONG_DOCUMENT_REPORT.md.
