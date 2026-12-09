# Kiểm đúng luồng và đo chất lượng tìm kiếm

## 1. Phân biệt hai việc cần kiểm

**Kiểm luồng ứng dụng:** request sai có bị chặn không, phiên khác có đọc được dữ liệu không, chỉ mục có bị ghi một nửa hay trả cũ không. Dùng test xác định, thay model bằng fake encoder có vector biết trước; không cần tải model cho bộ test này.

**Đo chất lượng model:** với câu hỏi/ảnh thật, tài nguyên liên quan có đứng đầu không. Cần model thật và nhãn kỳ vọng do con người xác định. Test luồng đạt không có nghĩa retrieval đã đủ tốt cho nghiệp vụ.

## 2. Kết quả local đã kiểm ngày 09/12/2026

Môi trường: macOS arm64, Python 3.9.6, CPU, torch 2.7.1; hai model và fingerprint cố định theo [MODEL_SETUP.md](MODEL_SETUP.md). Bộ dữ liệu gồm 8 ghi chú, 4 ảnh; index lần đầu tạo 8 vector văn bản và 4 vector ảnh.

| Ca | Truy vấn / nguồn | Kết quả đứng đầu | Cosine | Đúng kỳ vọng |
| --- | --- | --- | --- | --- |
| Văn bản | Mua rồi có trả lại được không? | Đổi trả sản phẩm | 0,4173 | Có |
| Văn bản | Tôi không nhớ mật khẩu đăng nhập | Khôi phục tài khoản | 0,6974 | Có |
| Văn bản | Bao lâu thì nhận được hàng? | **Đổi trả sản phẩm** | 0,3977 | **Không; kỳ vọng Phí và thời gian giao hàng** |
| Văn bản | Máy bị hỏng thì được sửa miễn phí bao lâu? | Bảo hành thiết bị | 0,6002 | Có |
| Văn bản | Cách tách thư viện giữa các dự án lập trình | Chọn môi trường Python | 0,5878 | Có |
| Văn bản | Làm thế nào để cây trồng trong chậu không bị úng? | Chăm sóc hoa trong chậu | 0,8076 | Có |
| Mô tả ảnh | a pink flower in a garden | Hoa giữa khu vườn | 0,2702 | Có |
| Mô tả ảnh | a traditional Chinese building with red columns | Sân và kiến trúc truyền thống | 0,2791 | Có |
| Mô tả ảnh | a portrait of a female astronaut in an orange spacesuit | Chân dung phi hành gia | 0,3331 | Có |
| Ảnh tương tự | Ảnh hoa gốc | Hoa — phiên bản ảnh mờ | 0,7353 | Có; ảnh nguồn đã bị loại |

Kết quả tổng hợp **9/10 top-1**, riêng văn bản **5/6**, mô tả ảnh **3/3**, ảnh tương tự **1/1**. Đây là **bộ smoke test nhỏ do người viết repo tự đặt**, không phải tập hold-out độc lập và không suy ra độ chính xác production. Cặp ảnh hoa có quan hệ gốc–biến đổi, nên ca đó không phải bằng chứng tổng quát hóa trên ảnh mới.

Lần chạy đầu: tạo chỉ mục văn bản khoảng 12,0 giây, ảnh 14,1 giây; truy vấn cần nạp model khoảng 8–12 giây. Ảnh → ảnh dùng vector sẵn có, khoảng 3 ms. Các số này là quan sát một lần, không phải latency SLA; có thể giảm ở các lượt sau nhờ cache hệ điều hành. Chưa đo p95, tải đồng thời hay RAM peak.

Ca sai về giao hàng được giữ nguyên trong script. Không sửa câu hỏi để điểm tổng đẹp hơn. MiniLM là model biểu diễn câu đa ngôn ngữ làm baseline; nghiệp vụ có thể cần model chuyên retrieval, hybrid search hoặc reranker. Muốn chọn cách cải thiện, trước hết phải có thêm dữ liệu đánh giá đại diện.

