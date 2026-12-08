# Môi trường và phạm vi đã kiểm

Kiểm ngày **07/12/2026**, trên macOS arm64, Python 3.9.6, venv độc lập. Đây là kết quả quan sát trên môi trường này, không phải chứng nhận cho mọi cấu hình.

| Thành phần | Phiên bản thực tế |
| --- | --- |
| report-flow-learning | 1.0.0, editable từ project |
| Pydantic | 2.13.5 |
| FastAPI | 0.128.8 |
| HTTPX | 0.28.1 |
| Uvicorn | 0.39.0 |
| pytest | 8.4.2 |
| Matplotlib | 3.9.4 |
| NumPy, dependency vẽ hình | 2.0.2 |

Core không cần NumPy/model/GPU/API key; Matplotlib chỉ tạo biểu đồ học tập. `requirements.txt` khai báo khoảng phiên bản; `requirements-verified-py39.txt` giữ snapshot dependency chính xác của lần kiểm này. Cài từ thư mục chặng; snapshot không trỏ Git hoặc đường dẫn máy tác giả. File này không tuyên bố hỗ trợ cùng wheels trên Python/OS khác.

## Đã chạy thực tế

| Kiểm tra | Kết quả |
| --- | --- |
| `python -m pytest project/tests -q` | **28 passed**, gồm workflow, fault injection, concurrency, schema, API và mock adapter |
| Tám file `example.py` | **8/8 chạy xong**, dùng dữ liệu/DB tạm, không gọi mạng |
| `python check_exercises.py --all --source solutions` | **8/8 phần**, 12 hàm đáp án |
| Checker trên bài học viên ban đầu | Báo 8 phần chưa làm, exit khác 0; TODO được giữ nguyên |
| `python project/demo.py` | `completed`, 5 dòng, 12 sản phẩm, 91.45 USD; có report, state, events |
| `python -m report_flow.agent_demo` | `scripted_tool_demo`, 3 lượt, 2 calls, facts.total 91.45 |
| `python 00-setup/check_environment.py` | Nhận đủ packages và hai snapshot CSV |
| `python -m pip check` | Không có dependency hỏng |
| Kiểm nội dung | 32 bài, 64 câu có đáp án; link nội bộ và cú pháp Python hợp lệ |
| Hai biểu đồ | Tạo từ code và xem trực tiếp nhãn/số/đơn vị |

Test crash chèn exception trong cùng process để kiểm rollback tại transaction boundary; chưa phải kiểm cắt điện hoặc crash hệ điều hành. Test concurrency dùng hai thread/SQLite, không là load test production. API đã kiểm bằng TestClient; không giữ server chạy sau khi kiểm.

## Chưa kiểm hoặc chưa triển khai

Chưa cài/chạy Ollama thật, chưa đo chất lượng chọn tool của model thật. Adapter đã kiểm request/response và lỗi provider bằng MockTransport; scripted planner không được tính là LLM. Chưa có external publication, outbox worker, auth/tenant, reviewer identity, distributed worker, migration state, benchmark tải hoặc hard preemptive timeout.

Đọc [project README](project/README.md) để hiểu transaction cục bộ, cooperative deadline, SQLite writer lock, trace rollback và vì sao checkpoint không tự bảo đảm side effect bên ngoài chỉ xảy ra một lần.

[Mục lục](README.md)
