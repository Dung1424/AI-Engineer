# Bài 01.02 — Tool calling: model đề xuất, ứng dụng thực thi

## JSON không tự thực hiện thao tác

Model có thể trả name=aggregate_sales và arguments={group_by:region}. Đây là lời đề xuất gọi, chưa phải phép tính đã chạy. Executor tìm tên trong registry/allowlist, parse schema, kiểm trạng thái/quyền rồi mới gọi handler.

Handler trả facts, ứng dụng đưa tool result vào cuộc hội thoại để model dùng ở lượt sau. Nếu cần final answer, model có thể diễn đạt; code vẫn phải xác minh số liệu cần tin, không mặc định model đọc tool result là không thể sai.

## Một vòng cụ thể

User yêu cầu tổng doanh số→model đề xuất validate_sales→executor kiểm/gọi→tool trả dữ liệu hợp lệ→model đề xuất aggregate_sales→code tính tổng→model trả text. Workflow báo cáo cuối chặng dùng thứ tự cố định thay vì nhờ model tự chọn để so hai cách rõ ràng.

Nếu model đề xuất publish_report trong agent demo, tool đó không thuộc allowlist nên bị từ chối. Có một JSON trông hợp lệ không làm phát sinh quyền công bố.

## Áp dụng

Log riêng proposal, tool thực sự chạy, kết quả và quyết định dừng. Không ghi “AI đã gọi thành công” khi mới parse được một object có tên hàm.

## Theo một đề xuất cụ thể

```json
{"name":"aggregate_sales","arguments":{"group_by":"region"}}
```

JSON này chỉ là ý định. App tra registry, kiểm tool có được gọi ở bước này không, kiểm `group_by`, rồi cấp context chứa dữ liệu đã validate. Handler trả tổng nhóm; app kiểm output trước khi đưa kết quả về model. Nếu đang ở `created` chưa validate, app phải dừng, dù tên tool đúng.

| Thời điểm | Đã có gì? | Chưa thể kết luận gì? |
| --- | --- | --- |
| Model trả JSON | Tên và arguments đề xuất | Hàm chưa được gọi |
| App chấp nhận | Đủ schema/quyền/điều kiện | Chưa biết handler thành công |
| Handler trả kết quả hợp lệ | Facts do code tạo | Chưa có quyền công bố |

## Tự làm

**01.02A.** Model trả JSON tool call có nghĩa handler đã chạy chưa?

**01.02B.** Tool result và final model text có phải cùng một mức bằng chứng không?

[Lời giải theo mã 01.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được propose→validate→execute→result→model, không nhầm quyền.

[Mục lục phần](../README.md) · [Bài trước](../../01-tools-and-workflows/lessons/01-functions-as-tools.md) · [Bài tiếp](../../01-tools-and-workflows/lessons/03-workflow-versus-agent.md)
