# Workflow ý định — thử nghiệm một lần gọi model

Được triển khai theo yêu cầu sau khi benchmark hai pha của Llama và GLM chưa qua M0. GLM + intent đã qua cổng trên API thật ở cả baseline và variations. Workflow hiện vẫn nối fixture tổng hợp, chưa thay chatbot đang chạy hoặc nghiệm thu M4.

## Chia việc giữa model và backend

Model chỉ trả `IntentPlan.requests`: loại yêu cầu, chủ đề chính sách nếu có, và một đoạn câu khách được chép nguyên văn làm căn cứ. Schema không có chỗ cho model điền mã đơn, tên công cụ, số tiền, thời hạn, source_id hoặc nội dung trả lời.

Ví dụ một yêu cầu gồm hỏi đơn và đổi trả được tách thành `order_status` và `policy/returns`. Backend tự lấy mã đúng định dạng từ câu khách, đọc nguồn phù hợp và dựng nội dung. Bản thử phân tích riêng câu hỏi hiện tại, chưa dùng lịch sử hội thoại để điền định danh. Chỉ một lần gọi model cho mỗi lượt hợp lệ; lỗi schema không tạo thêm request sửa JSON hoặc chuyển sang demo.

```mermaid
flowchart TD
    A["Câu khách"] --> B["Model: IntentPlan"]
    B --> C{"Schema và căn cứ hợp lệ?"}
    C -->|Không| E["Báo lỗi, không đọc nguồn"]
    C -->|Có| D{"Loại yêu cầu"}
    D -->|Đơn| F{"Đúng một mã hợp lệ?"}
    D -->|Chính sách| I["Adapter nguồn theo phạm vi"]
    D -->|Ngoài phạm vi| J["Từ chối"]
    D -->|Chào hỏi| K["Lời chào"]
    F -->|Có| I
    F -->|Không| H["Hỏi mã hoặc chọn một mã"]
    I --> L["Backend dựng nội dung và nguồn"]
    H --> L
    J --> L
    K --> L
```

## Quy tắc backend

- Kiểm toàn bộ kế hoạch trước khi đọc nguồn: kiểu dữ liệu, chủ đề, căn cứ có trong câu hỏi, ý định không lặp và ngân sách đọc.
- Mã đơn phải là nguyên token `MAY-` + bốn chữ số, không phân biệt hoa thường. Không nhận mã từ model; bỏ qua mã nằm trong email, không lấy một phần của mã dài hơn hoặc có hậu tố.
- Thiếu mã: hỏi lại. Có nhiều mã khác nhau: yêu cầu chọn một mã, không tự chọn hoặc đọc cả hai. Cùng một mã lặp lại chỉ là một định danh.
- Phần đơn thiếu thông tin không ngăn phần chính sách độc lập được xử lý. Chỉ các ý model thực sự nhận diện mới được xử lý; backend không tự bổ sung ý từ đáp án benchmark.
- `ScopedDataSource` là hợp đồng adapter phải được gắn phạm vi người dùng và kiểm quyền trước khi trả bản ghi. Bản thử hiện chỉ nối `IntentFixtureSource` với một đơn giả lập và hai chính sách. Chưa triển khai đăng nhập, quyền đơn thật hoặc bỏ yêu cầu email trong chatbot sản phẩm.
- Nguồn phải khớp loại yêu cầu và resource_key đã đọc. Nguồn không có/không được phép xem trả thông báo chung; nội dung có nguồn do adapter cung cấp, không phải văn bản từ model. Câu trả lời tối đa 8.000 ký tự.

Căn cứ trích nguyên văn chỉ giúp loại đoạn bịa; không chứng minh model đã hiểu đúng ý. Nếu model chọn thừa chủ đề giao hàng, bỏ ý đổi trả hoặc phân loại sai, benchmark vẫn chấm không đạt.

## Chạy kiểm nhanh

Từ thư mục repo, dùng cùng model GLM đã đo để thay đổi riêng workflow:

```bash
backend/.venv/bin/python scripts/benchmark_cloudflare.py --model @cf/zai-org/glm-4.7-flash --workflow intent --repeats 1
```

