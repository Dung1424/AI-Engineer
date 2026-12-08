# Chặng 2 — Toán từ nền tảng đến mức áp dụng AI

**Bắt đầu tại [01.01 Số, đơn vị và tỷ lệ](01-algebra-and-functions/lessons/01-numbers-and-ratios.md).** Đọc và tính tay trước; chỉ cần [môi trường Python](00-setup/README.md) khi muốn đối chiếu code. Nếu muốn kiểm tra mình đang vướng ở đâu, xem [Bắt đầu từ đâu](FOUNDATIONS.md).

Chặng này có **sáu phần, 34 bài nhỏ và 68 câu luyện có lời giải riêng**. Phần 01 ôn toán phổ thông đủ để đọc công thức; các phần sau xây công cụ toán cho AI. Loss được học ở phần 06 sau các nền tảng cần thiết.

## Thứ tự học và mốc đủ dùng

| Phần | Học gì | Khi nào có thể áp dụng |
| --- | --- | --- |
| [01 Đại số nền và hàm số](01-algebra-and-functions/README.md) | Số/tỷ lệ, biểu thức, phương trình, đồ thị, lũy thừa/log, tổng. | Đọc quy tắc, thay số, giải ngược và giải thích thay đổi đầu ra. |
| [02 Đại số tuyến tính](02-linear-algebra/README.md) | Vector, dot, norm, cosine, ma trận, hệ phương trình, biến đổi tuyến tính. | Tính/xếp hạng vector, đọc shape và dự đoán cả batch. |
| [03 Thống kê](03-statistics/README.md) | Trung tâm/phân bố, variance/std, mẫu/tổng thể, tương quan, chuẩn hóa. | Khảo sát dữ liệu và dùng thống kê train cho tiền xử lý. |
| [04 Xác suất](04-probability/README.md) | Biến cố, điều kiện, Bayes, độc lập, phân phối, kỳ vọng. | Chọn đúng nhóm khi đọc cảnh báo và diễn giải xác suất theo giả định. |
| [05 Đạo hàm và gradient](05-calculus/README.md) | Tốc độ thay đổi, quy tắc đạo hàm, chain rule, đạo hàm riêng, kiểm tra số. | Tính độ nhạy loss và kiểm chứng gradient trên model nhỏ. |
| [06 Tối ưu và nối với ML](06-optimization-and-ml/README.md) | Loss, bước cập nhật, vòng học, đánh giá, inference, bài tổng hợp. | Tự fit model tuyến tính bằng NumPy và giải thích kết quả. |

Thứ tự này là cách học đề xuất cho bạn, không phải mọi khóa đều bắt buộc cùng thứ tự. Đại số tuyến tính, thống kê/xác suất và giải tích có thể học xen kẽ sau khi chắc phần nền. Mốc tuần 5–10 trong lộ trình tổng chỉ là ước lượng cũ; dành thêm thời gian cho nền tảng nếu cần.

## Một buổi học chỉ cần một bài nhỏ

Mở một bài, đọc câu hỏi và ví dụ. Che kết quả, tự tính lại trên giấy. Làm hai câu cuối bài và viết một câu giải thích ý nghĩa. Sau khi so [đáp án](WORKBOOK_ANSWERS.md), đổi số để làm lại. Khi đã đạt mốc cuối bài thì sang bài tiếp theo.

Bạn chưa cần cài thư viện để học phần 01 trên giấy. `example.py` là phép tính đối chiếu, `case_study.py` là luồng ứng dụng đã viết sẵn. `exercises.py` có TODO để tự làm. Các tên code và file dùng tiếng Anh; giải thích dùng tiếng Việt.

```bash
python 01-algebra-and-functions/example.py
python check_exercises.py --module 01
```

Bài tự làm chưa viết sẽ báo CHƯA XONG. `--source solutions` kiểm tra code tham khảo, không đánh dấu bạn đã hiểu. Cuối chặng dùng `python check_exercises.py --all`. Bộ kiểm tra có tám nhóm code nằm trong sáu phần; các câu lý thuyết và tính tay phải tự giải thích riêng.

## Toán được dùng trong những luồng nào

Một bài toán có train nhận dữ liệu có nhãn, tạo dự đoán, tính loss, lấy gradient rồi cập nhật tham số. Khi dùng model đã fit cho đầu vào mới, tham số giữ nguyên; có thể dự đoán mà chưa có nhãn thật.

```mermaid
flowchart TD
    D["Dữ liệu có nhãn"] --> S["Chia dữ liệu; fit tiền xử lý trên train"]
    S --> P["Train: hàm số và ma trận tạo dự đoán"]
    P --> L["Loss so với giá trị thật"]
    L --> G["Gradient và cập nhật tham số"]
    G -->|Lặp trên train| P
    G -->|Kết thúc fit| V["Validation: chọn cấu hình"]
    V --> T["Chốt model rồi đánh giá test"]
    T --> M["Model và tiền xử lý đã chốt"]
    N["Đầu vào mới"] --> I["Inference: chạy quy tắc cố định"]
    M --> I
    I --> R["Dự đoán dùng trong ứng dụng"]
    R -->|Khi có nhãn thật| E["Đo lỗi và theo dõi"]
```

Tìm kiếm vector có thể chỉ tạo biểu diễn, tính điểm và xếp hạng mà không tự train trong dự án. Đọc cảnh báo xác suất có thể bắt đầu từ kết quả của một bộ phát hiện đã có. Không cần đưa mọi công cụ toán vào mọi chức năng.

## Dữ liệu và sản phẩm để tự kiểm chứng

`data/linear_samples.csv` có y=2x+1 cho bài tự viết vòng học cuối chặng. `data/meal_samples.csv` là dữ liệu suất ăn tự tạo, dùng các luồng ở phần 02,03,05,06. Một số ví dụ nhận hai đặc trưng, một số chỉ nhận số bàn; đó là các thí nghiệm khác nhau trên cùng tình huống, không phải nối thẳng mọi script với nhau.

Kết quả nhỏ đúng như ví dụ chưa chứng minh hệ thống tốt trên dữ liệu thực. Mục tiêu ở đây là hiểu phép tính và kiểm tra được code. Cách đánh giá ML đầy đủ tiếp tục ở chặng 3.

## Tài liệu dùng cùng chặng

[Bài luyện](WORKBOOK.md), [đáp án](WORKBOOK_ANSWERS.md), [ký hiệu](SYMBOLS.md), [tiến độ](PROGRESS.md) và [nguồn học tham khảo](SOURCES.md). Các [ghi chú đọc sâu](notes/README.md) giữ những phép suy ra dài. [Bảng chuyển đường dẫn](MIGRATION.md) giúp tìm code đã chuyển từ cấu trúc cũ.

## Học tới mức nào thì đi tiếp

Bạn đủ để bắt đầu áp dụng một công cụ khi tính được ví dụ nhỏ, giải thích ý nghĩa, viết được code và nêu được một điều kiện thất bại. Sau phần 01–03 có thể bắt đầu thử tìm kiếm vector và khảo sát dữ liệu, tiếp tục học xác suất để đọc kết quả. Với model học bằng gradient, cần thêm phần 05–06. Không phải đợi thông thạo toàn bộ toán mới được lập trình.

Eigen/SVD/PCA, khoảng tin cậy và A/B testing, Hessian và tối ưu nâng cao được mở theo bài toán. Chưa cần luyện chứng minh giới hạn hình thức hoặc tích phân kỹ thuật dài để hoàn thành các bài hiện tại.
