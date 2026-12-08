# Tài liệu chính thức để đối chiếu

Đối chiếu ngày 08/12/2026. Phiên bản thực cài được ghi riêng, không giả định đường dẫn stable luôn tương ứng phiên bản đã kiểm.

| Nguồn | Nội dung dùng trong repo |
| --- | --- |
| [Ollama Chat API](https://docs.ollama.com/api/chat) | Envelope, messages, tools và stream=false |
| [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling) | Vòng assistant proposal → app tool → model tiếp |
| [SQLAlchemy Session basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) | Session theo unit of work, commit/rollback và đóng session |
| [Vite guide](https://vite.dev/guide/) | Dev server, proxy và build frontend |

Các lựa chọn về scope phiên, lease, request key và giới hạn là thiết kế cụ thể của ứng dụng này. Không coi đây là kiến trúc duy nhất cho mọi chatbot hoặc sản phẩm AI.
