# M1 — Tách điều phối khỏi giao tiếp model

Cập nhật 11/12/2026. **Đã hoàn tất phạm vi M1:** vòng model/tool dùng chung, ranh giới thực thi công cụ theo lượt, service hội thoại/hỗ trợ và dependency cho route. Giữ hợp đồng API, schema database, idempotency, lịch sử và giao diện sau bước dọn trước M1.

## Những phần đã tách

| Thành phần | Trách nhiệm sau M1 |
| --- | --- |
| `providers/base.py` | LLMClient cho message chuẩn/HTTP; ChatProvider giữ giao ước BotReply với ChatService |
| `providers/cloudflare_client.py`, `providers/ollama_client.py` | Gửi/nhận HTTP, chuyển đổi envelope và ánh xạ lỗi; không có repository hoặc quyền chạy tool |
| `services/chat_orchestrator.py` | Vòng gọi model/tool, timeout toàn lượt, trần vòng và chuyển kết quả về BotReply |
| `services/chat_workflow.py` | System prompt giữ nguyên và phiên bản `support.native.1`, ngân sách vòng/timeout từ Settings |
| `services/tool_executor.py` | Tạo bộ đếm/sources riêng mỗi lượt; kiểm tổng đề xuất và tối đa một tra đơn, xác minh định danh trước khi gọi StoreTools |
| `services/store_tools.py` | Giữ allowlist, schema và thao tác đọc nguồn hiện có |
| `services/conversations.py`, `services/support.py` | Service cho CRUD hội thoại, chọn provider mặc định, handoff/resume và feedback; repository giữ transaction nguyên tử/kiểm owner |
| `services/system.py` | Thông tin công khai và readiness; kiểm cấu hình Cloudflare không gọi inference |
| `services/application.py`, `api/dependencies.py` | Bundle service ghép tại main.py, dependency của FastAPI và owner/request_id theo từng request |

CloudflareProvider/OllamaProvider còn là lớp tương thích mỏng: tạo client/orchestrator, chuyển reply/status/close. Không giữ một bản sao vòng tool. DemoProvider dùng cùng ToolExecutor và vẫn có model_rounds=0; không có nút chọn demo trên giao diện khách. Luồng sản phẩm được main.py ghép trực tiếp ChatOrchestrator với client tương ứng qua giao ước ChatProvider; các lớp tương thích phục vụ script/test cũ. ChatService tiếp tục reserve → gọi bộ trả lời ngoài transaction → complete/fail; lỗi/retry không nhân đôi user message.

## Các giới hạn đã kiểm

- Hai client HTTP chạy cùng kiểm allowlist, arguments dư/sai, mã/email chưa được khách cung cấp và email không khớp nguyên định danh.
- Đề xuất bị từ chối vẫn dùng ngân sách tool; hết ngân sách bị chặn trước lần đọc tiếp theo. Chỉ một tra đơn mỗi lượt, kể cả khi câu khách chứa hai bộ định danh hợp lệ.
- Cả Cloudflare và Ollama không đọc thêm tool ở vòng model cuối. Ollama trước đây còn có thể đọc ở vòng này; M1 thống nhất theo giới hạn đã có của Cloudflare.
- Kết quả model trả sau deadline bị từ chối trước khi đọc nguồn; bộ đếm và sources không bị trộn giữa hai lượt đồng thời. HTTP timeout vẫn không bảo đảm dừng xử lý/tính phí phía provider theo thời gian tuyệt đối.
- Route nhận service qua dependency có thể thay trong test; owner vẫn lấy từ middleware của từng phiên. Không đọc repository/service trực tiếp từ app.state trong route.

## Kiểm chứng

| Kiểm tra | Kết quả |
| --- | --- |
| Backend Python 3.9.6 | 157 passed, 1 xfailed |
| Backend Python 3.12.16, môi trường mục tiêu | 157 passed, 1 xfailed; một cảnh báo deprecation TestClient/HTTPX đã có |
| Test mới riêng M1 | 23 ca: hai giao thức, ngân sách/định danh, đồng thời, cấu hình prompt, deadline và dependency theo phiên |
| Frontend chatbot | 13 test đạt, TypeScript/Vite build đạt |
| Ruff check/format | Đạt |
| App học | 111 test đạt; đã cập nhật trạng thái, sơ đồ, liên kết và bản đồ code theo M1 |

Đã đối chiếu nội dung SYSTEM_PROMPT trước/sau khi chuyển file: giữ nguyên. Bộ backend vẫn chạy toàn bộ kiểm hồi quy/hash của benchmark M0; không sửa nhãn, ngưỡng hoặc báo cáo API thật đã lưu. Test mới dùng HTTPX MockTransport/DB tạm, không tiêu quota API hoặc sửa dữ liệu người dùng. Chưa chạy lại inference thật sau refactor và không gán các số đo M0 thành số đo của phiên bản M1.

## Giới hạn và mốc tiếp theo

Workflow native hiện tại vẫn có thể trả câu nghiệp vụ không nguồn; phép kiểm xfail nghiêm ngặt còn nguyên, thuộc M4. Việc tách lớp không tự sửa tính đúng của lời model. Workflow intent với GLM đã qua benchmark vẫn chỉ nối fixture, chưa bật vào chatbot, chưa đổi model trong `.env`.

M1 chưa thêm ActorContext, tài khoản, quyền chủ đơn, policy revision, nhân viên nhận ticket hoặc renderer M4. RequestContext hiện chỉ là owner của phiên trình duyệt ẩn danh. Mốc tiếp theo là **M2 — Tài khoản, phiên và quyền dữ liệu**, theo [kế hoạch](IMPLEMENTATION_PLAN.md). Không tự chạy migration mới hoặc thay dữ liệu thật trong M1.
