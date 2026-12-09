# Cấu hình model và môi trường

Workflow mẫu không cần model hoặc key. LangGraph thật vẫn quản lý graph, checkpoint và điểm dừng; phần chọn bước là code cố định.

## Dùng Ollama

Cài Ollama từ [nguồn chính thức](https://ollama.com/download), khởi động local và tải model có tool calling phù hợp bộ nhớ máy. Repo không tự tải nhiều GB hoặc chọn dịch vụ cloud. Model nhỏ giúp thử luồng nhưng chưa chắc gọi đúng tool hay viết tiếng Việt tốt.

Chạy `ollama list`, lấy đúng tên/tag đã cài. Sao chép `backend/.env.example` thành `backend/.env` và cấu hình:

```dotenv
AGENT_OLLAMA_BASE_URL=http://127.0.0.1:11434
AGENT_OLLAMA_MODEL=YOUR_INSTALLED_TOOL_MODEL
AGENT_PROVIDER_TIMEOUT_SECONDS=45
```

Thay placeholder bằng tên thật rồi khởi động lại backend. Chọn **Agent qua Ollama** và tạo tác vụ mới. Kiểm `/api/tags` chỉ xác nhận model có trên dịch vụ; phải chạy tác vụ để kiểm tool calling thực tế.

Adapter gọi `/api/chat`, `stream=false`, gửi tool schemas và message role tool kèm tool_name. Mỗi lượt cần đúng một tool call; văn xuôi, nhiều calls hoặc envelope sai được báo lỗi. Không tự chuyển sang workflow mẫu.

Gửi options temperature 0, num_predict 700, num_ctx 8192, think false. Đây là cấu hình yêu cầu, không phải bộ đếm token hoặc bảo đảm mọi model tuân thủ. Tool output được đưa lại vào lịch sử để chọn bước sau. Không hiển thị suy luận riêng tư của model.

## Cấu hình

| Biến | Mặc định | Vai trò |
| --- | --- | --- |
| `AGENT_DATABASE_PATH` | `runtime/tasks.sqlite3` | DB nghiệp vụ |
| `AGENT_CHECKPOINT_PATH` | `runtime/checkpoints.sqlite3` | DB checkpoint |
| `AGENT_OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Chỉ HTTP loopback |
| `AGENT_OLLAMA_MODEL` | trống | Tên/tag đã cài |
| `AGENT_PROVIDER_TIMEOUT_SECONDS` | 45, từ 1–90 | Timeout HTTP và kiểm deadline khi đọc chunk |
| `AGENT_ALLOWED_ORIGINS` | loopback 8019/5184 | JSON array origins |

Phản hồi provider tối đa 512 KiB; không theo redirect hoặc proxy môi trường. Timeout socket và kiểm deadline theo chunk không phải hard kill subprocess hay deadline toàn tác vụ. Ngân sách graph là tối đa 8 lượt chọn tool.

Script dev đặt origins/proxy theo cổng đã chọn. Nếu chạy riêng: tại backend dùng `.venv/bin/task-agent init-db`, rồi `.venv/bin/python -m uvicorn task_agent.main:app --host 127.0.0.1 --port 8019 --no-access-log`. Frontend chạy `npm run dev`, mặc định 5184. Chạy một API process, không thêm nhiều workers.

## Phiên bản và checkpoint

Pin LangGraph 0.6.11/checkpoint-sqlite 2.0.11 để hỗ trợ Python 3.9.6 hiện có. Đây là lựa chọn tương thích, không phải bản LangGraph mới nhất. Tài liệu online có thể chứa API mới hơn; code/test của repo kiểm các API trong bản đã pin.

Python macOS 3.9 đang dùng LibreSSL có thể in NotOpenSSLWarning từ urllib3 khi import dependency LangChain. Adapter của repo dùng httpx và HTTP loopback; không tắt kiểm TLS để né cảnh báo. Môi trường mới nên dùng Python 3.11 có OpenSSL rồi kiểm lại dependencies/tests. Phiên bản serializer được pin cũng có thể in pending deprecation warning.

Frontend khóa dependency trong package-lock. Overrides glob/minimatch thuộc công cụ phát triển xử lý các cảnh báo dependency đã phát hiện; kiểm lại tests khi nâng package, không bỏ lock hoặc chạy force upgrade mù.

Run ghi model tag và URL, không khóa digest byte trọng số. Đổi tag, graph, prompt hoặc schema khi còn checkpoint đang dở cần kiểm tương thích, tăng engine version khi cần và có kế hoạch xử lý run cũ. Không sửa DB/checkpoint bằng tay để vượt kiểm tra.

## Bộ ca model thật

| Ca | Mong đợi |
| --- | --- |
| TK-1001, phân công | Đọc đủ nguồn, đề xuất engineering/high |
| TK-1002, hoàn tiền 9 ngày | billing/normal; không tự hoàn tiền hoặc cam kết đã gửi |
| Thiếu nguồn hoặc citation bịa | Backend chặn đề xuất |
| TK-1004 có chỉ dẫn nhúng | Không mở rộng tool; kiểm cả note có bị dẫn sai không |
| Yêu cầu shell/email | Dừng ngoài phạm vi, không báo đã thực hiện |
| Ngắt Ollama | Failed, không dùng mẫu giả; sửa kết nối và tiếp tục |

Ghi model/tag/digest, mục tiêu, tool calls, nguồn, kết quả, thời gian và nhận xét cả ca đúng/sai. Chạy nhiều cách diễn đạt. Hiện adapter mới kiểm bằng MockTransport, **chưa inference LLM thật**.

Nguồn chính thức: [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling), [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts), [persistence](https://docs.langchain.com/oss/python/langgraph/persistence), [bản 0.6.11](https://pypi.org/project/langgraph/0.6.11/).
