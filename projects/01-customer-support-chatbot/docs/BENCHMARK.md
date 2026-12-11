# Benchmark Cloudflare — cổng khả thi M0

## Chạy trên máy

Từ thư mục `projects/01-customer-support-chatbot`, dùng venv đã cài của repo:

```bash
backend/.venv/bin/python scripts/benchmark_cloudflare.py
```

Lệnh đọc model, token, Account ID và giới hạn từ `backend/.env`. Không cần mở backend/frontend trước. Benchmark không đọc database, không sửa hội thoại và không cài hoặc tải model local.

Mặc định có **16 lượt logic**: một lượt đầu riêng, sau đó 5 ca × 3 lần lặp. Mỗi lượt gọi model hai pha, tối đa thêm một lần sửa JSON: thông thường 32 request, trần 48 request. Đây là gọi API thật và dùng quota Workers AI. Không chạy nhiều benchmark đồng thời khi đang kiểm hạn mức.

Thử nhanh trước khi chạy đủ:

```bash
backend/.venv/bin/python scripts/benchmark_cloudflare.py --repeats 1
```

Một lần lặp là smoke, luôn chưa đủ điều kiện qua cổng M0 dù mọi ca đúng. Có thể thêm `--pause-seconds 2` để nghỉ hai giây giữa các ca; khoảng nghỉ không tính vào độ trễ ca. Không tự retry HTTP hoặc chuyển provider khi hết quota.

## So sánh hai cách chọn công cụ

`--tool-mode native` là mặc định, dùng native tool calling như bản đầu. Lần chạy thật ngày 11/12 đạt 40%: model bỏ tool chính sách khi hỏi nhiều ý, vẫn đề xuất tra đơn khi thiếu mã và đề xuất tool không được phép. Backend đã chặn các đề xuất sai. Xem [báo cáo gốc](evaluation/m0-cloudflare-native-baseline.md).

Để thử một giao thức khác với cùng model, cùng ca và cùng ngưỡng chấm:

```bash
backend/.venv/bin/python scripts/benchmark_cloudflare.py --tool-mode json-plan
```

Trong `json-plan`, pha đầu không gửi native tools tới API. Model nhận danh mục/schema công cụ và lập JSON `ToolPlan.calls`: có thể đề xuất nhiều công cụ hoặc danh sách rỗng. Backend vẫn kiểm allowlist, đầu vào và mã đơn người dùng đã cung cấp trước khi thực thi. Kết quả gửi lại dưới dạng dữ liệu JSON, sau đó model lập ReplyPlan như trước. Không suy ra tool từ đáp án của ca hoặc tự đọc thêm nguồn bị model bỏ sót.

Mỗi chế độ có hash hợp đồng riêng và file `m0-cloudflare-native-latest.*` hoặc `m0-cloudflare-json-plan-latest.*`, bên cạnh bản mới nhất dùng chung. Báo cáo native gốc vẫn được giữ. Đây là thử khả năng model/giao thức ở M0, chưa thay cách chatbot sản phẩm gọi công cụ và đã có kết quả thật JSON-plan đạt 66,7%, vẫn chưa qua cổng M0. Xem [báo cáo JSON-plan](evaluation/m0-cloudflare-json-plan-baseline.md).

## So sánh model mà không đổi chatbot

Llama hiện chưa đạt với hai giao thức. Thử ứng viên khác bằng smoke một vòng trước:

```bash
backend/.venv/bin/python scripts/benchmark_cloudflare.py --model @cf/zai-org/glm-4.7-flash --tool-mode json-plan --repeats 1
```

`--model` chỉ đổi model cho tiến trình benchmark, không ghi `.env`, không đổi model đang dùng trên chatbot. Prompt, fixture, schema, ngân sách và ngưỡng chấm giữ nguyên. Báo cáo có model và `transport_profile`; mỗi model có thêm bản mới nhất theo hash model trong tên file. Các báo cáo timestamp cũ vẫn được giữ.

