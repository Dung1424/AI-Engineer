# Tài liệu gốc và phạm vi sử dụng

Nguồn đối chiếu khi xây chặng: 07/12/2026. Đọc bài học trước; chỉ mở đúng mục đang cần, không cần đọc hết các bộ tài liệu này.

| Nguồn chính | Dùng ở đâu và đọc tới đâu |
| --- | --- |
| [Python 3.9 — decimal](https://docs.python.org/3.9/library/decimal.html) | Phần 01–02: tạo Decimal từ chuỗi, cộng/nhân và biểu diễn số tiền |
| [Python 3.9 — sqlite3](https://docs.python.org/3.9/library/sqlite3.html) | Phần 03/05: transaction, connection, commit/rollback và khóa |
| [LangGraph — Workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) | Phần 01/06: phân biệt graph định trước với model chọn hành động |
| [LangGraph — Fault tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance) | Phần 03–05: retry/resume/checkpoint; node có thể chạy lại, side effect ngoài cần xử lý riêng |
| [Ollama — Tool calling](https://docs.ollama.com/capabilities/tool-calling) | Phần 06: tools, assistant tool_calls và tool result trong vòng chat |
| [CloudWeGo — Eino](https://github.com/cloudwego/eino) | Phần 06: nhận diện lựa chọn orchestration khi backend dùng Go |
| [MCP — Introduction](https://modelcontextprotocol.io/docs/getting-started/intro) | Phần 06: phân biệt giao thức kết nối với agent framework |

Project dùng Python thuần, Pydantic, SQLite và FastAPI để thấy cơ chế. Không cài LangGraph/Eino/MCP và không tuyên bố tự cài đủ chức năng của các framework này. Retry, hash, version và transaction trong project là thiết kế giới hạn cho bài tập, không là tiêu chuẩn duy nhất cho mọi hệ thống AI.

Chỉ đọc thêm framework sau khi bạn tự giải thích được ví dụ hiện có. Với API thay đổi theo thời gian, kiểm lại tài liệu chính thức trước khi tích hợp môi trường thật.
