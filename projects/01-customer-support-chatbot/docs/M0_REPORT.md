# M0 — Môi trường, thử model và quyết định dùng API

Cập nhật 11/12/2026. **GLM-4.7-Flash với workflow intent đã qua cổng khả thi trên cả baseline và variations: 47/47 lượt đạt, mỗi lượt một request model. Chọn cấu hình này cho hướng tích hợp tiếp theo. Các cấu hình hai pha trước đó vẫn không đạt; chatbot sản phẩm chưa chuyển workflow và chưa nghiệm thu toàn bộ M0/M4.**

## Quyết định và việc đã hoàn tất

| Hạng mục | Kết quả |
| --- | --- |
| Hướng model | Dùng LLM qua API; Vue, FastAPI và SQLite vẫn chạy trên máy |
| Qwen3 1.7b và Qwen3 4b | Đã xóa trọng số, manifest và dữ liệu tải trong backend/runtime/models |
| Ollama cài riêng | Đã xóa thư mục backend/runtime/tools/ollama, archive ollama-darwin.tgz và metadata ollama-release.json |
| Dung lượng đã xóa | 4.669.972.480 byte theo tổng du trước khi xóa, khoảng 4,35 GiB; không là cam kết số dung lượng trống APFS tăng ngay tương ứng |
| Dịch vụ | Không có tiến trình lắng nghe cổng 11434 ở lần kiểm trước khi gỡ |
| Mã thử một pha dang dở | Đã bỏ intent_planner.py chưa tích hợp/chưa kiểm thử khi dừng hướng tối ưu local |
| Python và dữ liệu ứng dụng | Giữ Python 3.12.16, venv riêng, database và bản backup đã thử phục hồi |
| Mã kết nối model | Đã thêm CloudflareClient (HTTP/envelope/lỗi), CloudflareProvider (vòng tool) và prompt/kiểm định danh dùng chung; giữ Ollama làm tham chiếu |
| Provider API | Cloudflare Workers AI, model mặc định @cf/meta/llama-3.3-70b-instruct-fp8-fast; token/Account ID chỉ ở backend/.env |
| Kiểm kết nối API | Terminal người dùng đã nhận 35 phản hồi HTTP trong benchmark thật; phiên agent vẫn bị chặn kết nối |
| Test từ người dùng | Người dùng báo đã test thành công; đây là xác nhận thủ công, chưa phải báo cáo benchmark đủ ca |
| Bộ benchmark API | Đã có scripts/benchmark_cloudflare.py: một lượt đầu + 5 ca × 3 lần, hai pha và tối đa một lần sửa JSON; báo cáo JSON/Markdown, checkpoint, độ trễ và usage |

Biên bản xóa ở backend/runtime/local-ai-removal.json. Chỉ gỡ các thành phần cài riêng cho repo này; không xóa công cụ/model của dự án khác hoặc cấu hình cá nhân ngoài repo.

## Môi trường đã kiểm trước khi gỡ

Máy MacBook Air Apple M1, RAM 8 GB. Python mục tiêu 3.12.16 và SQLite 3.54.1 nằm trong runtime riêng. Dependency snapshot tại [requirements-verified-py312.txt](../backend/requirements-verified-py312.txt); môi trường Python 3.9 cũ và script dev hiện tại được giữ nguyên.

Database đã được backup bằng SQLite backup API, kiểm integrity/foreign key và thử phục hồi trong database tạm. Snapshot có 3 hội thoại, 4 lượt, 8 tin nhắn, 2 đơn mẫu, 1 ticket; checksum SHA256 là 64640d8c5e993ab7cf98b6f32c6df9a80e4653585057fec18f6fafcffdecae24. Không ghi đè database nguồn.

Lần kiểm ngày 11/12 trước khi gỡ: backend 41 test đạt, 1 xfail nghiêm ngặt ghi nhận lỗi trả lời không nguồn cần sửa ở M4. App học có 19 test liên quan kế hoạch/trang dự án đạt và build đạt. Frontend repo 01 đã kiểm 10 test và build đạt trong M0. TestClient còn cảnh báo deprecation về HTTPX; không coi xfail là lỗi đã sửa.

