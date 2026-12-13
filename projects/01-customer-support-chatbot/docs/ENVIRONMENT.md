# Kết quả đã kiểm và phạm vi bản local

## Môi trường mục tiêu đang chuẩn bị tại M0

Cập nhật 11/12/2026: đã có Python 3.12.16, SQLite 3.54.1 và dependency riêng trong backend/runtime/venv312; snapshot tại backend/requirements-verified-py312.txt. Đã gỡ Qwen/Ollama cài riêng sau các lần thử không đạt. Terminal người dùng đã chạy GLM-4.7-Flash + intent trên API thật, qua cổng ở cả baseline và variations; bằng chứng tại [M0_REPORT.md](M0_REPORT.md).

Môi trường 3.9 và script dev hiện tại vẫn được giữ. Phần model/workflow M0 đã đạt cổng; M1 đã tách điều phối/transport, M2 đã thêm tài khoản và migration 0002; M3–M4 đã triển khai nguồn sản phẩm và intent vào luồng thật (cập nhật 12/12 bên dưới). Phần bên dưới là baseline đã kiểm ngày 08/12, để đối chiếu khi chuyển môi trường.

## Kiểm bộ benchmark Cloudflare — 11/12/2026

Backend có **134 test đạt, 1 xfail nghiêm ngặt đã có cho lỗi trả lời không nguồn của adapter cũ (M4)**. Có 42 ca mới cho workflow intent: nguồn hiện hành, thiếu/nhiều/mã sai, mã trong email, căn cứ bịa, schema không cho điền tham số nghiệp vụ, ngân sách, thiếu/thừa ý, số request một lần, suite biến thể và CLI báo cáo. Hash/ngưỡng baseline hai pha được kiểm giữ nguyên. App học trước đó có **111 test đạt**, build đạt; lần cập nhật này bổ sung hướng dẫn và liên kết intent.

Các thử nghiệm hai pha Llama/GLM trước đó không đạt được giữ làm lịch sử. Kết quả mới GLM + intent: baseline 16/16 lượt, p95 8,187469 giây; variations 31/31 lượt, p95 1,539482 giây. Tổng 47 HTTP request, không sửa JSON hoặc vi phạm công cụ, usage 18.487 token do provider báo; chưa đo chi phí. Đây là cổng khả thi trên fixture, chưa là nghiệm thu quyền hoặc workflow của chatbot sản phẩm.

## Dọn giao diện trước M1 — 11/12/2026

Đã xóa ModeDialog và CSS không dùng; bỏ chọn provider, nút thử mẫu, thông tin kỹ thuật model và danh sách điền đơn mẫu. UI tạo hội thoại theo cấu hình backend, gửi câu đầu trực tiếp; không còn gọi /system để hiển thị model. /store chỉ trả tên/chính sách. Lịch sử demo/Ollama cũ có nhãn, không chuyển provider ngầm. Giữ adapter, fixture và báo cáo benchmark để đối chiếu ở M1.

Kiểm sau khi dọn: backend **134 passed, 1 xfailed** (lỗi cũ đã ghi nhận), frontend chatbot **13 test đạt**, app học **111 test đạt**; Ruff và build frontend đạt.

## Refactor M1 — 11/12/2026

Backend **157 passed, 1 xfailed** trên cả Python 3.9.6 và Python 3.12.16; có 23 ca mới kiểm ranh giới điều phối/tool/dependency. Ruff check/format đạt. Frontend chatbot **13 test đạt**, TypeScript/Vite build đạt. App học **111 test đạt**, đã cập nhật bản đồ code/sơ đồ và trạng thái M1. Môi trường 3.12 còn một cảnh báo deprecation TestClient/HTTPX đã có. Xem [M1_REPORT.md](M1_REPORT.md) để đọc thay đổi và giới hạn; chưa gọi lại inference thật sau refactor.

## Tài khoản và quyền M2 — 11/12/2026

