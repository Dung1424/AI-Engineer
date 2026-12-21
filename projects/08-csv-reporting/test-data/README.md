# Bộ file CSV kiểm thử Mây Reports (Repo 08)

Tải trực tiếp các file trong thư mục này lên **http://127.0.0.1:5182/** (bấm **Tải 1 hoặc nhiều CSV**) để kiểm thử đủ 4 tình huống thực tế:

| Kịch bản | File cần chọn cùng lúc | Kết quả kỳ vọng |
| --- | --- | --- |
| **1. Ghép 2 bảng liên kết (Left Join)** | `01-join-orders.csv` + `01-join-customers.csv` | Tự ghép theo `customer_id`, khớp **18/19 dòng (94,7%)** (báo rõ 1 mã `KH99` không có trong bảng khách), phát hiện 1 dòng trùng (`DH006`) & 1 đơn ngoại lai (`18.500.000`), tự ra báo cáo theo `category`, `date (tháng)`, `segment` |
| **2. Gộp nhiều kỳ cùng cột (Union)** | `02-union-thang-10.csv` + `02-union-thang-11.csv` | Tự khớp cột (dù tháng 11 đảo thứ tự cột), gộp thành **14 dòng** kèm cột `_source_file`, tự so sánh doanh thu `2026-10` vs `2026-11` |
| **3. 2 file độc lập + tự nhận diện dấu `;`** | `03-doc-lap-chi-phi.csv` + `03-doc-lap-nhan-su.csv` | Tự nhận diện file chi phí dùng dấu chấm phẩy `;`, phát hiện 2 file không liên quan nên tách thành **2 báo cáo riêng** ở cột trái và tự chạy cả 2 |
| **4. 1 file dữ liệu bẩn (thiếu / chữ / ngoại lai)** | `04-du-lieu-ban-can-loc.csv` | Tự bật chế độ loại ô lỗi có ghi nhận (**1 ô trống + 1 ô `N/A`**), báo rõ `8/10 dòng được dùng` và cảnh báo đơn ngoại lai `19.500.000` |
