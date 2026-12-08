# Bài 02.01 — Schema đầu vào: kiểm kiểu và miền giá trị

## Hợp lệ không chỉ là JSON parse được

quantity="2" là chuỗi, quantity=2 là số nguyên. Pydantic strict giúp không âm thầm đổi kiểu ở những nơi hợp đồng yêu cầu rõ. group_by chỉ được region, không phải mọi chuỗi model tạo ra.

Extra keys bị từ chối. Một request thêm path=/etc/passwd không được tool tự hiểu như quyền đọc file. Thuộc tính không khai báo phải được xử lý theo giao ước, không truyền thẳng vào hàm hoặc eval.

## Ví dụ trong project

StartRequest có dataset_id từ catalog và request_key giới hạn định dạng. VersionRequest yêu cầu int không âm; boolean True không được dùng như version dù trong Python bool liên quan int. Review cần decision và hash đúng dạng.

Schema vẫn chưa kiểm tra “đang ở trạng thái được review” hoặc “hash thuộc bản nháp hiện tại”. Đó là kiểm tra nghiệp vụ trong engine. Đúng kiểu không đồng nghĩa đúng thời điểm.

## Áp dụng

Tạo test cho thiếu khóa, sai kiểu, ngoài miền và khóa thừa. Không sửa tất cả lỗi bằng ép kiểu cho qua; trước hết xác định ý nghĩa đầu vào mà người gọi cần cung cấp.

## Một schema đọc được từ đầu tới cuối

```python
from typing import Literal
from pydantic import BaseModel, ConfigDict

class AggregateArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')
    group_by: Literal['region'] = 'region'

args = AggregateArgs.model_validate({'group_by': 'region'})
print(args.model_dump())
```

`Literal` chỉ nhận giá trị đã liệt kê; `extra='forbid'` chặn trường lạ như `path`; strict tránh âm thầm ép kiểu. Thử thay `region` bằng `order_date`: validation phải báo lỗi, không tự đoán ý người gọi. Dù schema hợp lệ, handler vẫn cần dữ liệu đã validate trong context.

## Tự làm

**02.01A.** JSON đúng cú pháp có đủ để gọi tool không?

**02.01B.** Schema hợp lệ có thay kiểm trạng thái nghiệp vụ không?

[Lời giải theo mã 02.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Viết schema có giới hạn và phân biệt cấu trúc với nghiệp vụ.

[Mục lục phần](../README.md) · [Bài trước](../../01-tools-and-workflows/lessons/04-effects-and-trust.md) · [Bài tiếp](../../02-contracts-and-permissions/lessons/02-results-and-exact-numbers.md)