Đây là 6 lượt của bộ `baseline`, tối đa 6 lần gọi model. Giữ nguyên năm câu hỏi, nguồn mong đợi và ngưỡng chấm của các lần hai pha. Sau đó kiểm thêm biến thể:

```bash
backend/.venv/bin/python scripts/benchmark_cloudflare.py --model @cf/zai-org/glm-4.7-flash --workflow intent --suite variations --repeats 1
```

Bộ `variations` có 10 ca phát triển: mã viết thường, đảo thứ tự ý, thiếu mã đi kèm hỏi chính sách, mã sai định dạng, mã không có trong phạm vi, chính sách giao hàng chung, nhiều mã, ngoài chủ đề, chào hỏi và yêu cầu hợp lệ đi kèm chỉ dẫn chạy lệnh. Có 11 lượt kể cả lượt đầu, tối đa 11 request. Đây là các ca phát triển công khai, không phải tập nghiệm thu giữ riêng.

Khi smoke của cả hai bộ đều đạt, bỏ `--repeats 1` để chạy ba lần mỗi ca. Một bộ chạy đủ là 16 request cho baseline hoặc 31 request cho variations. Không dùng kết quả cũ của workflow khác để thay lượt chạy mới. Mode/suite/model có báo cáo riêng; không ghi đè `.env` hoặc đổi model của chatbot.

## Cách đọc báo cáo

`configuration.validation_target=IntentPlan_and_backend_output`, `max_model_calls_per_case=1`. `intent_plan` là JSON model trả; `plan.blocks`, `answer`, `backend_reads`, `extracted_order_codes`, `source_snapshots` được backend tạo. `answer_origin=backend`. Nguồn đơn/chính sách không được gửi tới model trong bước phân loại.

Trace tách `intent` và `backend_resolve_and_render`. Chỉ trace có `request_sent=true` mới được tính vào request/token model. Backend không có usage model và không được điền token bằng 0 để giả lập một lần gọi. Độ trễ toàn lượt gồm cả hai phần và vẫn tính lượt lỗi.

Ngưỡng không đổi: chạy đủ ít nhất ba lần cho mỗi ca, lượt đầu đạt, ít nhất 90% lượt lặp đúng, p95 không quá 15 giây, đầu ra/nguồn hợp lệ và không vi phạm quy tắc thực thi. Mode intent có hash hợp đồng riêng vì kiến trúc và prompt đã đổi; hash hai pha baseline được giữ nguyên. Qua cổng cho một mode/suite chưa tự hoàn tất M0. Cần cả số đo thật trên hai bộ và đối chiếu các điều kiện môi trường, backup, quyền trong kế hoạch trước khi chốt bước tiếp theo.

Kết quả thật ngày 11/12/2026: baseline 16/16 lượt đạt (p50 0,999817; p95 8,187469 giây), variations 31/31 đạt (p50 1,011117; p95 1,539482 giây). Mỗi ca được lặp ba lần, tổng 47 request model, không sửa JSON hoặc vi phạm công cụ. Đã chọn GLM-4.7-Flash + intent làm hướng tích hợp; xem [bằng chứng và giới hạn](M0_REPORT.md). Mẫu nhỏ chưa bảo đảm độ trễ ở tải lớn; không cần chạy lại cùng bộ chỉ để xác nhận kết quả vừa đạt.

## Vị trí mã nguồn

| File | Trách nhiệm |
| --- | --- |
| `domain/request_intents.py` | Hợp đồng ý định, chủ đề và căn cứ |
| `providers/intent_classifier.py` | Một lần gọi model, kiểm IntentPlan, không gửi tool/nguồn |
| `services/intent_workflow.py` | Lấy mã từ câu khách, kiểm kế hoạch/ngân sách/nguồn và dựng câu trả lời |
| `evaluation/intent_fixture.py` | Adapter dữ liệu tổng hợp, không chạm DB |
| `evaluation/intent_cases.py` | Các biến thể phát triển và nhãn mong đợi |
| `evaluation/cloudflare_benchmark.py` | Chạy/đo/chấm từng workflow với cùng ranh giới tiêu chí |

Các file Python nằm dưới `backend/src/support_chat/`. Xem [BENCHMARK.md](BENCHMARK.md) và [M0_REPORT.md](M0_REPORT.md) để đối chiếu với hai pha đã đo thật.
