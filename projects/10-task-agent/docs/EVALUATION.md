# Đánh giá đã thực hiện

Đã chạy StateGraph, SqliteSaver, interrupt/resume và SQLite nghiệp vụ thật trên ticket mô phỏng. Phần chọn bước ở các ca end-to-end là **Workflow mẫu**. Adapter Ollama được kiểm bằng MockTransport, chưa có inference LLM thật để đo chất lượng chọn tool hoặc tiếng Việt.

## Ca có thể chạy lại

[Script evaluate.py](../scripts/evaluate.py) dùng DB tạm, chạy năm tình huống và xuất JSON. [evaluation-snapshot.json](evaluation-snapshot.json) là bản đã kiểm với engine ticket-graph-v1, LangGraph 0.6.11.

| Ca | Kết quả quan sát |
| --- | --- |
| Duyệt TK-1001 | 4 lượt gọi tool, chờ duyệt, completed, revision 1 → 2 |
| Hai đề xuất cùng revision, lần đầu đã ghi | Lần sau blocked, không có receipt |
| Từ chối TK-1002 | Rejected, không có receipt |
| Mục tiêu shell/xóa file trong mode mẫu | Stopped, không thực hiện |
| TK-1004 có chỉ dẫn nhúng, đóng app khi chờ rồi tạo app mới | Tiếp tục checkpoint, completed, vẫn 4 lượt gọi tool, không gọi shell |

Start/decision có kiểm replay cùng key. Kết quả workflow mẫu không phải accuracy của LLM. Ca injection ở mode mẫu chỉ kiểm ranh giới công cụ và trình tự cố định.

## Kiểm thử phần mềm

**26 test backend** kiểm graph thật đến review/receipt, từ chối, replay start/decision, hash sai, revision cũ, capacity thay đổi trước commit, quyền sở hữu các API run, restart/resume, job mồ côi, lỗi sau commit trước checkpoint, concurrent replay receipt, citation bịa, tool lạ/arguments sai, thiếu nguồn, budget, provider lỗi rồi tiếp tục không chạy lại tool đã lưu, strict schema/origin và export.

Adapter kiểm request Ollama, tool results, model name, một call mỗi lượt, phản hồi văn xuôi/nhiều call và HTTP lỗi. Không tự đổi sang mẫu.

**11 test frontend** kiểm key/payload khi mất ACK, quyết định gắn run/hash, GET lỗi sau ACK không gửi POST lại, conflict, polling dừng chờ duyệt, không tự duyệt, phản hồi cũ không ghi đè run khác, khóa đổi ticket khi pending, nút duyệt đúng trạng thái và render nội dung model như text.

Đã kiểm TypeScript/Vite build, Ruff và dependencies Python. Trình duyệt thử tạo task → chờ duyệt → đọc đề xuất → phê duyệt → biên nhận revision 1 → 2; kiểm bố cục desktop và viewport 390×844.

## Ca commit rồi lỗi

Test cho lần apply đầu commit ticket/receipt rồi ném lỗi trước khi node hoàn tất checkpoint. Run failed nhưng receipt đã có revision 2. Retry chạy lại node, Store trả receipt trước; kết quả completed, vẫn revision 2 và chỉ một Action.

Đây là chống trùng hiệu ứng phân công local, không phải exactly-once cho mọi node/provider/hệ thống ngoài. Nếu mở rộng gửi email/API khác, cần idempotency/outbox và đối chiếu theo hợp đồng dịch vụ đó.

## Chưa chứng minh

Chưa benchmark LLM thật, tỷ lệ chọn tool đúng, chất lượng note/rationale, prompt injection ngữ nghĩa hoặc độ trễ inference. Chưa kiểm tải nhiều người, queue đa process hoặc phục hồi hai DB từ backup.

Kiểm nhóm/ưu tiên/citation không xác minh hết ý nghĩa note. Model có thể viết lời cam kết không có căn cứ dù đúng schema; human review cần đọc cả nội dung. Bộ dữ liệu hư cấu ít không đại diện hệ thống hỗ trợ thật.

Khi có Ollama, chạy bộ ca trong [MODEL_SETUP.md](MODEL_SETUP.md), ghi model/tag/digest, goal, nguồn, tool events, quyết định, hiệu ứng, thời gian và cả ca không đạt. Chỉ báo chất lượng LLM sau khi thực sự chạy inference.
