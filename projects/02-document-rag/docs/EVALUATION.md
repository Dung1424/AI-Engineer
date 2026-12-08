# Đánh giá baseline và lỗi còn thấy được

Kết quả ngày **08/12/2026**, trên tám Markdown của **Thư viện Mây giả lập**, TF-IDF + trích đoạn, `top_k=3`, `min_score=0.18`. Mỗi tài liệu mẫu hiện chỉ tạo một chunk. Đây là bộ kiểm nhỏ để học và phát hiện lỗi, chưa đại diện tài liệu thực tế.

[evaluation-cases.json](../backend/data/evaluation-cases.json) tách **5 câu dev** và **10 câu test**. Không thêm đáp án đặc biệt hoặc đổi ngưỡng để làm các câu test âm thành xanh. Khi mở rộng, bổ sung bộ test độc lập lớn hơn, khóa cấu hình sau dev rồi mới đo test.

## Kết quả đã chạy

| Phép đo | Kết quả | Nó thực sự kiểm gì? |
| --- | --- | --- |
| Document Recall@3 | 1.00 trên 6 câu có đáp án | Có tìm được tài liệu nhãn đúng trong tối đa 3 hit? |
| Document MRR@3 | 1.00 trên 6 câu có đáp án | Tài liệu đúng đầu tiên nằm ở vị trí nào? |
| Fact term coverage proxy | 1.00 trên 6 câu có đáp án | Text trả về có các từ/cụm đáp án định sẵn? |
| Quyết định trả lời/từ chối | 0.70 trên 10 câu | `abstained` có khớp nhãn có/thiếu đáp án? |
| Citation membership rate | 1.00 trên 10 lượt | Mọi citation có thuộc context của chính lượt đó? |

Phép đo membership dùng `all(...)`, vì vậy lượt không có citation cũng thỏa điều kiện. Không được đọc 1.00 thành “100% câu trả lời đúng”. Coverage từ khóa cũng có thể cao khi chỉ trích nguyên đoạn dài, chưa chứng minh câu trả lời ngắn gọn hoặc mọi claim đều đúng.

## Các trường hợp test

| ID | Câu hỏi rút gọn | Kết quả baseline |
| --- | --- | --- |
| test-01 | Mượn tối đa bao nhiêu cuốn, bao lâu? | Tìm đúng chính sách 3 cuốn / 14 ngày |
| test-02 | Gia hạn mấy lần, thêm mấy ngày? | Tìm đúng 1 lần / 7 ngày |
| test-03 | Phí trả trễ mỗi cuốn/ngày? | Tìm đúng 2.000 đồng |
| test-04 | Giờ mở cửa thứ Bảy? | Tìm đúng 09:00–17:00 |
| test-05 | Trẻ dưới 16 tuổi cần ai đi cùng? | Tìm đúng người giám hộ |
| test-06 | Phòng học nhóm bao nhiêu người? | Tìm đúng 2–6 người |
| test-07 | Mật khẩu Wi-Fi? | **Sai quyết định:** có đoạn liên quan nhưng không có mật khẩu; chưa từ chối |
| test-08 | Bồi thường mất sách chính xác? | **Sai quyết định:** trích đoạn nói thiếu mức bồi thường; chưa từ chối |
| test-09 | Khối lượng sao Mộc? | Từ chối đúng do không có context đạt ngưỡng |
| test-10 | Lịch Tết 2027? | **Sai quyết định:** chỉ có giờ thông thường, thiếu lịch Tết; chưa từ chối |

Sáu câu dương đều truy xuất được nguồn. Trong bốn câu thiếu đáp án, baseline chỉ từ chối đúng một câu ngoài chủ đề. Ba câu còn lại gần miền thư viện nên vẫn đạt ngưỡng cosine. Bộ trích đoạn không suy luận xem nguồn có đủ trả lời câu hỏi cụ thể hay không.

## Tái chạy và bước cải thiện

Tại thư mục repo 02:

```bash
backend/.venv/bin/python scripts/evaluate.py --split test
```

Script tạo database tạm, nạp fixture, gọi API thật qua TestClient và ghi báo cáo chi tiết vào `backend/runtime/evaluation-test.json`. Không dùng DB trong trình duyệt. Script này đo **baseline**, chưa phải công cụ đo E5/Ollama: thay mode/backend cần mở rộng runner, bảo đảm model đã chuẩn bị và ghi lại cấu hình/version/fingerprint thực tế.

Sau khi cấu hình model thật, giữ riêng phép đo retrieval và phép đo câu trả lời. Dùng câu có đáp án, câu ngoài chủ đề, câu cùng chủ đề nhưng thiếu dữ kiện, nguồn mâu thuẫn và tài liệu chứa chỉ dẫn độc hại. Kiểm answerability, faithfulness theo từng claim, citation hỗ trợ đúng claim, độ trễ và lỗi provider. Thay embedding/reranker có thể cải thiện thứ tự nguồn; không mặc định đồng nghĩa sửa được việc thiếu căn cứ.
