# Cài đặt model và cấu hình Agent

Repo 10 hỗ trợ **Cloudflare Workers AI** để chạy Tool-Calling LLM thật qua LangGraph, đồng thời luôn có sẵn chế độ **Luồng mẫu offline** (`mode="demo"`) hoạt động 100% không cần API key hay mạng.

## Cấu hình `backend/.env`

Sao chép `backend/.env.example` thành `backend/.env`:

| Biến môi trường | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `AGENT_CLOUDFLARE_ACCOUNT_ID` | *(trống)* | Account ID Cloudflare để bật Tool-Calling thật |
| `AGENT_CLOUDFLARE_API_TOKEN` | *(trống)* | API Token có quyền Workers AI |
| `AGENT_CLOUDFLARE_MODEL` | `@cf/meta/llama-3.1-8b-instruct-fast` | Model hỗ trợ Tool-Calling trên Cloudflare Workers AI |
| `AGENT_DATABASE_PATH` | `runtime/tasks.sqlite3` | SQLite lưu ticket, run, sự kiện và biên nhận |
| `AGENT_CHECKPOINT_PATH` | `runtime/checkpoints.sqlite3` | SQLite riêng của LangGraph `SqliteSaver` |
| `AGENT_PROVIDER_TIMEOUT_SECONDS` | `45` | Thời gian chờ tối đa mỗi lượt gọi AI (1–90 giây) |

## Môi trường đã khóa

- Python 3.9–3.12 (`langgraph==0.6.11`, `langgraph-checkpoint-sqlite==2.0.11`, `fastapi`, `pydantic`, `httpx`), khóa đầy đủ tại [requirements-lock.txt](../backend/requirements-lock.txt).
- Chạy đúng **1 API process** (`python3 scripts/dev.py`) để đảm bảo đồng bộ giữa `JobManager` và checkpoint SQLite.
