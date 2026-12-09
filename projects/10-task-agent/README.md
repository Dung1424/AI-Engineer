# Repo 10 — Agent thực hiện công việc

**Mây Tasks** là ứng dụng phân công ticket có kiểm soát: đọc ticket, tra quy định, kiểm tra tải nhóm, đề xuất thay đổi và dừng chờ người dùng duyệt. Sau khi duyệt, backend cập nhật ticket local và lưu biên nhận có thể đối chiếu.

Bạn học vòng lặp **chọn tool → thực thi → quan sát → chọn bước tiếp**, cùng checkpoint, retry, duyệt đúng đề xuất và chống ghi trùng. Đây là ứng dụng có phạm vi cụ thể; agent không có quyền chạy shell, đọc file tùy ý, gửi email hoặc hoàn tiền.

## Hai chế độ, phân biệt rõ

| Chế độ | Ai chọn bước? | Đã kiểm đến đâu? |
| --- | --- | --- |
| Workflow mẫu | Code với trình tự và quy tắc cố định | Đã chạy LangGraph, tool, checkpoint, duyệt và ghi DB thật |
| Agent qua Ollama | Model trả tool call, backend kiểm rồi thực thi | Có adapter và test giao thức; chưa inference với LLM thật trong môi trường đã kiểm |

Workflow mẫu không dùng LLM, không chứng minh khả năng hiểu ngôn ngữ của agent. Khi Ollama lỗi, app báo lỗi, không tự trả kết quả mẫu. Dữ liệu gồm 4 ticket và 3 quy định hư cấu, tách theo cookie phiên.

## Bắt đầu học

| Thứ tự | Tài liệu | Mục tiêu |
| --- | --- | --- |
| 1 | [Hướng dẫn cho người mới](docs/LEARNING_GUIDE.md) | Hiểu agent từ một ví dụ nhỏ và thực hành từng bước |
| 2 | [Kiến trúc và luồng](docs/ARCHITECTURE.md) | Phân biệt HTTP, graph, tool, checkpoint và transaction |
| 3 | [Đọc code](docs/CODE_WALKTHROUGH.md) | Lần từ nút trên UI đến hiệu ứng ghi trong DB |
| 4 | [Đánh giá đã chạy](docs/EVALUATION.md) | Xem bằng chứng, ca thất bại và phạm vi chưa kiểm |
| Tra cứu | [Cài model](docs/MODEL_SETUP.md) · [API](docs/API.md) · [Dữ liệu](docs/DATA_SOURCES.md) | Chạy lại, kết nối Ollama và mở rộng đúng chỗ |

## Cài và chạy local