Backend **172 passed, 1 xfailed** trên Python 3.9.6 và 3.12.16; frontend **29 test đạt**, kiểm CSRF/phiên cũ/route guard và build đạt. Ruff check/format, pip check hai môi trường đạt. Đã backup, thử phục hồi và migrate bản sao database hiện tại trước khi áp dụng head 0002 lên file chính: giữ đủ 5 hội thoại, 10 lượt, 20 tin, 2 đơn mẫu và 1 ticket. Hội thoại cũ được giữ legacy, đơn chưa tự gán chủ, không tạo mật khẩu/tài khoản mặc định. Xem [M2_REPORT.md](M2_REPORT.md).

## Baseline ngày 08/12/2026

Kiểm ngày **08/12/2026**, macOS arm64, Python **3.9.6**, Node **26.0.0**, npm **11.12.1**. Backend đã cài vào `backend/.venv`; frontend đã có dependencies và package-lock. App hiện chạy bằng `python3 scripts/dev.py`, không dựa vào venv tạm để người dùng tiếp tục dùng thử.

## Phiên bản thực tế

| Backend | Phiên bản |
| --- | --- |
| fastapi | 0.128.8 |
| SQLAlchemy | 2.0.59 |
| alembic | 1.16.5 |
| pydantic | 2.13.5 |
| pydantic-settings | 2.11.0 |
| httpx | 0.28.1 |
| uvicorn | 0.39.0 |
| pytest | 8.4.2 |
| ruff | 0.17.6 |

| Frontend | Phiên bản |
| --- | --- |
| vue | 3.5.47 |
| vite | 7.3.8 |
| typescript | 5.9.3 |
| vitest | 4.1.12 |
| @vue/test-utils | 2.6.0 |

`requirements-verified-py39.txt` là snapshot backend của môi trường này; `pyproject.toml` là dependency contract. Cài snapshot từ backend trong venv mới khi cần tái tạo Python 3.9. Nó không bảo đảm cùng wheel cho mọi OS/Python. `npm ci` dùng đúng package-lock đã kiểm.

## Đã chạy

| Kiểm tra | Kết quả |
| --- | --- |
| pytest backend | **31 passed** |
| Vitest frontend | **10 passed** |
| Ruff check/format | Đạt |
| TypeScript và Vite build | Đạt, tạo bundle local |
| pip check | Không có dependency hỏng |
| Migration → ORM metadata | Không có sai khác; seed lại vẫn hai đơn mẫu |
| Script dev | Đã khởi động cả hai server, Ctrl+C dừng các process của script, khởi động lại thành công |
| UI desktop 1440×900 | Chat cuộn riêng, ô nhập nằm trong viewport |
| UI màn hẹp 390×844 | Không tràn ngang; ô nhập nằm trong viewport |
| Thao tác trình duyệt | Tạo hội thoại demo, hỏi chính sách, tra đơn, mở nguồn, handoff/resume, đổi tên, đánh giá, reload giữ lịch sử |

Backend kiểm request lặp, key khác payload, retry không nhân đôi tin nhắn, cạnh tranh, stale attempt, scope phiên, schema, body/origin, feedback, migration và lỗi provider. Frontend kiểm response cũ không ghi đè hội thoại mới, gửi ở A không làm lẫn B, chống bấm gửi trùng, retry giữ key, IME, Shift+Enter và escape HTML.

## Model thật và giới hạn

Tại baseline ngày 08/12, Ollama chưa hoạt động và chưa có model được cấu hình trên máy này. Adapter `/api/chat` đã kiểm bằng HTTPX MockTransport, gồm vòng tool result và lỗi; chưa đánh giá trên LLM thật. Giao diện có nhãn rõ khi đang chạy kịch bản demo, không fallback ngầm. Tình trạng Ollama/benchmark mới hơn được ghi ở phần M0 phía trên.

Chưa có đăng nhập khách hàng/nhân viên, quyền đa tenant, dịch vụ gửi ticket, tải lớn hoặc thẩm định mọi claim của model. Phạm vi phiên ẩn danh và tra đơn fixture phục vụ học local. Xem [ARCHITECTURE.md](ARCHITECTURE.md) và [MODEL_SETUP.md](MODEL_SETUP.md) trước khi mở rộng.


## Cập nhật M4 ngày 12/12/2026

