# Kết nối Cloudflare Workers AI

## Trạng thái hiện tại

Ngày 11/12/2026, đã chọn dùng LLM qua API và gỡ Qwen3 1.7b, Qwen3 4b cùng bộ Ollama cài riêng trong repo. Không cần cài lại Ollama hoặc tải trọng số cho hướng triển khai này.

Vue, FastAPI và SQLite vẫn chạy trên máy. Backend sẽ gửi yêu cầu tới nhà cung cấp model qua HTTPS; API key được dùng để xác thực. Backend vẫn chịu trách nhiệm kiểm quyền, thực thi tool, kiểm nguồn và lưu hội thoại.

Đã tích hợp **Cloudflare Workers AI**, mặc định M4 `@cf/zai-org/glm-4.7-flash`. Token/Account ID nằm trong cấu hình riêng của backend. Adapter Ollama/demo cũ được giữ cho kiểm thử và lịch sử. Giao diện khách không còn lựa chọn provider hoặc nút thử mẫu.

Sau M1, vòng gọi model/tool nằm tại ChatOrchestrator, kiểm thực thi tại ToolExecutor; Cloudflare/Ollama client chỉ xử lý HTTP và message. Cấu hình model hiện tại và benchmark M0 được giữ nguyên. Xem [M1_REPORT.md](M1_REPORT.md).

## Cấu hình backend

Tạo `backend/.env` từ `.env.example` nếu chưa có. Không ghi đè cấu hình riêng đã tồn tại:

```dotenv
SUPPORT_DEFAULT_PROVIDER=cloudflare
SUPPORT_CLOUDFLARE_ACCOUNT_ID=your_account_id
SUPPORT_CLOUDFLARE_API_TOKEN=your_api_token
SUPPORT_CLOUDFLARE_MODEL=@cf/zai-org/glm-4.7-flash
SUPPORT_CLOUDFLARE_MAX_TOKENS=2048
SUPPORT_REPLY_TIMEOUT_SECONDS=45
SUPPORT_MAX_MODEL_ROUNDS=4
SUPPORT_MAX_TOOL_CALLS=6
```

Account ID thực gồm 32 ký tự hex. Trong Cloudflare Dashboard → Workers AI → Use REST API, tạo token bằng mẫu Workers AI có quyền Read/Edit cho đúng tài khoản. Token chỉ ở backend, được đọc bằng `SecretStr`; `.env` được Git và bộ tạo nội dung app học bỏ qua. Không đưa token vào Vue, log hoặc tài liệu.

Model mặc định được chọn vì tài liệu Cloudflare xác nhận hỗ trợ cả function calling và JSON Mode. Đổi model cần kiểm lại tính năng, quota và quyền truy cập; không tự chuyển model/provider khi gặp lỗi.

Khởi động lại backend sau khi sửa `.env`. Mở `http://127.0.0.1:5174/`, tạo **hội thoại mới** hoặc gửi câu đầu để backend chọn cấu hình mặc định. Hội thoại ẩn danh cũ được lưu legacy, không tự gán cho tài khoản mới.

## Kiểm kết nối thật

Từ thư mục repo:

```bash
backend/.venv/bin/python scripts/check_cloudflare.py
```

Script dùng SQLite tạm và fixture để kiểm chào hỏi, tool chính sách, tool tra đơn rồi gọi JSON Mode riêng. Không sửa DB đang học, không in token, không tự retry HTTP và dừng khi có lỗi. Mỗi lần chạy tiêu quota; một lượt có thể gọi model nhiều lần. Báo cáo ở `backend/runtime/cloudflare-smoke.json`. Chỉ mã thoát 0 và `passed=true` mới xác nhận smoke đạt.

`/api/v1/system` và `/api/health/ready` không gọi inference để tránh tiêu quota khi mở trang. State `configured` chỉ xác nhận có cấu hình, chưa xác minh token/quyền/model. API không trả token hoặc Account ID.

| Mã lỗi | Cách kiểm tra |
| --- | --- |
| `model_not_configured` | Account ID và token trong `.env`, sau đó khởi động lại backend |
| `provider_auth_error` | Token còn hạn, đúng Account ID, quyền Workers AI Read/Edit và quyền dùng model |
| `provider_rate_limited` | Workers AI Usage, hạn mức tài khoản và khả năng phục vụ; chờ rồi thử lại |
| `provider_timeout` | Kết nối mạng và ngân sách timeout của lượt |
| `provider_error` | Kết nối HTTPS tới api.cloudflare.com, model và hợp đồng đầu ra |
| `model_budget_exceeded` | Model chưa chốt câu trả lời trong số vòng cho phép; thử câu cụ thể hơn |

