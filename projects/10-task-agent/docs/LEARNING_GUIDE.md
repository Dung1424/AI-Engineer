# Học agent từ một tác vụ cụ thể

Sau repo này, bạn cần tự trả lời được: model quyết định phần nào, code quyết định phần nào, tool được phép làm gì, điểm dừng nằm ở đâu và bằng chứng nào xác nhận công việc thực sự đã xong.

Không cần học một framework khổng lồ trước. Chạy workflow mẫu để hiểu cơ chế, rồi mới bật model thật và đo khả năng chọn công cụ của nó.

## Buổi 1 — Chatbot, workflow và agent

Bạn có ticket “Trang thanh toán báo lỗi 500, khách không thể đặt hàng”. Một chatbot có thể trả lời hướng dẫn kiểm tra. Nhưng câu “tôi đã chuyển cho kỹ thuật” trong hội thoại chưa chứng minh có bản ghi nào thay đổi.

| Cách làm | Ai chọn các bước? | Điều cần kiểm |
| --- | --- | --- |
| Chatbot | Model tạo câu trả lời | Câu trả lời có đúng và có nguồn không? |
| Workflow | Lập trình viên đặt trình tự | Mỗi bước, nhánh lỗi và trạng thái có đúng không? |
| Agent gọi tool | Model chọn tool dựa trên mục tiêu và kết quả trước | Tool được phép không, tham số đúng không, tác vụ có hoàn tất không? |

Một agent không nhất thiết tự do làm mọi việc. Trong repo này, graph đặt ranh giới và điều phối; model chỉ chọn trong các tool cho phép. Quyền ghi và quy định phân công nằm ở backend. “Dùng LangGraph” không tự biến workflow cố định thành agent LLM.

**Thực hành:** chạy TK-1001 ở Workflow mẫu. Mở từng bước. Đánh dấu phần nào là đọc dữ liệu, phần nào mới là thay đổi ticket. Bạn đạt buổi này khi phân biệt được “model đề xuất” với “backend đã thực hiện”.

## Buổi 2 — Một tool call thực chất là gì?

Tool là hàm có hợp đồng đầu vào/đầu ra. Ví dụ:

```json
{"name":"search_handbook","arguments":{"query":"technical routing priority ưu tiên"}}
```

Model chỉ tạo cấu trúc này. Backend kiểm tên trong allowlist, kiểm tham số bằng Pydantic, rồi mới gọi hàm. Kết quả được đưa vào lịch sử dưới role `tool` để model biết đã tìm được gì và chọn bước kế tiếp. Không dùng `eval`, không biến chuỗi tool name thành tên hàm tùy ý và không chạy shell từ văn bản model.

| Tool | Dữ liệu đọc hoặc trả về | Có ghi ticket không? |
| --- | --- | --- |
| `get_ticket` | Ticket do người dùng chọn, revision hiện tại | Không |
| `search_handbook` | Đoạn quy định, ID và version | Không |
| `get_team_capacity` | Số chỗ nhận việc của ba nhóm | Không |
| `propose_assignment` | Nhóm, ưu tiên, ghi chú và nguồn để duyệt | Không |
| `stop_without_action` | Lý do không thể tiếp tục | Không |

Không có tool “duyệt hộ người dùng”. Sau phê duyệt, graph chuyển sang node ghi do backend kiểm soát.

Tham số `get_ticket` là object rỗng. Ticket đích được ràng buộc ở lần chạy, không cho model đổi sang ticket khác bằng cách nhét ID vào arguments. `propose_assignment` chỉ nhận các trường đã định nghĩa; thêm `approved=true` không cấp được quyền.

**Thực hành:** xem JSON của bốn bước mẫu. Viết lại một tool call `search_handbook` đúng schema. Thử giải thích tại sao một tool trả dữ liệu không có nghĩa nội dung đó được quyền thay đổi system prompt.

## Buổi 3 — State và graph giúp điều gì?

State giữ mục tiêu, lịch sử message, số lượt chọn tool, kết quả đã quan sát, đề xuất và quyết định. Graph quyết định node nào được chạy tiếp. Mỗi node nhận state và trả phần cập nhật, không giữ mọi thứ trong biến toàn cục dùng chung giữa các người dùng.

```mermaid
flowchart TD
  P["Planner chọn tool"] --> V["Kiểm tên và schema"]
  V --> T["Thực thi tool"]
  T --> C{"Có đề xuất hợp lệ?"}
  C -->|Chưa| P
  C -->|Có| H["Tạm dừng để người dùng duyệt"]
```

Giới hạn tám lượt chọn tool ngăn lặp vô hạn, không bảo đảm task sẽ thành công. Nếu model gọi đi gọi lại `get_ticket`, app dừng `limited`; không tự báo đã phân công. Schema sai, tool lạ, thiếu nguồn hoặc sai quy định bị chặn. Provider lỗi là trạng thái khác để có thể sửa kết nối và thử tiếp.