M4 dùng GLM-4.7-Flash + phân loại một lần, schema/validator/renderer sản phẩm, migration 0004 và nguồn DB thật. Các bảng kết quả baseline phía trên là lịch sử, không mô tả toàn bộ chức năng hiện tại. Kết quả mới và giới hạn ở [M4_REPORT.md](M4_REPORT.md). Phiên này chặn listener local bằng EPERM và kết nối HTTPS model bằng ConnectError; không xác nhận smoke model thật hay giao diện end-to-end từ kiểm unit/API mô phỏng.


## Hoàn tất M3–M4 local — 12/12/2026

Backend 231 test đạt; frontend chatbot 41 test đạt; app học 111 test đạt. Ruff và pip check đạt. Migration 0004 đã kiểm backup/khôi phục và bảo toàn dữ liệu cũ. Cửa hàng/checkout mô phỏng/admin qua hành trình UI; bộ phát triển 24 ca qua UI/backend local với GLM-4.7-Flash thật đạt 24/24 trên support.intent.4, đúng 24 lần gọi model. p50 0,758 giây, p95 9,248 giây; lượt chậm nhất 20,224 giây. Các ca lỗi v2 và v3 22/24 được giữ để đối chiếu; không dùng smoke phát triển thay tập nghiệm thu giữ riêng M6. Xem [M3_REPORT.md](M3_REPORT.md) và [M4_REPORT.md](M4_REPORT.md). Mốc tiếp theo là staff tiếp nhận/trả lời M5.

## Cập nhật M5 ngày 12/12/2026

Backend **249 test đạt**, gồm **24 ca hỗ trợ/migration** khi chạy riêng. Frontend **63 test đạt**, build TypeScript/Vite đạt; có kiểm giao diện nhân viên, polling, retry, response cũ và giữ bản nháp. Ruff check/format và pip check đạt. Chi tiết ở [M5_REPORT.md](M5_REPORT.md). App học chưa được chạy lại hoặc cập nhật trong M5.

Migration hiện tại **0005**, đã kiểm nâng từ M4 có customer/legacy, cặp user/assistant, turn, feedback và ticket; foreign_key_check sạch và init-db chạy lại không seed. Hai phiên trình duyệt tách cookie đã nhắn qua lại, reload, đăng xuất/đăng nhập lại, chuyển bot và kết thúc/tạo ticket mới. Turn thật sau bàn giao dùng GLM-4.7-Flash/support.intent.4, duration_ms 1164,696, một model round. Một mẫu này không thay benchmark hoặc tập nghiệm thu M6. Database local đang chạy đã ở 0005.

## Đồng bộ app học sau M5

Đã cập nhật riêng repo 01 trong app học: hướng dẫn ba vai trò, bốn luồng và sơ đồ, bản đồ code thực tế, bài thực hành, xử lý lỗi và trạng thái/báo cáo M5. Kế hoạch nguồn ở bản chỉnh 14; M6/M7 vẫn chưa hoàn tất. Đã dựng lại mục lục cùng bản sao code/tài liệu để mở từ app, gồm migration 0005, route staff và useChatScroll. Kiểm app học **111/111 test đạt**, TypeScript/Vite build đạt; các liên kết nguồn và Mermaid được kiểm trong suite. Không dùng kết quả app học thay kiểm model hoặc nghiệm thu M6.

Đã kiểm tiếp trực tiếp trên Chrome: trang repo có đủ bốn luồng, sơ đồ hỗ trợ nhân viên dựng được, bước nhắn trực tiếp giải thích đúng việc không gọi AI, tab kế hoạch hiện M5 đã nghiệm thu và mở được toàn bộ báo cáo M5. Phát hiện watcher từng bỏ qua public/content khiến file mới bị trả HTML fallback dù đã có trên đĩa; đã bỏ cấu hình ignore này và xác nhận báo cáo tải đúng sau khi server nạp cấu hình mới. App đang chạy trên cổng 5176; không khởi động thêm process trùng cổng.


## Chẩn đoán kết nối Cloudflare — 13/12/2026

