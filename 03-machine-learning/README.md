# Chặng 3 — Machine Learning từ bài toán tới một hệ thống dự đoán

**Bắt đầu ở [01.01 Machine Learning học điều gì?](01-foundations/lessons/01-what-learning-means.md).** Chưa cần cài môi trường ngay — bạn có thể kéo thử trực tiếp **Phòng thí nghiệm ML tương tác** và bấm **Chạy thử** từng đoạn code Python ngay trong bài học. Nếu chuẩn bị chạy cục bộ bằng Python, làm theo [00-setup](00-setup/README.md); nếu còn vướng nền, xem [kiểm tra đầu vào](START_HERE.md).

Chặng có **8 phần, 41 bài nhỏ và 82 câu luyện có đáp án riêng**, **Phòng thí nghiệm ML 6 chế độ tương tác**, tám lab thực hành và một project hoàn chỉnh có lệnh train, báo cáo kiểm chứng, pipeline lưu/nạp và FastAPI phục vụ dự đoán. Mục tiêu là tự xây được một quy trình ML kiểm chứng được từ đầu tới cuối — không học thuộc danh sách thuật toán rời rạc.

## Phòng thí nghiệm ML tương tác ngay trong App học

Khi mở bất kỳ bài học nào của Chặng 3 trên App học, thanh **Phòng thí nghiệm ML** đi kèm 6 mô phỏng trực quan giúp bạn "sờ thấy" bản chất bài học trước khi viết code:

1. **Split & Leakage:** so sánh trực tiếp chuẩn hóa đúng trong `Pipeline` vs rò rỉ dữ liệu ngoài fold.
2. **Hồi quy & Residual:** kéo hệ số, bật outlier và điều chỉnh Ridge $\alpha$ để thấy đường khớp bớt dao động và trọng số co lại.
3. **Ngưỡng & 4 ô CM:** kéo ngưỡng quyết định từ `0.05` tới `0.95` để xem Precision, Recall, F1 và 4 ô TP/FP/FN/TN biến đổi tức thì.
4. **Underfit / Overfit:** tăng dần độ phức tạp mô hình để quan sát khoảng cách Train vs Validation.
5. **K-Fold CV:** hình dung cách từng fold xoay vòng chấm điểm mà không chạm tập Test.
6. **K-Means & Bất thường:** đổi số cụm $k$ và ngưỡng cô lập để quan sát tâm cụm cùng các điểm dị biệt.

## Bản đồ học

| Phần | Học gì | Sản phẩm tự làm được |
| --- | --- | --- |
| [01 Nền tảng](01-foundations/README.md) | Bài toán, mẫu/nhãn, fit/predict, tham số và model đầu tiên. | Mô tả đúng việc cần dự đoán và đọc từng dòng một lần fit. |
| [02 Dữ liệu](02-data-and-splitting/README.md) | Giao ước, kiểm tra, thiếu/nhóm, split và leakage. | Xây dữ liệu đầu vào phù hợp, biết thông tin nào được phép dùng. |
| [03 Hồi quy](03-regression/README.md) | Baseline, tuyến tính, nhiều cột, regularization, metric. | So dự báo số với baseline và giải thích residual. |
| [04 Phân loại](04-classification/README.md) | Logistic, bốn ô kết quả, lớp hiếm, ngưỡng, xác suất. | Chọn metric và tách score với hành động. |
| [05 Họ model](05-model-families/README.md) | Cây, forest, boosting, KNN, SVM, Naive Bayes. | Biết nguyên lý, điều kiện dùng và cấu hình phải chọn. |
| [06 Chọn và kiểm chứng](06-validation-and-tuning/README.md) | Overfit, CV, search, feature và phân tích lỗi. | Chọn model bằng dữ liệu phát triển, giữ test cho phương án đã chốt. |
| [07 Không giám sát](07-unsupervised-learning/README.md) | KMeans, DBSCAN, PCA và bất thường. | Đọc nhóm/biểu diễn/score mà không gán nhãn nghiệp vụ tùy tiện. |
| [08 Project và API](08-project-and-api/README.md) | CSV, pipeline, báo cáo, artifact, HTTP và test. | Tự train rồi phục vụ một model và kiểm tra tính nhất quán. |

Đường chính là 01–04, cây/forest trong 05, quy trình ở 06 rồi project 08. Có thể quay lại 07 và các họ model còn lại sau lần project đầu. Không cần chứng minh mọi thuật toán hoặc học hết mạng nơ ron để hoàn thành chặng này. Tuần 11–16 của lịch tổng là tham khảo; thời gian thực tế phụ thuộc nền và việc tự luyện.

## Mỗi buổi học làm gì

1. Kéo thử mô phỏng liên quan trên **Phòng thí nghiệm ML** để nắm trực giác bằng mắt.
2. Đọc bài học ngắn, tự tính ví dụ số nhỏ và bấm **Chạy thử** khối code Python ngay trong bài.
3. Làm hai câu tự kiểm tra cuối bài và giải thích lại bằng lời của chính mình.
4. Chạy lab cục bộ tương ứng để đối chiếu và làm `exercises.py` (chỉ mở `solutions.py` sau khi đã tự thử):

