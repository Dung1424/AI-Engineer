# Chặng 6 — Tool, workflow và agent có giới hạn

**Bắt đầu tại [Bài 01.01 — Từ hàm Python tới một tool](01-tools-and-workflows/lessons/01-functions-as-tools.md).** Chặng này học cách biến yêu cầu nhiều bước thành chương trình có kiểm tra, lưu tiến độ và phục hồi khi lỗi. Bạn có thể bấm thử ngay **Phòng thí nghiệm Tool & Workflow tương tác** và chạy từng đoạn code Python ngay trong bài mà chưa cần framework agent hay cài Ollama.

Ví dụ xuyên suốt là báo cáo doanh số: đọc CSV → kiểm dữ liệu → tính chính xác bằng Python `Decimal` (`91.45 USD`) → tạo nháp gắn hash → xem/duyệt đúng bản → lưu kết quả vào SQLite trong một transaction nguyên tử. Bạn sẽ nắm chắc phần nào giao cho model đề xuất, phần nào ứng dụng phải quyết định và kiểm chứng.

## Phòng thí nghiệm Tool, Workflow & Agent tương tác ngay trong App học

Mỗi bài học Chặng 6 đi kèm thanh **Phòng thí nghiệm Tool & Workflow** gồm 6 mô phỏng tương tác trực tiếp:

1. **Tool & Allowlist:** thử 4 đề xuất JSON từ model (hợp lệ, chèn `file_path`, đòi `publish_report`, sai miền giá trị) để thấy cổng Allowlist, Schema và Trusted Context chặn ngay lập tức.
2. **State & Review:** bấm tiến bước qua đồ thị trạng thái (`created → validated → drafted → awaiting_review`), thử nhảy cóc và thử duyệt khi lệch `draft_hash` (`409 CONFLICT`).
3. **Retry & Timeout:** đổi loại lỗi (`503` vs trùng `order_id`), đổi loại tool (`read_only` vs `send_email`) và chỉnh `max_attempts`.
4. **Idempotency & Lock:** kiểm chứng trùng key cùng payload (replay an toàn), trùng key khác payload (`409`), và 2 request cùng `expected_version = 0`.
5. **Agent Budget Loop:** bấm chạy từng turn gọi nhiều tool, xem trần `max_turns` / `max_tool_calls` và bước xác minh cuối độc lập.
6. **Trace & Đối chiếu:** đối chiếu tổng Golden `24.00 + 41.95 + 25.50 = 91.45 USD` và bật thử **crash trước commit** để thấy SQLite rollback sạch.

## Học xong làm được gì?

Bạn tự viết được một tool có schema, ghép thành workflow, đọc state/trace để tìm lỗi, xử lý request lặp và chạy tiếp sau khi mở lại chương trình. Sau đó bạn thử một vòng lặp tool calling có ngân sách, rồi dùng API điều khiển project báo cáo có các lớp rõ ràng — kết nối thẳng tới **Repo 10 (`10-ops-copilot-agent`)** và **Repo 11 (`11-voice-support-agent`)**.

**8 phần, 32 bài, 64 câu luyện, 8 lab và 12 hàm tự viết.** Mỗi phần có bài đọc theo thứ tự, `example.py`, `exercises.py` và đáp án riêng `solutions.py`.

| Phần | Cần hiểu | Làm được sau phần này |
| --- | --- | --- |
| [01. Tool và workflow](01-tools-and-workflows/README.md) | Hàm, tool, workflow, agent khác nhau ở đâu | Đặt ranh giới model đề xuất và app thực thi |
| [02. Hợp đồng và quyền](02-contracts-and-permissions/README.md) | Schema, allowlist, context, dữ liệu không đáng tin | Chặn tool hoặc arguments sai trước khi chạy |
| [03. State và checkpoint](03-workflow-and-state/README.md) | Trạng thái, snapshot, chuyển bước, review | Mở chương trình mới vẫn tiếp tục đúng dữ liệu |
| [04. Lỗi và phục hồi](04-errors-and-recovery/README.md) | Lỗi tạm thời, retry, timeout, resume, cancel | Biết khi nào thử lại và khi nào dừng |
| [05. Request lặp và transaction](05-idempotency-and-transactions/README.md) | Idempotency, rollback, version, cạnh tranh | Tránh tạo trùng và tránh ghi bằng state cũ |
| [06. Agent có giới hạn](06-bounded-agents/README.md) | Vòng lặp tool calling, budget, model thật | Phân biệt dừng vòng lặp với hoàn thành nghiệp vụ |
| [07. Trace và đánh giá](07-tracing-and-evaluation/README.md) | Event, golden fixture, lỗi chủ động | Kiểm số liệu và chứng minh đường xử lý |
| [08. Project và API](08-report-project-and-api/README.md) | Các lớp, CLI, API, giới hạn triển khai | Tự chạy từ dữ liệu đầu vào tới kết quả đã duyệt |

