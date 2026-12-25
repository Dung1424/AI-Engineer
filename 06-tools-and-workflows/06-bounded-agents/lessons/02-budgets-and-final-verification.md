# Bài 06.02 — Budget và xác minh mục tiêu cuối

## 1. Tại sao mọi Agent Loop BẮT BUỘC phải có trần Budget đa chiều?

Nếu chỉ viết `while not done:`, một model bối rối có thể lặp đi lặp lại việc gọi cùng một tool hàng trăm lần, đốt sạch hóa đơn API hoặc treo hệ thống mãi mãi.

Một **Bounded Agent** luôn khóa cùng lúc ít nhất 3 trần ngân sách:
- **`max_turns`:** tối đa bao nhiêu lượt gọi LLM.
- **`max_tool_calls`:** tối đa bao nhiêu lần thực thi tool (**chú ý:** một turn LLM hoàn toàn **có thể đề xuất nhiều tool calls cùng lúc** — *parallel tool calling*, ví dụ gọi đồng thời `read_policy` và `aggregate_sales` trong cùng 1 lượt → tổng số `tool_calls` có thể lớn hơn số `turns`!).
- **`deadline_s`:** tổng thời gian tối đa cho toàn bộ vòng chạy.

> **Bấm thử trực tiếp ở Phòng thí nghiệm Tool & Workflow bên trên:** chọn tab **Agent Budget Loop**, bấm nút **`1 Turn gọi 2 tools (chưa xong)`** để thấy 1 turn tiêu tốn 2 `tool_calls` và vòng lặp tự dừng an toàn ngay khi chạm ngân sách!

## 2. Xác minh mục tiêu cuối (Final Verification): `model_finished` ≠ Đủ Facts!

Khi model trả về câu trả lời cuối cùng mà không gọi thêm tool (`stop_reason = "model_finished"`), **điều đó KHÔNG hề chứng minh các facts bắt buộc đã đầy đủ hay chính xác!**
- Model có thể quên chưa gọi `validate_snapshot`, quên gọi `aggregate_sales`, hoặc chép sai số `91.45` trong đoạn tóm tắt.
- **Lớp Verification bằng code** chạy ngay sau khi vòng lặp kết thúc để kiểm tra:
  1. Đã chạy đủ các bước/tool bắt buộc chưa?
  2. Số liệu trong bản nháp có khớp 100% với `trusted_state.aggregate` (`91.45 USD`) không?
  3. Nếu thiếu bất kỳ điều kiện nào → báo lỗi rõ ràng (`verification_failed`), **không cho qua bước duyệt!**

## 3. Thực hành chạy thử bằng Python

Chạy đoạn mã sau để thấy một lượt gọi nhiều tool và bước kiểm chứng cuối độc lập sau khi `model_finished`:

```python
max_turns, max_tool_calls = 3, 4
turns_used, tools_used = 0, 0

# Giả lập Turn 1: model đề xuất 2 tool calls trong cùng 1 turn
turn1_calls = ["validate_snapshot", "aggregate_sales"]
turns_used += 1
tools_used += len(turn1_calls)
print(f"Sau Turn {turns_used}: đã dùng {tools_used}/{max_tool_calls} tool calls (1 turn có thể gọi nhiều tool!)")

# Giả lập model kết thúc sớm (model_finished) nhưng thiếu bước tạo draft!
executed_tools = set(turn1_calls)
required_tools = {"validate_snapshot", "aggregate_sales", "save_draft"}
missing = required_tools - executed_tools
print("model_finished nhưng thiếu bước bắt buộc:", sorted(missing))
print("Xác minh cuối ĐẠT không?", len(missing) == 0)
```

## 4. Tự kiểm tra

**06.02A.** Một turn có thể có nhiều tool calls không?

**06.02B.** model_finished có chứng minh facts đầy đủ không?

---

**Đáp án ngắn:**

- **06.02A:** **Có.** Một lượt phản hồi của LLM hoàn toàn có thể đề xuất nhiều lời gọi tool cùng lúc, vì vậy cần đặt trần riêng cho cả `max_turns` lẫn `max_tool_calls`.
- **06.02B:** **Không.** `model_finished` chỉ cho biết model đã ngừng gọi tool và trả text cuối; ứng dụng vẫn phải tự chạy bước xác minh (final verification) để kiểm tra đủ facts và khớp số liệu tin cậy.

[Mục lục phần](../README.md) · [Bài trước](../../06-bounded-agents/lessons/01-tool-calling-loop.md) · [Bài tiếp](../../06-bounded-agents/lessons/03-connect-a-real-planner.md)