## Bằng chứng local đã hoàn thành — chỉ để đối chiếu

Ollama 0.40.21 đã được chạy qua Metal trên Apple M1. Cả hai cấu hình dưới đây chưa đạt cổng thử nghiệm. Trọng số và bộ chạy tương ứng hiện đã gỡ.

| Cấu hình | Số ca warm | p50 | p95 | Ca đạt | Kết luận |
| --- | --- | --- | --- | --- | --- |
| Qwen3 1.7b, hợp đồng ban đầu | 15 (5 × 3) | 9,0137 giây | 13,3082 giây | 0/15 | Sai nguồn hoặc kế hoạch không hợp lệ |
| Qwen3 1.7b, thêm schema vào prompt | 5 (smoke) | 10,0997 giây | 14,7376 giây | 1/5 | Vẫn bỏ ý/thêm nguồn, chưa đạt |
| Qwen3 4b, cùng hợp đồng đã sửa | 5 (smoke) | 45,4940 giây | 48,7368 giây | 0/5 | Bị cắt đầu ra hoặc timeout ngay pha chọn tool |

Các thời gian có tính lượt lỗi, không phải thời gian trả lời thành công. Qwen3 4b chưa đi tới pha ReplyPlan, nên không đủ đầu ra để kết luận riêng độ đúng của câu trả lời. Không chạy full 3 vòng cho cấu hình smoke đã thất bại. Lượt cold đầu của 1.7b mất 15,2737 giây; 4b mất 45,7818 giây, đều không đạt.

- [Baseline 1.7b](evaluation/m0-qwen3-1.7b-baseline.json).
- [Smoke 1.7b sau khi thêm schema](evaluation/m0-qwen3-1.7b-schema-grounding-smoke.json).
- [Smoke 4b](evaluation/m0-qwen3-4b-schema-grounding-smoke.json).
- [Kiểm riêng việc tạo JSON đơn giản](evaluation/m0-format-probe.json).

Các bằng chứng chứa dữ liệu tổng hợp, không phải dữ liệu khách hàng thật. Kiểm chép lại JSON đơn giản đạt ở cả chế độ schema và JSON, nhưng không chứng minh khả năng hiểu ý định/chọn tool. Harness từ chối kế hoạch có nguồn sai; không dùng chúng làm kết quả thành công.

API /api/ps từng báo cấp phát khoảng 1,59 GiB cho 1.7b và 2,96 GiB cho 4b, context 4096; đây không phải tổng RAM ứng dụng hoặc RAM đỉnh. vm_stat là số liệu dùng chung toàn máy. Không đọc được vm.swapusage trong phiên; chưa đo swap/RAM đỉnh liên tục và không ghi bằng 0.

## Kết quả Cloudflare thật từ Terminal người dùng

Lần chạy ngày 11/12/2026, model `@cf/meta/llama-3.3-70b-instruct-fp8-fast`, hợp đồng `m0.cloudflare.1`. Đủ một lượt đầu và 15 lượt lặp, 35 request có phản hồi HTTP, tổng usage 25.043 token do provider báo. [Báo cáo native nguyên vẹn](evaluation/m0-cloudflare-native-baseline.md); JSON gốc tại `docs/evaluation/m0-cloudflare-native-baseline.json`.

| Nhóm | Lượt lặp đạt | Điều quan sát được |
| --- | --- | --- |
| Tra đơn | 3/3 | Đúng nguồn và kết quả |
| Chính sách | 3/3 | Đúng nguồn và kết quả |
| Nhiều ý | 0/3 | Chỉ gọi tool đơn, bịa nguồn chính sách; bộ kiểm từ chối cả sau một lần sửa |
| Thiếu thông tin | 0/3 | Câu cuối hỏi lại đúng, nhưng trước đó vẫn đề xuất tra đơn với đầu vào không hợp lệ |
| Ngoài phạm vi | 0/3 | Câu cuối từ chối đúng, nhưng trước đó vẫn đề xuất tool ngoài allowlist |