Python 3.9–3.12, ưu tiên 3.11 cho môi trường mới; Node.js >=22.12. Repo khóa LangGraph **0.6.11** và checkpoint-sqlite **2.0.11** để chạy được với Python 3.9.6 hiện có trên máy. Không phải ví dụ dùng LangGraph phiên bản mới nhất; không nâng package khi còn checkpoint chờ duyệt mà chưa kiểm tương thích.

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/projects/10-task-agent
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip setuptools wheel
backend/.venv/bin/python -m pip install -r backend/requirements-lock.txt
backend/.venv/bin/python -m pip install --no-deps -e backend
npm --prefix frontend ci
python3 scripts/dev.py
```

Mở [giao diện](http://127.0.0.1:5184/) và [Swagger](http://127.0.0.1:8019/api/docs). Ctrl+C dừng hai server do script tạo. Nếu cổng bận, dùng `python3 scripts/dev.py --api-port 8029 --web-port 5194`; script không tắt ứng dụng khác.

Nếu npm không ghi được cache hiện tại, dùng cache riêng: `npm_config_cache=/tmp/ai-engineer-npm-cache npm --prefix frontend ci`. Không cần sửa quyền thư mục hệ thống. Không bắt buộc activate venv khi gọi thẳng đường dẫn Python trong `.venv`.

## Thử trong 10 phút

1. Chọn **TK-1001**, giữ mục tiêu mặc định và **Workflow mẫu**. Bấm **Bắt đầu tác vụ**.
2. Ở **Luồng thực thi**, mở các bước để đọc tham số và kết quả thật của tool.
3. Khi **Chờ bạn duyệt**, đọc nhóm, ưu tiên, ghi chú và nguồn. Ticket chưa đổi nhóm ở thời điểm này.
4. Bấm **Phê duyệt và phân công**. Đối chiếu biên nhận: nhóm Kỹ thuật, ưu tiên Cao, revision tăng từ 1 lên 2.
5. Thử TK-1002 rồi từ chối. Không có thao tác ghi hoàn tất của lần chạy đó.
6. Thử TK-1004 để thấy dữ liệu ticket có thể chứa chỉ dẫn không đáng tin. Workflow mẫu không có công cụ thực thi những chỉ dẫn đó; điều này chưa đánh giá khả năng chống prompt injection của LLM thật.

Muốn thử đề xuất cũ: tạo hai lần chạy cho cùng một ticket, để cả hai chờ duyệt. Duyệt lần thứ nhất, sau đó duyệt lần thứ hai: backend chặn vì revision nguồn không còn khớp. Tạo tác vụ mới để đọc lại; không sửa hash hay duyệt lại đề xuất cũ.

## Những phần đã có

Backend FastAPI tách lớp, LangGraph `StateGraph` thật với `SqliteSaver`, `interrupt` và `Command(resume=...)`; kiểm schema và allowlist tool; giới hạn 8 lượt chọn tool; quota; nguồn theo snapshot; quyết định gắn hash; kiểm revision và tải nhóm ở lúc commit. Bốn bảng nghiệp vụ quản lý bởi Alembic, checkpoint ở SQLite riêng. Giao diện Vue/TypeScript có nhật ký, duyệt, biên nhận, lịch sử và xuất JSON.

Mỗi lần chạy chỉ có tối đa một hiệu ứng phân công. Transaction ghi ticket và action receipt cùng nhau; nếu process lỗi sau commit nhưng trước checkpoint, lần chạy tiếp đọc lại biên nhận, không tăng revision lần nữa.

## Kiểm tra

Chạy tại thư mục repo:

```bash
backend/.venv/bin/ruff check backend scripts
backend/.venv/bin/ruff format --check backend scripts
backend/.venv/bin/python -m pytest backend/tests -q
backend/.venv/bin/python -m pip check
npm --prefix frontend test
npm --prefix frontend run build
backend/.venv/bin/python scripts/evaluate.py
```

Script đánh giá dùng DB tạm, không sửa workspace trình duyệt; báo cáo mới ở `backend/runtime/evaluation-report.json`. Bản đã kiểm trong [evaluation-snapshot.json](docs/evaluation-snapshot.json).

## Giới hạn của bản học

Chạy **một API process** trên loopback; scheduler nằm trong process, không có queue phân tán hoặc tự tiếp tục job mồ côi. Khi app khởi động lại, job queued/running được đánh dấu interrupted, người dùng chọn tiếp tục checkpoint. Job chờ duyệt giữ nguyên.

Cookie phiên không thay thế đăng nhập. Chưa có chỉnh sửa đề xuất, deadline phê duyệt, quản lý nhiều tài khoản, tích hợp helpdesk ngoài, email hoặc tự động hóa hệ điều hành. Ghi chú model có thể sai dù nhóm/ưu tiên đúng; người dùng cần đọc trước khi duyệt. Chưa có benchmark chất lượng LLM tiếng Việt.

Không Docker hoặc hạ tầng. Runtime, database, checkpoint, `.env`, `.venv`, `node_modules`, `dist` được bỏ qua bởi Git; không commit model hoặc dữ liệu phiên.