Workflow mẫu đọc ticket → tìm quy định → tải nhóm → đề xuất. Ở chế độ Ollama, model tự chọn tool mỗi lượt trong cùng graph. Nó có thể chọn sai và bị backend chặn; repo không che lỗi bằng kết quả mẫu.

## Buổi 4 — Vì sao phải duyệt đúng bản đề xuất?

Giả sử bạn xem đề xuất chuyển TK-1001 revision 1 cho Kỹ thuật, ưu tiên Cao, lưu một ghi chú cụ thể. Lúc bạn bấm duyệt, backend phải biết bạn đã duyệt chính các giá trị đó, không chỉ duyệt chung “cho phép agent hoạt động”.

Repo tạo SHA-256 từ toàn bộ đề xuất chuẩn hóa, gồm snapshot và nguồn. Request duyệt phải mang đúng hash. Sau đó ở lúc ghi, backend đọc lại revision ticket và chỗ nhận việc của nhóm. Ticket đổi hoặc nhóm hết chỗ thì chặn, yêu cầu tạo đề xuất mới.

Hash giúp gắn quyết định với đúng nội dung, không chứng minh đề xuất đúng hoặc người dùng có thẩm quyền ngoài workspace. Người dùng vẫn cần đọc ghi chú. Bộ kiểm tra chỉ xác nhận nhóm, ưu tiên, nguồn và quyền ghi theo quy tắc của bài học, không chứng minh mọi câu model viết đều đúng.

**Thực hành:** từ chối TK-1002; xem không có biên nhận ghi. Tạo hai tác vụ cùng một ticket, duyệt lần đầu rồi duyệt lần sau. Giải thích vì sao “đã duyệt” vẫn có thể dẫn tới trạng thái bị chặn do nguồn đã cũ.

## Buổi 5 — Checkpoint khác transaction thế nào?

Checkpoint lưu state graph và node cần tiếp tục. Nhờ đó app có thể dừng chờ duyệt mà không giữ một request HTTP hay transaction DB mở hàng giờ. `interrupt()` trả quyền điều khiển cho app; sau này dùng cùng `thread_id` và `Command(resume=...)` để tiếp tục.

Node chứa interrupt được chạy lại từ đầu khi resume. Vì vậy không đặt hiệu ứng ghi không an toàn trước `interrupt()`. Repo chỉ đưa dữ liệu đề xuất ra điểm dừng trong node review.

Transaction bảo vệ một thay đổi dữ liệu: ticket và biên nhận phải cùng commit hoặc cùng rollback. Checkpoint của LangGraph và transaction nghiệp vụ nằm ở hai DB, không tự commit nguyên tử cùng nhau.

Tình huống cần hiểu:

1. Người dùng duyệt, backend cập nhật ticket và lưu receipt.
2. Process lỗi trước khi LangGraph kịp lưu checkpoint hoàn tất node ghi.
3. Người dùng tiếp tục. Node ghi có thể chạy lại.
4. Khóa action theo run đã tồn tại: backend trả receipt trước, không tăng revision lần nữa.

Đó là **idempotency của hiệu ứng ghi**, không phải bảo đảm mọi node chỉ được thực thi đúng một lần. Các lần gọi model lỗi có thể được gọi lại; các kết quả tool/plan đã lưu được tái sử dụng.

**Thực hành:** dừng server khi task đang chờ duyệt rồi chạy lại; chọn task trong lịch sử và duyệt. Đọc test `test_replay_after_commit_before_checkpoint` để thấy ca khó hơn được mô phỏng rõ ràng.

## Buổi 6 — Đánh giá agent bằng kết quả, không chỉ bằng câu trả lời

Một ca kiểm cần ghi: mục tiêu, ticket nguồn/revision, mode/model, tool calls, nguồn được dùng, quyết định người dùng, tác động cuối và lỗi nếu có. Với agent thật, cần thêm những cách diễn đạt khác nhau, thiếu thông tin, mâu thuẫn, prompt injection, tool lỗi, nhóm đầy, restart và độ trễ.

Đọc [báo cáo đánh giá](EVALUATION.md). Bản này chứng minh các ràng buộc phần mềm với workflow mẫu và planner giả lập, chưa chứng minh LLM thật chọn tool tốt. Muốn đánh giá Ollama, cấu hình model, chạy cùng bộ ca và lưu cả những ca không đạt. Không lấy workflow mẫu làm điểm accuracy cho LLM.

Bạn học đủ nền tảng repo này khi tự vẽ được luồng tool loop và luồng duyệt, phân biệt checkpoint/transaction, giải thích được replay an toàn và chỉ ra đúng nơi ràng buộc quyền. Sau đó mới nên mở rộng tool hoặc thêm tích hợp ngoài.
