# Đánh giá và cách hiểu kết quả

Repo có hai câu hỏi khác nhau: **luồng dữ liệu có giữ đúng quy tắc không?** và **model có đọc/trích đúng trên tài liệu thực tế không?** Kiểm thử phần mềm trả lời câu đầu, chưa đủ trả lời câu sau.

## Kiểm thử hành vi

Backend kiểm upload API, PDF có lớp chữ thật được sinh trong test, PDF không đọc được chữ, PNG thật khi OCR tắt, giới hạn file, dữ liệu thiếu/mâu thuẫn, chuẩn hóa tiền/ngày, kiểm tổng, lưu/duyệt/xuất, owner isolation, cascade xóa, revision conflict và hai writer đồng thời. Dữ liệu test dùng database tạm, không thay đổi kho trong trình duyệt.

Frontend kiểm cắt nguồn khi có emoji, không render HTML/script từ tài liệu, đổi đúng trang nguồn, sửa trường bỏ dấu đã rà soát, giữ bản nháp khi lỗi 409, chặn xác nhận trước lưu và hiện lỗi ngay trong hộp upload. Kết quả chạy thực tế được ghi tại [ENVIRONMENT.md](ENVIRONMENT.md).

Test adapter OCR dùng danh sách dòng/điểm/tọa độ giả lập để kiểm giao ước. Không dùng test này làm bằng chứng OCR model hoạt động.

## Tám tình huống baseline

`backend/data/evaluation-cases.json` gồm 2 tình huống dev và 6 tình huống test được viết thủ công: hóa đơn sạch, tổng sai, hợp đồng sạch, không đủ nhãn, hai mã khác nhau, ngày vô lý, tiền VND không rõ định dạng và thời hạn ngược.

```bash
backend/.venv/bin/python scripts/evaluate.py
```

Mỗi case so sánh **giá trị chuẩn hóa của các trường đã chỉ định**, tập mã lỗi và tính khớp quote/offset. Báo cáo JSON nằm ở `backend/runtime/evaluation.json`. Nếu trường thiếu đúng như mong đợi, đó là một kết quả đúng cho khả năng không đoán, không có nghĩa đã trích đủ tài liệu.

Đây là bộ regression nhỏ, các mẫu và quy tắc đều do người viết repo biết trước; nhãn dev/test chỉ để tập thói quen phân chia, không phải holdout độc lập. Không diễn giải 8/8 là độ chính xác 100% trên hóa đơn/hợp đồng bất kỳ. Bộ này không đo OCR, bảng, layout nhiều cột hoặc ý nghĩa điều khoản.

## Cần bổ sung khi dùng tài liệu thật

Chọn tập tài liệu có quyền sử dụng, tách theo nhà cung cấp/bố cục/tài liệu nguồn thay vì cắt ngẫu nhiên các trang của cùng file. Gán nhãn chữ và trường cần lấy, giữ riêng dữ liệu đánh giá chưa dùng để chỉnh template/model.

| Công đoạn | Nên đo |
| --- | --- |
| OCR | CER/WER trên bản chép tay đúng, lỗi theo ảnh mờ/xoay/ngôn ngữ |
| Field extraction | Exact match sau chuẩn hóa theo từng loại trường, precision/recall cho trường tùy chọn |
| Evidence | Quote/offset có thật và có hỗ trợ đúng ngữ nghĩa của trường |
| Kiểm tra chéo | Tỷ lệ phát hiện tổng sai/ngày sai và tỷ lệ báo sai |
| Human review | Thời gian sửa, tỷ lệ sửa lại, lỗi vẫn còn sau xác nhận |
| Vận hành | Thời gian đọc, RAM, timeout, giới hạn nhiều tác vụ |

OCR confidence không phải xác suất trường nghiệp vụ đúng. Nguồn khớp chữ không chứng minh đó là đúng nhà cung cấp, đúng tổng hoặc đúng điều khoản. Dữ liệu người dùng đã chỉnh cũng không tự trở thành nhãn huấn luyện tin cậy nếu chưa có quy trình rà soát.