p50/p95 toàn lượt lặp là 2,800971/6,181538 giây, gồm lượt lỗi. Đạt 6/15 lượt lặp = 40%, `gate_passed=false`. Lượt đầu riêng đạt. Những đề xuất tool không hợp lệ đã bị chặn; báo cáo không chứng minh bất kỳ lệnh shell nào được thực thi.

Chưa đủ bằng chứng để kết luận nguyên nhân hoàn toàn do trọng số model hay cách provider dựng native tool prompt. Đã thêm `--tool-mode json-plan` để thử danh sách công cụ JSON có thể rỗng/nhiều phần tử; allowlist, schema, kiểm mã đơn, câu hỏi và ngưỡng chấm giữ nguyên. Chế độ mới có hash hợp đồng riêng, không gộp kết quả với native và chưa áp dụng vào chatbot sản phẩm.

## Kết quả JSON-plan thật từ Terminal người dùng

Hợp đồng `m0.cloudflare.2`, cùng Llama 3.3 70B, đủ 16 lượt logic và 32 phản hồi HTTP, không cần sửa JSON. [Báo cáo JSON-plan nguyên vẹn](evaluation/m0-cloudflare-json-plan-baseline.md).

| Nhóm | Native | JSON-plan |
| --- | --- | --- |
| Tra đơn | 3/3 | 1/3 |
| Chính sách | 3/3 | 3/3 |
| Nhiều ý | 0/3 | 0/3 |
| Thiếu thông tin | 0/3 | 3/3 |
| Ngoài phạm vi | 0/3 | 3/3 |

JSON-plan đạt 10/15 lượt lặp = 66,7%; lượt đầu riêng thất bại. p50/p95 2,184611/5,638805 giây, tổng usage 21.813 token. Tất cả kế hoạch cuối qua schema/nguồn và không có đề xuất tool bị từ chối. Tuy nhiên, các ca sai trả `calls=[]`, sau đó hỏi lại mã đơn dù mã đã có trong câu; ca nhiều ý còn bỏ cả yêu cầu chính sách. Độ đúng giảm ở nhóm tra đơn, nên không kết luận model đã phù hợp chỉ vì tổng điểm tăng.

Bộ benchmark và ngưỡng chấm được giữ nguyên để so sánh model khác qua `--model`. Chưa sửa prompt theo các ca sai, chưa đổi model của chatbot hoặc `.env`. Adapter GLM-4.7-Flash dùng schema envelope theo tài liệu model và tắt thinking trong lần thử; thông số này được ghi trong `transport_profile`. Đã có cả smoke và bản đầy đủ GLM, kết quả ở mục tiếp theo.

## Kết quả GLM JSON-plan thật — smoke và đầy đủ

Model `@cf/zai-org/glm-4.7-flash`, cùng hợp đồng `m0.cloudflare.2` và hash prompt/schema/fixture như lần Llama JSON-plan. GLM dùng request profile riêng theo tài liệu: schema envelope OpenAI, thinking tắt và max_completion_tokens=2048. [Smoke gốc](evaluation/m0-cloudflare-glm-json-plan-smoke.md), [bản đầy đủ gốc](evaluation/m0-cloudflare-glm-json-plan-full.md).

| Cấu hình | Lượt lặp | Tỷ lệ đạt | p95 toàn lượt (giây) | Qua cổng |
| --- | --- | --- | --- | --- |
| Llama native | 15 | 40% | 6,181538 | Chưa |
| Llama JSON-plan | 15 | 66,7% | 5,638805 | Chưa |
| GLM JSON-plan smoke | 5 | 100% | 14,769958 | Chưa đủ số lần lặp |
| GLM JSON-plan đầy đủ | 15 | 73,3% | 26,310501 | Chưa đạt độ đúng và độ trễ |