## Cách học mỗi buổi

1. Kéo/bấm thử mô phỏng liên quan trên **Phòng thí nghiệm Tool & Workflow** để thấy cơ chế bằng mắt trước.
2. Đọc bài học ngắn, bấm **Chạy thử** khối code Python ngay trong bài rồi tự trả lời hai câu cuối.
3. Chạy lab của phần, tự viết hàm trong `exercises.py` và chạy checker ([START_HERE.md](START_HERE.md) có một buổi mẫu đi từng bước).

[Chuẩn bị môi trường](00-setup/README.md) dùng venv riêng của chặng. Từ thư mục chặng, sau khi cài:

```bash
python 00-setup/check_environment.py
python 01-tools-and-workflows/example.py
python check_exercises.py --module 01
```

`NotImplementedError` ở bài tự làm ban đầu là bình thường. Làm đủ các TODO rồi chạy `python check_exercises.py --all`. [Bài luyện](WORKBOOK.md), [đáp án](WORKBOOK_ANSWERS.md) và [tiến độ tự đánh dấu](PROGRESS.md) giúp học từng phần; checker không chấm thay khả năng giải thích.

## Ba chế độ cần phân biệt

| Chế độ | Ai chọn bước? | Có gọi LLM? | Dùng để học gì? |
| --- | --- | --- | --- |
| Workflow báo cáo | Graph trong code | Không | State, dữ liệu đúng, review, lưu và phục hồi |
| Scripted tool demo | Planner viết sẵn | Không | Cơ chế proposal → kiểm → tool result → vòng tiếp |
| Ollama tool demo, tùy chọn | Model bạn cấu hình | Có | Quan sát model chọn tool trong cùng giới hạn |

```bash
python project/demo.py
python -m report_flow.agent_demo
python -m pytest project/tests -q
```

Demo đầu tự duyệt **fixture giả lập** để minh họa toàn luồng; khi tự học project, dùng CLI để dừng ở bản nháp và tự kiểm trước review. Kết quả lưu cục bộ, không gửi email hay đăng ra dịch vụ ngoài. Adapter Ollama đã có kiểm tra giao thức bằng mock; chưa đo chất lượng với model thật trên máy này.

## Nhìn luồng trước khi đọc code

```mermaid
flowchart TD
    A["Snapshot CSV"] --> B["Validate và tính bằng Python"]
    B --> C["Tạo bản nháp và hash"]
    C --> D{"Review đúng hash/version?"}
    D -->|Duyệt| E["Lưu publication và completed cùng transaction"]
    D -->|Từ chối| F["rejected"]
    B -->|Lỗi tạm thời hết retry| G["blocked"]
    G -->|Xử lý nguyên nhân và resume| B
    B -->|Dữ liệu sai| H["failed"]
```

Đây là kiến trúc cho **bài toán báo cáo có luồng rõ**. Chat, tìm kiếm, xử lý nền và tác vụ agent có thể tổ chức khác. Project minh họa nguyên tắc cần kiểm soát, không áp một sơ đồ cho mọi dự án AI.

Đọc [hướng dẫn project](project/README.md) để xem kiến trúc các lớp, các trạng thái, API và cách thử lỗi. Tra thuật ngữ tại [GLOSSARY.md](GLOSSARY.md), dữ liệu tại [data/README.md](data/README.md), phạm vi đã chạy tại [ENVIRONMENT.md](ENVIRONMENT.md) và tài liệu gốc tại [SOURCES.md](SOURCES.md).

Mốc hoàn thành: bạn tự giải thích được vì sao tổng là 91.45 USD, vì sao model không tự công bố, vì sao retry có thể tạo trùng ở hệ thống ngoài và vì sao checkpoint chưa đủ để bảo đảm mọi tác dụng chỉ xảy ra một lần.
