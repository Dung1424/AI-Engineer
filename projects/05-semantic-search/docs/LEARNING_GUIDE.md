# Hiểu tìm kiếm bằng embedding từ đầu

## 1. Bài toán chúng ta đang giải

Bạn có ghi chú: “Khách được gửi yêu cầu trả hàng trong vòng 7 ngày”. Người dùng lại hỏi: “Mua rồi không thích có gửi lại được không?”. Tìm đúng từng chữ có thể bỏ sót vì hai câu diễn đạt khác nhau.

Model embedding biến nội dung thành một dãy số gọi là **vector**, được học sao cho các nội dung liên quan có xu hướng gần nhau. Repo dùng model đã được huấn luyện sẵn; thao tác **Tạo chỉ mục** không cập nhật trọng số hay huấn luyện lại model.

## 2. Phân biệt các thành phần trước khi đọc code

| Khái niệm | Trong repo |
| --- | --- |
| Dữ liệu gốc | Ghi chú bạn dán hoặc ảnh bạn thêm |
| Chunk / đoạn | Một phần văn bản vừa cửa sổ token của model |
| Token | Đơn vị tokenizer xử lý; không đồng nghĩa một từ hay một ký tự |
| Encoder | Model tạo vector từ nội dung |
| Embedding | Vector đầu ra: văn bản 384 số, ảnh 512 số |
| Chỉ mục | Tập vector lưu với nguồn, revision và fingerprint model |
| Query | Câu tìm hoặc vector của ảnh nguồn |
| Retrieval | So sánh query với chỉ mục, xếp hạng và trả nguồn |

SQLite giữ cả dữ liệu gốc và vector. Bạn nhìn thấy tên, ảnh, đoạn văn; thuật toán xếp hạng dùng vector. Vì vậy xóa dữ liệu cần xóa luôn các vector liên quan.

## 3. Tại sao lại cần hai model?

**MiniLM đa ngôn ngữ** mã hóa câu/đoạn văn. Câu hỏi tiếng Việt và đoạn tiếng Việt đi qua cùng model, thành vector 384 chiều. Model này được chọn làm baseline dễ chạy local; độ liên quan vẫn phải đo trên truy vấn thật.

**CLIP** có nhánh mã hóa ảnh và nhánh mã hóa văn bản được học chung. Một ảnh hoa và mô tả tiếng Anh “a pink flower” cùng vào không gian 512 chiều. Vì hai nhánh được căn chỉnh khi huấn luyện, ta mới so được mô tả với ảnh. Nhánh ảnh cũng dùng để so hai ảnh với nhau.

Hai vector cùng có 512 số chưa chắc so được; còn phải cùng không gian đã được căn chỉnh. Vector MiniLM không thể đem so với vector CLIP. Đổi model hoặc cách preprocessing phải đổi fingerprint rồi tạo lại chỉ mục.

## 4. Cosine tính điều gì?

Ví dụ dưới đây chỉ có **3 chiều để minh họa**, không phải embedding thật của model:

```python
query = [1, 1, 0]
return_policy = [2, 2, 0]
garden_note = [0, 0, 1]
```

Hai vector đầu cùng hướng dù dài khác nhau. Vector cuối theo hướng khác.

$$\mathrm{cosine}(q,d)=\frac{q\cdot d}{\|q\|\|d\|}$$

Nếu chia mỗi vector cho độ dài L2 của nó, độ dài trở thành 1; cosine bằng tích vô hướng của hai vector đã chuẩn hóa. Ví dụ trên cho điểm 1 với chính sách trả hàng và 0 với ghi chú làm vườn.

Trong model thật, các chiều không phải các cột được con người đặt tên như “hoa”, “đổi trả” hay “thời gian”. Đó là biểu diễn học được. Cosine **0,7 không có nghĩa 70% khả năng kết quả đúng**. Điểm giữa text–text, text–image và image–image có thể có phân bố rất khác.

Code toán nằm trong `backend/src/semantic_search/domain/ranking.py`: kiểm chiều/NaN/vector 0, chuẩn hóa, tích vô hướng, lọc ngưỡng, rồi xếp hạng.

## 5. Một văn bản dài được tìm thế nào?