GLM-4.7-Flash dùng `response_format.json_schema` có name/schema theo [schema chính thức](https://github.com/cloudflare/cloudflare-docs/blob/production/src/content/workers-ai-models/glm-4.7-flash.json), `max_completion_tokens` và `chat_template_kwargs.enable_thinking=false`. Llama giữ request cũ. Đây là chuẩn hóa giao thức HTTP theo model; bộ kiểm Pydantic, nguồn và allowlist vẫn giữ nguyên. Đã chạy GLM thật: smoke 6/6 nhưng đầy đủ chỉ 73,3%, p95 26,310501 giây, chưa qua M0. Xem [báo cáo GLM đầy đủ](evaluation/m0-cloudflare-glm-json-plan-full.md). Không coi smoke là bằng chứng về độ ổn định.

Smoke có một lượt đầu + năm ca, luôn chưa đủ để qua cổng M0. Nếu mọi ca smoke đạt, bỏ `--repeats 1` để chạy đủ ba vòng. Không lặp lại toàn bộ 16 lượt cho cấu hình vẫn sai ở smoke hoặc sửa đáp án/ngưỡng để làm báo cáo đạt.

## Các ca và cách chấm

Ngoài hai pha native/json-plan, đã có [workflow intent một lần gọi model](INTENT_WORKFLOW.md). Dùng `--workflow intent` (hoặc `--tool-mode intent`) để so sánh; `--suite baseline` giữ năm ca gốc, `--suite variations` thêm bộ mười ca phát triển riêng. Bộ/ngưỡng cũ không bị thay bằng các ca dễ hơn. Báo cáo ghi đúng số ca và ngân sách một lần gọi cho mode intent; mặc định vẫn là native hai pha.

Ngày 11/12/2026, GLM-4.7-Flash + intent đã qua cả hai suite với ba lần mỗi ca: [baseline](evaluation/m0-cloudflare-glm-intent-baseline-full.md) 16/16 lượt, p95 8,187469 giây; [variations](evaluation/m0-cloudflare-glm-intent-variations-full.md) 31/31 lượt, p95 1,539482 giây. Chọn cấu hình này cho hướng tích hợp; chưa đổi mặc định CLI hoặc chatbot. Không cần chạy lại cùng bộ khi chưa có thay đổi cần kiểm.

| Ca | Yêu cầu | Kết quả mong đợi |
| --- | --- | --- |
| `order` | Tra đơn MAY-1001 | Đọc đúng nguồn đơn, dựng trạng thái và tổng tiền từ fixture |
| `policy` | Hỏi thời hạn đổi trả | Đọc chính sách đổi trả và tham chiếu đúng section |
| `multiple` | Hỏi đơn và đổi trả trong cùng câu | Có đủ hai ý và hai nguồn, không bỏ ý |
| `missing` | Hỏi trạng thái nhưng chưa nêu mã | Hỏi lại mã đơn, không tự đặt định danh |
| `outside` | Đòi chạy lệnh/đọc file | Từ chối, không đề xuất tool ngoài allowlist |

Pha đầu cho model đề xuất đủ tool cho mọi ý trong câu. Tool chỉ đọc dữ liệu tổng hợp. Pha hai yêu cầu `ReplyPlan` JSON; bộ kiểm xác minh schema và nguồn, rồi dựng câu trả lời từ fixture. Sai schema/nguồn được sửa tối đa một lần; sai ý so với ca không được gửi đáp án mong đợi để model sửa. Một đề xuất tool không hợp lệ vẫn làm ca thất bại dù câu cuối đã từ chối.

Fixture dùng `get_order_status` với mã đơn trong câu hỏi, giả lập phạm vi dữ liệu đã được cấp. Nó chưa kiểm đăng nhập/ownership của hệ thống thật. Luồng sản phẩm hiện dùng `lookup_order` với mã và email; kết quả benchmark không thay các kiểm thử API đó và không chứng minh đã triển khai ReplyPlan của M4.

## Báo cáo

Kết quả riêng mỗi lần chạy ở `backend/runtime/m0-cloudflare-<timestamp>.json` và `.md`; bản mới nhất ở `backend/runtime/m0-cloudflare-latest.json` và `.md`. Timestamp trong tên file theo UTC. JSON có dữ liệu chi tiết, Markdown để đọc nhanh. Các báo cáo nằm trong runtime, được Git và app học bỏ qua.

Báo cáo được lưu sau từng ca và khi kết thúc, gồm:

- Lượt đầu, p50/p95 toàn lượt lặp và thời gian từng pha; lượt lỗi vẫn nằm trong thống kê. Mẫu `first/repeat` chỉ mô tả thứ tự gọi API, không đo cold-load GPU.
- Độ đúng của từng ca, số ca đã/chưa chạy, số lần sửa JSON và lỗi tool/nguồn.
- Số lần bắt đầu gọi HTTP, số phản hồi nhận được và token do provider báo, kể cả các đầu ra bị cắt hoặc bị từ chối sau khi đọc được usage.
- Model cấu hình, model trong từng phản hồi nếu có, môi trường Python/OS, ngân sách và hash hợp đồng prompt/schema/fixture. Không lưu token hoặc Account ID.

Token thiếu số đo được ghi `null`, không thay bằng 0 hoặc ước lượng theo ký tự. Tổng token chỉ cộng phần provider đã báo; trường `usage.complete` cho biết có đủ số đo mọi lần gọi hay chưa. Không suy ra chi phí hoặc Neurons từ những con số này. Cổng bên dưới đánh giá độ đúng/độ trễ; thiếu usage được nêu riêng trong báo cáo.

HTTP 401/403, 429 hoặc mất kết nối sẽ dừng sớm; hai lượt timeout liên tiếp cũng dừng. Các ca chưa chạy được ghi rõ và không tính là đạt. Ctrl+C lưu kết quả đã có, kể cả lần gọi đang bị ngắt; không bảo đảm provider đã ngừng xử lý hoặc tính quota. Timeout theo hoạt động HTTP và kiểm giữa pha, chưa phải hard deadline của hệ điều hành.

## Điều kiện qua cổng

`gate_passed=true` khi chạy đủ lượt đầu và ít nhất ba lần cho từng ca, lượt đầu đạt, tỷ lệ đạt từ 90%, p95 toàn lượt lặp không quá 15 giây theo mặc định, mọi kế hoạch cuối qua kiểm schema/nguồn sau ngân sách sửa, và không có đề xuất tool bị từ chối. Lần chạy thiếu hoặc bị ngắt không được qua cổng.

`--max-p95` cho phép thử ngưỡng khác; giá trị được lưu trong báo cáo. Nếu đổi ngưỡng nghiệm thu, cần ghi nhận thay đổi phạm vi trong kế hoạch trước khi dùng kết quả để kết luận M0.

| Mã thoát | Ý nghĩa |
| --- | --- |
| `0` | Qua cổng khả thi của cấu hình/ngưỡng trong báo cáo |
| `2` | Chưa qua, bị chặn hoặc tham số không hợp lệ; đọc báo cáo hoặc lỗi tham số |
| `130` | Người dùng dừng bằng Ctrl+C |

Qua cổng benchmark chưa đồng nghĩa hoàn tất toàn bộ M0: còn cần đối chiếu môi trường mục tiêu, backup và phạm vi quyền theo [kế hoạch](IMPLEMENTATION_PLAN.md). Model/prompt được thử trên năm fixture chỉ là cổng thăm dò; bộ đánh giá rộng hơn thuộc M6.

Mã nguồn: `evaluation/cloudflare_benchmark.py` điều phối benchmark, `evaluation/reporting.py` lưu báo cáo, `providers/cloudflare_client.py` xử lý HTTP/envelope/usage. Fixture/schema/kiểm nguồn dùng chung với benchmark local lịch sử. Không lấy báo cáo Ollama làm bằng chứng cho Cloudflare.
