# Học phân tích CSV từ dữ liệu tới báo cáo

Học theo bốn buổi 45–90 phút. Mỗi buổi bắt đầu bằng một ví dụ trên UI, sau đó mới đọc code. Mục tiêu là tự giải thích được con số xuất hiện từ những dòng nào, theo quy tắc nào và phần AI có quyền làm gì.

## Buổi 1 — CSV chứa chữ, chưa có ý nghĩa nghiệp vụ sẵn

CSV là các bản ghi với nhiều ô văn bản. Đuôi `.csv` không bảo đảm file đúng cấu trúc, đúng dấu phân cách hoặc dùng UTF-8. Dấu phẩy trong một giá trị phải được đặt trong ngoặc kép; một ô có thể chứa xuống dòng. Vì vậy không đọc bằng cách `split(',')` hoặc coi một dòng vật lý luôn là một bản ghi.

Ví dụ:

```csv
order_id,channel,amount
O001,Website,0.1
O002,"Cửa hàng, chi nhánh A",0.2
```

`encoding/csv` hiểu cặp ngoặc kép và giữ thứ tự ô. `record` là thứ tự dòng dữ liệu 1-based; `line` là dòng vật lý bắt đầu bản ghi trong file. Header không nằm trong số dòng dữ liệu. File có ô nhiều dòng làm hai số này khác nhau.

**Schema** là quy ước các cột và kiểu/ý nghĩa mong đợi. Repo lập hồ sơ từng cột: bao nhiêu ô trống, ô đúng dạng số, ô khác dạng số, giá trị khác nhau. Đây mới là kiểm hình thức. `order_id` có chữ số không có nghĩa nên cộng lại; `amount` đều là số cũng chưa nói đó là VND, USD hay đã gồm thuế.

| Giá trị | Cách repo hiểu | Vì sao |
| --- | --- | --- |
| `1200.5` | Số hợp lệ | Quy ước dấu chấm thập phân rõ |
| `1,200` | Không hợp lệ cho phép tính số | Có thể là 1,2 hoặc 1200 tùy nguồn |
| Ô trống | Thiếu dữ liệu | Không biết giá trị, khác số 0 |
| `0` | Số 0 có dữ liệu | Được tính bình thường |
| `NaN`, `1e3`, `100đ` | Không theo grammar của repo | Chưa hỗ trợ chuẩn hóa/đơn vị/số mũ |
| `2026-11-01` | Văn bản | Chưa có parser ngày hoặc timezone |

**Thực hành:** mở mẫu có ô lỗi. Cột `amount` có 5 số hợp lệ, 1 ô trống, 2 ô khác số. Cột `channel` có ô trống nhưng không cần sửa nó thành một tên tự đoán. Bấm xem ô gốc. Đủ để đi tiếp khi bạn phân biệt được thiếu dữ liệu với số 0 và lỗi cấu trúc CSV với ô sai kiểu.

## Buổi 2 — Filter, group và aggregate

Ba thao tác thường dùng:

| Thao tác | Câu hỏi | Ví dụ |
| --- | --- | --- |
| Filter | Lấy những dòng nào? | `status = completed` |
| Group | Chia theo đặc điểm nào? | Mỗi `category` là một nhóm |
| Aggregate | Tính gì trong từng nhóm? | Tổng `amount`, trung bình hoặc đếm dòng |

Luồng là **chọn dòng khớp lọc → kiểm giá trị số → áp dụng chính sách ô lỗi → gom nhóm → tính**. Không cộng trước rồi mới lọc. Tối đa 3 điều kiện kết hợp AND: một dòng phải thỏa tất cả. `eq` so văn bản phân biệt hoa; `contains` không phân biệt hoa. Hai phía được trim khoảng trắng, ô gốc vẫn hiển thị để đối chiếu.

Với lọc số ≥/≤, repo yêu cầu toàn cột lọc hợp lệ. Quy tắc này thận trọng và có thể từ chối cả query dù một filter văn bản khác sẽ loại các dòng xấu; đổi thứ tự filter không được thay đổi việc phát hiện lỗi. Muốn xử lý rộng hơn cần thiết kế chính sách lọc lỗi riêng, không âm thầm bỏ chúng.

Mẫu doanh số có 24 dòng, trong đó có pending, cancelled và refunded. Tổng toàn bảng là **3.730.000**; gọi nó “doanh thu hoàn tất” khi chưa lọc là sai ý nghĩa. Lọc `completed` còn 21 dòng và tổng **3.495.000**. Số chính xác vẫn có thể bị sử dụng sai nếu chọn phạm vi sai.

**COUNT trong repo là đếm dòng.** Nó bao gồm dòng có ô giá trị trống, không tương đương SQL `COUNT(column)` và chưa kiểm các dòng có trùng `order_id` hay không.

**Thực hành:** tính tổng `amount` theo `category`, rồi lọc `completed`. Bấm nhóm Khóa học để xem các dòng; quan sát dòng pending biến mất sau lọc. Đổi sang đếm dòng rồi giải thích vì sao chọn cột giá trị không còn cần thiết.

Đủ để đi tiếp khi bạn tính tay được một nhóm và biết bộ lọc thay đổi ý nghĩa báo cáo thế nào.

## Buổi 3 — Số chính xác và dữ liệu bị loại