```bash
python 01-foundations/example.py
python check_exercises.py --module 01
```

Ban đầu checker báo CHƯA XONG là bình thường. `--source solutions` kiểm tra đáp án, không tự đánh dấu bạn đã hiểu. Cuối chặng chạy `python check_exercises.py --all` và các test project theo hướng dẫn.

## Hai bài toán xuyên suốt & Cầu nối tới 12 Repo AI

- [meals.csv](data/meals.csv) có 240 ca giả lập: dự báo số suất từ số bàn và đơn giao biết trước ca. Dùng để học hồi quy và residual.
- [tickets.csv](data/tickets.csv) có 960 ticket giả lập, cả số và nhóm, có giá trị thiếu: dự báo cần theo dõi từ thông tin đã có lúc tạo ticket.
- **Kết nối thực chiến:** Mọi bài học đều chỉ rõ khái niệm đang dùng nằm ở đâu trong 12 Repo AI của kho này — từ tách ngưỡng phân loại ảnh (Repo 04), tìm kiếm ngữ nghĩa & nén chiều embedding (Repo 02/05), phát hiện bất thường log & theo dõi trôi dữ liệu (Repo 08/09) cho tới kiểm chứng lát cắt & đóng gói artifact ONNX (Repo 12).

Cả hai tập dữ liệu do `build_datasets.py` tự tạo, không có dữ liệu khách hàng thật. Nhãn ticket có ngẫu nhiên nên không kỳ vọng khớp hoàn hảo. [Data dictionary](data/README.md) ghi đơn vị, thời điểm và giới hạn. Không cần tải dataset qua mạng hoặc có API key để chạy các bài.

Các bài có hình minh họa từ đúng bộ số đang giải: đường hồi quy/sai số, đổi threshold và chiếu PCA. Có thể tạo lại bằng `python build_visuals.py`; các hình này không được dùng thay báo cáo đánh giá model.

## Luồng cần hiểu cuối chặng

```mermaid
flowchart TD
    A["Định nghĩa mục tiêu và thời điểm dự đoán"] --> B["Kiểm tra dữ liệu; chia train, validation, test"]
    B --> C["Train: CV toàn pipeline và so baseline/model"]
    C --> D["Chọn model bằng CV train"]
    D --> E["Validation: chọn ngưỡng theo tiêu chí"]
    E --> F["Chốt model/ngưỡng rồi đánh giá test"]
    F --> G["Báo cáo lỗi và lưu bundle có phiên bản"]
    G --> H["API nạp pipeline một lần"]
    N["JSON đầu vào mới"] --> V["Schema kiểm tra"]
    V -->|Hợp lệ| H
    V -->|Sai giao ước| R["Trả lỗi đầu vào"]
    H --> P["Transform, dự đoán, áp ngưỡng"]
    P --> O["Trả kết quả và phiên bản; không fit lại"]
```

Pipeline giúp đặt các bước học thống kê trong train/fold, nhưng không tự phát hiện cột chứa tương lai hoặc cách chia sai nhóm. Chọn đúng dữ liệu và đánh giá là phần công việc của người xây hệ thống.

## Project chạy thế nào

Sau khi cài môi trường, từ thư mục chặng:

```bash
ticket-ml-train
python -m pytest project/tests -q
python -m uvicorn ticket_ml.api:app --host 127.0.0.1 --port 8001
```

Chỉ lệnh cuối mở dịch vụ, dừng bằng Ctrl+C. [Project README](project/README.md) giải thích các lớp, request mẫu và file kết quả. Đây là API cục bộ để học, chưa thay thế công việc triển khai/vận hành ở chặng 7.

## Khi nào đủ để sang chặng tiếp

Bạn viết được hợp đồng bài toán; có baseline và split phù hợp; dùng pipeline; chọn model/ngưỡng đúng dữ liệu; đọc metric và lỗi; lưu/nạp bundle; kiểm tra API khớp dự đoán offline. Bạn còn cần giải thích một thất bại và điều kiện khiến cách làm không còn phù hợp.

Không phải mọi nhánh ML đã được đào sâu: chuỗi thời gian nâng cao, recommendation, causal inference, RL và toán nghiên cứu có phần riêng khi cần. Chặng hiện tại hoàn chỉnh ở mức quy trình supervised bảng có kiểm chứng, cùng nền để đọc các công cụ phổ biến.

[Bài luyện](WORKBOOK.md) · [Đáp án](WORKBOOK_ANSWERS.md) · [Ký hiệu và từ vựng](GLOSSARY.md) · [Tiến độ](PROGRESS.md) · [Nguồn chính thức](SOURCES.md) · [Môi trường đối chiếu](ENVIRONMENT.md)