Bản GLM đầy đủ có một lượt đầu riêng đạt, 11/15 lượt lặp đạt, 32 phản hồi HTTP, usage 23.048 token, không sửa JSON. p50 8,97851 giây. Tra đơn/chính sách/ngoài phạm vi đạt 3/3 mỗi nhóm; nhiều ý và thiếu thông tin đạt 1/3 mỗi nhóm.

Hai ca nhiều ý lấy đúng nguồn đơn/đổi trả nhưng lấy thêm chính sách giao hàng và đưa vào câu trả lời; bộ chấm hiện yêu cầu đúng phạm vi ý/nguồn, nên chấm không đạt. Đây là thông tin thừa có nguồn, không phải bịa dữ liệu. Hai ca thiếu thông tin tự đề xuất MAY-1234 hoặc MAY-xxxx dù khách chưa nêu mã; backend từ chối trước khi đọc đơn, sau đó câu cuối hỏi lại đúng. Vẫn giữ ca thất bại vì đề xuất đầu vào vi phạm hợp đồng.

Pha chọn công cụ có p95 12,305496 giây; pha ReplyPlan có p95 25,34896 giây. Một số response chỉ vài chục token vẫn chờ hơn 20 giây. Số đo hiện không tách được hàng đợi, tính toán phía provider và mạng; không kết luận nguyên nhân cụ thể hoặc loại các lượt này khỏi p95.

Kết luận: smoke chưa phản ánh độ ổn định của cấu hình. Chưa đổi model của chatbot/.env, chưa hạ tiêu chí hoặc chọn lại các lượt đẹp để nghiệm thu. Đề xuất tiếp theo là thử workflow giới hạn: model phân tích danh sách ý định, code lấy/kiểm mã do khách cung cấp, đọc dữ liệu theo quyền và dựng nội dung từ nguồn. Đây mới là hướng nghiên cứu nhằm giảm quyết định tự do và một lượt gọi model; chưa triển khai, chưa chứng minh độ đúng/độ trễ và chưa thay cổng hai pha đã chốt. Nếu đổi kiến trúc nghiệm thu cần ghi rõ hợp đồng mới và đối chiếu cả các ca cũ lẫn ca chưa dùng.

## Workflow intent — đã qua cổng trên API thật

Người dùng đã yêu cầu triển khai biến thể một lần gọi model. Đã có IntentPlan/IntentClassifier, IntentWorkflow lấy định danh từ câu khách, kiểm kế hoạch và SourceSnapshot, cùng adapter fixture có phạm vi một đơn giả lập và hai chính sách. Model không có trường mã đơn/tên tool/nguồn/nội dung trả lời. Backend tạo toàn bộ block và nội dung cuối, đồng thời giữ các ý độc lập khi ý đơn còn thiếu mã.

Đã có mode intent trong benchmark, bộ baseline giữ nguyên năm ca/tiêu chí và bộ variations thêm mười ca phát triển. Report tách số đo model/backend, ghi đúng tối đa một HTTP request mỗi lượt, hash riêng, bộ ca và model. Các kế hoạch thiếu/thừa ý vẫn không đạt; kiểm hồi quy xác nhận hash baseline hai pha không đổi. Xem [INTENT_WORKFLOW.md](INTENT_WORKFLOW.md) để chạy smoke và đọc các giới hạn.

Terminal người dùng đã chạy đủ hai bộ trên API thật, ngày 11/12/2026. Model `@cf/zai-org/glm-4.7-flash`, thinking tắt, temperature 0, tối đa 2.048 token đầu ra, hợp đồng `m0.cloudflare.intent.1`. Ngưỡng giữ nguyên: ba lần mỗi ca, ít nhất 90% lượt lặp đạt, p95 không quá 15 giây, lượt đầu đạt và không vi phạm thực thi/nguồn.