Trong biểu diễn nhị phân thông thường, nhiều số thập phân không có dạng hữu hạn. Repo dùng số hữu tỷ `big.Rat` để giữ tử/mẫu chính xác trong phạm vi grammar đầu vào:

```text
0.1 = 1/10
0.2 = 1/5
0.1 + 0.2 = 3/10
```

JSON trả cả `exact` và `display`. Ví dụ trung bình của `0, 0, 1` là `exact: "1/3"`, `display: "0.333333"`, `rounded: true`. Số hiển thị làm tròn tối đa 6 chữ số; phép tính tiếp theo dùng số hữu tỷ, không lấy số đã làm tròn để cộng tiếp. Vue định dạng số bằng chuỗi để không làm mất chữ số lớn qua JavaScript Number. Biểu đồ dùng Number cho minh họa độ dài, không dùng lại để tính báo cáo.

Trung bình toàn bộ cần tính trên tất cả dòng được dùng. Nếu nhóm A có `0.1, 0.2`, nhóm B có `0.9`, trung bình tổng thể là `1.2/3 = 0.4`. Lấy trung bình hai trung bình nhóm `(0.15+0.9)/2=0.525` sẽ sai vì kích thước nhóm khác nhau.

Khi chọn cột số, có hai chính sách:

| Chính sách | Kết quả |
| --- | --- |
| Dừng | Không lưu snapshot nếu dòng khớp lọc có ô thiếu/sai số |
| Loại có ghi nhận | Không đưa dòng đó vào phép tính; lưu lý do và cho mở các dòng bị loại |

Luôn đối soát:

`dòng nguồn = dòng ngoài bộ lọc + dòng thiếu giá trị + dòng sai số + dòng được dùng`.

Đây là phân loại theo cột giá trị của query, không phải đếm mọi ô trống trong toàn bảng. Một dòng có cả ô nhóm trống và amount hợp lệ vẫn có thể được dùng, nằm trong nhóm trống.

**Thực hành:** mẫu lỗi tính tổng với chế độ dừng, đọc thông báo; chuyển sang loại và kiểm `8 = 0 + 1 + 2 + 5`, tổng 150,15. Thêm `channel=Website` và `category=Sách`: `8 = 6 + 0 + 0 + 2`, tổng 0,3. Đủ để đi tiếp khi bạn giải thích được vì sao chỉ thay chính sách ô lỗi đã đổi phạm vi kết quả.

## Buổi 4 — Báo cáo có nguồn và phần AI

Một **snapshot** lưu hash CSV, cấu hình query, phiên bản engine, kết quả và số thứ tự dòng đóng góp. CSV đã nhập không sửa tại chỗ. Chạy lại cùng cấu hình mở snapshot đã có; thay bộ lọc tạo snapshot khác. UI luôn lấy nhãn/phép tính từ snapshot, không lấy cấu hình đang sửa để gắn lên kết quả cũ.

Go dựng các fact như “Dùng 24/24 dòng” hoặc “Nhóm Khóa học có tổng 2390000 từ 6 dòng”. Mỗi fact có ID. Nhận xét lưu những ID đã chọn; câu hiển thị được lấy lại từ fact của đúng snapshot.

Baseline chọn vài fact đầu theo quy tắc xác định. Adapter Ollama nhận danh sách fact, trả JSON chỉ gồm `selected_fact_ids`. Validator từ chối ID bịa, ID trùng, trường dư và JSON chưa hoàn chỉnh. Đây là cách giới hạn vai trò AI bằng contract dữ liệu thay vì chỉ viết prompt “hãy tính đúng”.

Không để AI tạo số mới giúp ngăn một nhóm lỗi, nhưng không tự chứng minh báo cáo hữu ích. Model có thể chọn ý ít quan trọng; Go vẫn có thể có bug; source có thể sai nghiệp vụ hoặc không đầy đủ. Cần kiểm riêng từng lớp: parser, phép tính, provenance, lựa chọn fact và khả năng người dùng hiểu giới hạn.

Eino/LangGraph là công cụ điều phối khi có nhiều bước/tool và nhánh phức tạp. Một pipeline rõ input/output như bản này chưa cần framework agent. Khi bổ sung hỏi tự do, model có thể đề xuất query có schema; Go vẫn phải kiểm cột/phép tính/quyền trước khi chạy. Không `eval` code hoặc SQL tùy ý từ model.

**Thực hành cuối:** tạo hai snapshot khác phạm vi, tạo nhận xét, mở dòng nguồn của từng câu rồi xuất JSON. Tìm `dataset_hash`, `query`, `exact`, `records`, `selected_fact_ids`. Mở lại snapshot cũ để chứng minh nó không đổi theo form mới. Viết 3 câu giải thích: Go làm gì, AI được làm gì và ai quyết định con số có đúng ý nghĩa nghiệp vụ hay không.

## Khi nào đủ để áp dụng?

Với bài học: tự tính lại được một nhóm, giải thích trường hợp thiếu/sai và lần theo một fact tới source là đạt nền tảng. Với dữ liệu thật: cần schema nghiệp vụ, đơn vị, quy tắc trạng thái, cách xử lý trùng/bản ghi sửa, đối soát tổng, tập test đại diện và người chịu trách nhiệm xác nhận. Đọc [đánh giá hiện có](EVALUATION.md) trước khi suy rộng từ hai CSV mẫu.