Model văn bản hiện tại nhận tối đa 128 token. Cắt âm thầm ở 128 token sẽ làm phần cuối biến mất khỏi tìm kiếm. Worker dùng tokenizer lấy vị trí các token, trừ số token đặc biệt, chia cửa sổ và chồng 24 token giữa hai đoạn. Ở mép đoạn, worker mã hóa thử lại chuỗi và thu nhỏ biên nếu tokenizer tách thêm token; đoạn cuối vẫn được mã hóa.

Chuỗi đưa vào chia đoạn là `title + "\n" + body`. Mỗi vector được lưu cùng đoạn văn thật và ID tài nguyên. Khi query khớp nhiều đoạn của cùng văn bản, repo lấy **điểm cao nhất** làm điểm tài liệu và chỉ hiển thị một kết quả.

Vì vậy top-k là số tài nguyên sau khi gộp, không phải số đoạn. Gộp theo điểm cao nhất là lựa chọn baseline; một câu lạc đề có điểm cao vẫn có thể kéo tài liệu lên đầu. Chưa có reranker để đọc kỹ cặp câu hỏi–đoạn.

## 6. Tạo chỉ mục khác tìm kiếm ở đâu?

**Tạo chỉ mục:** đọc toàn bộ dữ liệu của một loại → mã hóa → kiểm vector → lưu cùng revision và fingerprint. Việc này làm khi thêm/xóa dữ liệu hoặc đổi model.

**Tìm kiếm:** mã hóa câu tìm → so với các vector đã lưu → lọc/gộp/top-k → trả nguồn. Không mã hóa lại toàn bộ thư viện cho mỗi câu tìm.

Với **ảnh → ảnh**, ảnh nguồn đã nằm trong chỉ mục nên có thể lấy vector đã lưu để so. Chính ảnh đó bị loại khỏi ứng viên. Hai ảnh cùng chủ thể thường gần nhau nhưng model không bảo đảm tìm đúng mọi góc chụp, chi tiết nhỏ hoặc chữ trong ảnh.

## 7. Vì sao cần revision?

Giả sử thư viện đang ở bản 3 và chỉ mục cũng ở bản 3. Bạn thêm ghi chú, thư viện lên bản 4 nhưng chỉ mục vẫn ở bản 3. Nếu tiếp tục tìm như bình thường, ghi chú mới sẽ bị bỏ sót mà người dùng không biết.

Repo báo **Cần tạo chỉ mục** và trả lỗi `409 index_stale` nếu gọi API tìm. Sau khi tạo thành công bản 4, tìm kiếm mở lại. Revision của văn bản và ảnh độc lập.

Nếu dữ liệu đổi trong lúc model đang lập chỉ mục, transaction cuối kiểm lại revision và hủy kết quả cũ. Nếu dữ liệu đổi trong lúc tìm, backend cũng từ chối trả kết quả của snapshot cũ. Giao diện giữ câu đang nhập để bạn tải lại rồi thử tiếp.

## 8. Học đến mức nào là đủ ở repo này?

Bạn đã nắm được phần cốt lõi khi tự trả lời và kiểm chứng bằng code được các câu sau:

1. Tại sao tìm ảnh bằng mô tả cần một model có hai nhánh đã học chung?
2. Vì sao dữ liệu và query phải chuẩn hóa giống nhau?
3. Nếu thông tin nằm cuối ghi chú dài, làm sao chứng minh nó vẫn được lập chỉ mục?
4. Top-k và ngưỡng loại kết quả ở bước nào? Vì sao ngưỡng 0,8 không dùng chung cho mọi cách tìm?
5. Thêm dữ liệu lúc worker đang chạy thì điều gì ngăn chỉ mục cũ được ghi đè?
6. Làm sao biết một thay đổi làm tìm tốt hơn thay vì chỉ chạy nhanh hơn?

Bài tập: thêm 10 ghi chú gần chủ đề nhau, tự viết 15 câu hỏi trước khi nhìn kết quả. Ghi tập tài nguyên liên quan của từng câu, đo Recall@k và MRR. Tách câu dùng chọn model/ngưỡng khỏi câu dùng đánh giá cuối. Hướng dẫn metric trong [EVALUATION.md](EVALUATION.md).