## 3. Chạy lại

Từ thư mục repo:

```bash
backend/.venv/bin/python scripts/evaluate.py
```

Script tạo database tạm, thêm mẫu, tạo cả hai chỉ mục, tìm từng câu rồi lưu `backend/runtime/evaluation_report.json`. Dữ liệu UI đang dùng không bị thay đổi. Exit 0 khi tất cả ca đạt, exit 1 khi có ca không đúng kỳ vọng; vì vậy baseline hiện tại có thể trả 1 dù API và model chạy bình thường.

Kiểm riêng việc văn bản dài không mất phần cuối:

```bash
backend/.venv/bin/python scripts/check_chunking.py
```

Đã kiểm thực tế: ghi chú dài được mã hóa thành **8 đoạn**, marker cuối vẫn nằm trong đoạn cuối. Script dùng văn bản tự tạo có marker ở cuối, kiểm có nhiều đoạn và marker nằm trong đoạn cuối được mã hóa. Nó kiểm việc chia đoạn, không đo khả năng trả lời câu hỏi ở mọi vị trí.

## 4. Bộ kiểm thử tự động

Lần kiểm hiện tại: **31 test backend**, **11 test frontend** đạt; Learning App **32 test** đạt và build thành công.

Backend kiểm cosine/gộp đoạn/ngưỡng/top-k, input không hợp lệ, model thiếu, scope phiên ở đọc/xóa/tìm tương tự, duplicate/capacity, cascade, chỉ mục cũ, model fingerprint thay đổi, vector lỗi/incomplete index rollback, dữ liệu đổi trong lúc inference, ảnh sai/metadata/resize và timeout/slot worker.

Frontend kiểm bỏ kết quả cũ, giữ câu tìm khi lỗi, ngăn thao tác đồng thời, readiness theo revision/model, chuyển không gian tìm, nội dung HTML được escape, mở nguồn, empty state, giữ bản nháp/lỗi trong dialog và API multipart/204/error.

Xem lệnh chạy trong README. Các test này không gọi API AI tính phí hoặc dùng dữ liệu người dùng thật.

## 5. Đánh giá nghiêm túc hơn thế nào?

Viết câu hỏi và tập tài nguyên liên quan **trước khi nhìn thứ hạng**. Bao gồm câu dễ, gần nghĩa, nhiều đáp án, phủ định, tên riêng/số liệu, câu không có dữ liệu phù hợp và cặp khác ý nhưng chung từ khóa. Với ảnh, thêm nhiều chủ thể/góc chụp/nền khác nhau và tránh ảnh gần trùng lọt cả tập phát triển lẫn đánh giá.

| Metric | Cách hiểu |
| --- | --- |
| Hit@k | Có ít nhất một kết quả liên quan trong k vị trí đầu hay không |
| Recall@k | Lấy được bao nhiêu trong toàn bộ tài nguyên liên quan đã gán nhãn |
| MRR | Trung bình nghịch đảo thứ hạng kết quả liên quan đầu tiên; vắng kết quả thì 0 |
| nDCG@k | Đo thứ hạng khi có nhiều mức độ liên quan |
| Coverage/chunk checks | Đoạn cuối có được mã hóa, có bỏ dữ liệu do lỗi/token limit không |
| Latency/memory | Tách nạp model, tạo index, query encoding, ranking; đo cold/warm và p95 |

Chọn model/cách chia đoạn/ngưỡng trên tập phát triển, rồi đánh giá trên tập riêng chưa dùng để tinh chỉnh. Luôn đo riêng ba mode; cosine 0,27 ở text → image không thể kết luận kém hơn cosine 0,70 ở text → text.

Baseline kế tiếp có thể là BM25/TF-IDF, multilingual E5 với prefix đúng, hybrid truy xuất hoặc reranker. So bằng cùng nhãn, cùng tập query, cùng quy tắc gộp; không chỉ chạy một câu thấy hay rồi đổi model cho toàn hệ thống.