Lượt kiểm tra mới phân biệt đường kết nối trực tiếp với HTTPS proxy của môi trường chạy. Tra DNS/kết nối trực tiếp thất bại cho cả Cloudflare lẫn các tên miền đối chứng; GET công khai qua HTTPS proxy tới Cloudflare thành công. Client trước đây luôn `trust_env=False` và không truyền proxy nên bỏ qua đường kết nối đang dùng được. Việc này không đủ để kết luận DNS của toàn máy hoặc Cloudflare bị hỏng.

Đã thêm lựa chọn proxy rõ ràng cho CloudflareClient, vẫn giữ `trust_env=False` để không tự nạp toàn bộ biến môi trường. Thứ tự: `SUPPORT_CLOUDFLARE_PROXY_URL` nếu có, rồi `https_proxy`, `HTTPS_PROXY`, `http_proxy`, `HTTP_PROXY`. Chỉ HTTP/HTTPS được hỗ trợ. `ALL_PROXY`/SOCKS không tự được nạp, tránh lỗi thiếu thư viện SOCKS. Không tự chuyển tuyến hoặc retry sang đường khác khi một tuyến lỗi. Khi không khai báo proxy, client kết nối trực tiếp như trước; `SUPPORT_CLOUDFLARE_USE_ENVIRONMENT_PROXY=false` tắt việc lấy proxy môi trường. Proxy riêng vẫn được ưu tiên nếu khai báo.

Không ghi cổng proxy tạm của môi trường phát triển vào `.env`. Nếu chạy từ Terminal khác, tiến trình đó cần có proxy ổn định của chính nó hoặc đường Internet trực tiếp hoạt động. Nếu thay biến môi trường, dừng và khởi động lại backend; reloader không nhận biến mới từ Terminal khác. Không đưa URL proxy chứa thông tin đăng nhập vào Git/log.

Sau bản sửa, phép gọi model thật chỉ gửi chuỗi tổng hợp `Reply with OK.`, không đọc DB/lịch sử/đơn hàng, nhận HTTP 200 và câu `OK`. Điều này xác nhận tuyến kết nối/xác thực/model cho tiến trình kiểm thử đó; không chứng minh độ chính xác phân tích câu hỏi sản phẩm. Backend đang mở tự nạp code mới qua reloader, nhưng chưa kiểm lại một lượt chat có dữ liệu nghiệp vụ trên tiến trình này.

Phép thử ba tình huống đơn hàng qua proxy bị duyệt tự động chặn do lo ngại payload riêng tư. Không thực thi lại phép thử đó hoặc kết luận các tình huống đã đạt. Kiểm tra kết nối tối thiểu không có dữ liệu khách hàng ở trên là phương án thay thế an toàn.


Sau khi người dùng chấp thuận gửi ba ca giả lập: đã chạy qua API/DB riêng với model thật; lượt cuối prompt v7/workflow v4 đạt 3/3 và đúng ba lần gọi model. Trước đó v6 đạt 1/3 và đã phát hiện/sửa việc loại nhầm đích đơn khi mã ở đoạn trước. Không thay đổi kỳ vọng chấm để có kết quả đạt. Chi tiết và thời gian ở [CONVERSATION_HANDLING.md](CONVERSATION_HANDLING.md).


## Ngữ cảnh độc lập với chủ đề — 13/12/2026

Prompt `support.intent.9`, workflow `support.bounded.5`; thêm `SUPPORT_ORDER_CONTEXT_TTL_SECONDS=1800` cho mốc hỏi xác nhận tham chiếu. Xã giao/chính sách không làm mới thời điểm đơn hoặc xóa mã. Sau bàn giao bot_epoch vẫn chặn kết quả cũ; chỉ mã đã xác minh được giữ để hỏi xác nhận, tác vụ cũ không được tiếp tục. Đọc checkpoint cũ tương thích, không có migration SQL mới. Backend 327 test đạt; ba luồng nhiều lượt API/model thật và ba kiểm ngữ nghĩa tham chiếu đều đạt trong các lần kiểm riêng. Xem CONVERSATION_HANDLING.md để phân biệt từng loại bằng chứng.