Client cố định tên miền Cloudflare, không theo redirect, không nhận URL/key từ trình duyệt. Tool chỉ cho đọc chính sách và tra đúng mã người dùng cung cấp trong phạm vi tài khoản đã đăng nhập, tối đa một lần tra đơn mỗi lượt. Lỗi được lưu vào turn để retry cùng `request_id`; không chuyển ngầm sang demo.

## Phạm vi xác minh

Ngày 11/12/2026, người dùng đã báo test thủ công thành công. Đã triển khai benchmark hai pha cho 5 tình huống × 3 lần, ghi độ trễ/token và kiểm schema/nguồn. Từ thư mục repo, chạy:

```bash
backend/.venv/bin/python scripts/benchmark_cloudflare.py
```

Xem [hướng dẫn benchmark](BENCHMARK.md). Llama native/JSON-plan và GLM JSON-plan đầy đủ đều chưa đạt. Sau đó GLM + workflow intent đã qua cả hai bộ chạy ba vòng: baseline 16/16, variations 31/31 lượt đạt. Đã chọn cấu hình này cho hướng tích hợp tiếp theo, ở thời điểm M0 chưa đổi chatbot; đến M4 đã đổi model local sang GLM, nhưng smoke sản phẩm mới bị chặn kết nối. Chi tiết trong [báo cáo M0](M0_REPORT.md).

Báo cáo các lần thử local được giữ tại [M0_REPORT.md](M0_REPORT.md) để đối chiếu. Không dùng kết quả của Ollama để tuyên bố chất lượng hoặc tốc độ của model qua API.

Tài liệu chính thức: [REST API](https://developers.cloudflare.com/workers-ai/get-started/rest-api/), [OpenAI-compatible endpoints](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/), [Llama 3.3 70B](https://developers.cloudflare.com/workers-ai/models/llama-3.3-70b-instruct-fp8-fast/), [JSON Mode](https://developers.cloudflare.com/workers-ai/features/json-mode/).

## Thử workflow một lần gọi model

Đã triển khai mode `--workflow intent` cho benchmark. Model chỉ phân loại ý định, backend lấy mã đơn từ câu khách, kiểm nguồn và dựng nội dung. Có suite baseline và variations; prototype giữ nguyên; chatbot M4 dùng SupportClassifier/BoundedChatProvider riêng trên nguồn/quyền thật. Chạy nhanh từ thư mục repo:

```bash
backend/.venv/bin/python scripts/benchmark_cloudflare.py --model @cf/zai-org/glm-4.7-flash --workflow intent --repeats 1
```

Xem [INTENT_WORKFLOW.md](INTENT_WORKFLOW.md) để đọc hợp đồng và giới hạn. Hai bộ intent đã được đo thật và qua cổng; không cần chạy lại cùng bộ khi chưa đổi code/model/hợp đồng. Các kết quả hai pha trước đây vẫn được lưu riêng.


## Kiểm luồng sản phẩm M4

Dùng `backend/.venv/bin/python scripts/check_m4.py` từ thư mục repo để chạy 24 ca phát triển trên API ứng dụng, database riêng, đơn tạo qua checkout và model thật. `--limit 1` chỉ kiểm kết nối một ca, chưa đủ nghiệm thu. Chỉ khi đủ executed=case_count=passed mới qua bộ smoke; câu hỏi phát triển này không thay tập nghiệm thu giữ riêng M6. Báo cáo không gộp latency lượt lỗi với latency thành công; tổng model_requests gồm cả lượt chuẩn bị ngữ cảnh.

M4 không gọi API lần hai để model soạn câu và không sửa JSON. Cấu hình MAX_MODEL_ROUNDS còn phục vụ đường tham chiếu/benchmark cũ; đường sản phẩm luôn tối đa một request phân loại cho mỗi câu tự do. Cấu hình mới: SUPPORT_MAX_CONCURRENT_MODEL_CALLS=2 và SUPPORT_MAX_CATALOGUE_CHARS=12000. Giới hạn catalogue tính theo ký tự metadata, không phải số token. Lỗi ConnectError trong phiên 12/12 chưa chứng minh token hoặc model không hợp lệ; sau khi người dùng mở app, bộ phát triển qua UI đã đạt 24/24 với GLM thật trên prompt support.intent.4 (xem M4_REPORT.md).