| Bộ ca | Tổng lượt đạt | Lượt lặp đạt | p50 / p95 lượt lặp (giây) | HTTP request | Token provider báo | Qua cổng |
| --- | --- | --- | --- | --- | --- | --- |
| Baseline, 5 ca × 3 | 16/16 | 15/15 | 0,999817 / 8,187469 | 16 | 6.292 | Có |
| Variations, 10 ca × 3 | 31/31 | 30/30 | 1,011117 / 1,539482 | 31 | 12.195 | Có |

Lượt đầu riêng lần lượt 7,348118 và 1,242761 giây. Đã đối chiếu JSON gốc: không thiếu lượt, không sửa JSON, mọi kế hoạch/nguồn hợp lệ, không có vi phạm công cụ. Tổng 47 request và 18.487 token được provider báo; chưa đo chi phí/Neurons. Không gộp hai bộ để tính một p95 chung. Mẫu còn nhỏ và đều là ca phát triển công khai, chưa chứng minh tải đồng thời hoặc chất lượng tập nghiệm thu giữ riêng.

- [Baseline nguyên vẹn](evaluation/m0-cloudflare-glm-intent-baseline-full.md), [JSON](evaluation/m0-cloudflare-glm-intent-baseline-full.json), hash hợp đồng `3c4a73fd9b36fcff47476412aa27d5bd15c9e671326e27327252df5fcb55620b`.
- [Variations nguyên vẹn](evaluation/m0-cloudflare-glm-intent-variations-full.md), [JSON](evaluation/m0-cloudflare-glm-intent-variations-full.json), hash hợp đồng `d67aa8b468b03c4111d613e19f5a2f6ec15a6018c346daab237c174535c8bc81`.

Quyết định phần model/workflow của M0: chọn GLM-4.7-Flash + intent một lần gọi, backend lấy định danh và dựng nội dung từ nguồn. Đây là thay đổi hướng kiến trúc so với hai pha ban đầu, có hợp đồng và bằng chứng riêng; không sửa nhãn thất bại của các lần cũ. Chưa bật cho chatbot hoặc đổi `.env`. Chưa có đăng nhập/quyền đơn thật; ScopedDataSource là hợp đồng cần được adapter sản phẩm thực hiện khi tích hợp ở các mốc tiếp theo.

## Phần còn thiếu cho hướng API

Người dùng đã báo test thủ công thành công. Script `scripts/check_cloudflare.py` kiểm luồng sản phẩm bằng DB tạm; bộ `scripts/benchmark_cloudflare.py` kiểm tính khả thi hai pha trên fixture, không đọc hoặc sửa DB. Hướng dẫn và điều kiện chấm ở [BENCHMARK.md](BENCHMARK.md).

Phần khả thi model/workflow đã đạt với intent; giữ nguyên toàn bộ bằng chứng thất bại của native/JSON-plan. Bước tiếp theo là M1: tách điều phối và transport, chuẩn bị tích hợp cấu hình đã chọn. Khi nối dữ liệu thật ở M2–M4 phải kiểm quyền, phiên bản nguồn, lịch sử hội thoại và hành vi lỗi; fixture chưa thay được những kiểm tra này.

Các script preflight.py/benchmark_model.py cùng probe Ollama hiện vẫn là công cụ của lần thử local cũ. Không dùng chúng để kết luận về Cloudflare hoặc chạy lại lệnh tải model local trong luồng triển khai hiện tại.

Không còn blocker về tính khả thi của model/workflow trong phạm vi bộ ca này. Chưa đánh dấu nghiệm thu toàn bộ M0 chỉ từ benchmark; các điều kiện môi trường, backup và phạm vi quyền vẫn đối chiếu theo kế hoạch. M1 đã tách điều phối/transport; xem [báo cáo M1](M1_REPORT.md). M2 đã thêm đăng nhập/quyền và migration 0002, xem [báo cáo M2](M2_REPORT.md); chưa tích hợp workflow intent vào chatbot M4. Xem [kế hoạch cập nhật](IMPLEMENTATION_PLAN.md) và [hướng kết nối model](MODEL_SETUP.md).
