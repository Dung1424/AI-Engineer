# Đánh giá model thật và các giới hạn

Báo cáo lịch sử của prompt v2/GLM trên tài liệu ngắn. Kết quả hiện tại với Qwen v5 và tài liệu dài nằm ở [LONG_DOCUMENT_REPORT.md](LONG_DOCUMENT_REPORT.md); không gộp hai phép thử thành một điểm chất lượng.

Cập nhật 14/12/2026 16:29 (giờ Việt Nam). Tám Markdown tổng hợp của **Thư viện Mây** được tải qua API vào database tạm; không dùng tài liệu hoặc tài khoản trong kho đang mở trên trình duyệt. Người dùng đã cho phép gửi fixture tổng hợp tới Cloudflare Workers AI.

## Cấu hình được đo

| Thành phần | Cấu hình |
| --- | --- |
| Embedding | `@cf/baai/bge-m3`, API thật |
| Trả lời | `@cf/zai-org/glm-4.7-flash`, API thật |
| Prompt | `rag-grounded-v2`, temperature=0, JSON schema claims và quote |
| Truy xuất | Cosine, top_k=3, min_score=0.18 |
| Chia đoạn / context | 800 ký tự, overlap 120; context tối đa 5.000 ký tự |
| Timeout HTTP | 45 giây; không tự đổi provider hay trả lời mẫu |
| Phạm vi | 5 câu dev và 10 câu regression đã có trong repo |

Hash từng fixture và code provider/retrieval, thời điểm, cấu hình, câu trả lời, quote và độ trễ nằm trong hai báo cáo JSON bên dưới. Các báo cáo này chỉ chứa dữ liệu tổng hợp; không có API token, cookie, email người dùng hoặc tài liệu riêng.

## Kết quả lần chạy cuối

| Phép đo | Dev, 5 câu | Regression, 10 câu |
| --- | --- | --- |
| Lượt API hoàn tất | 5/5 | 10/10 |
| Trả lời / từ chối | 3 / 2 | 6 / 4 |
| Quyết định trả lời hoặc từ chối khớp nhãn | 5/5 | 10/10 |
| Document Recall@3, câu có đáp án | 1.00 | 1.00 |
| Document MRR@3, câu có đáp án | 1.00 | 1.00 |
| Coverage từ khóa đáp án, chỉ là proxy | 1.00 | 1.00 |
| Lỗi API | 0 | 0 |
| Trung vị thời gian HTTP mỗi lượt | 2.68 giây | 3.82 giây |
| P95 thực nghiệm trong tập nhỏ | 7.07 giây | 12.43 giây |
| Lập chỉ mục 8 file | 6.56 giây | 6.72 giây |

Chín câu có đáp án đều trả được thông tin đúng nhãn kiểm: mượn/gia hạn sách, phí, giờ mở cửa, đăng ký và phòng học. Sáu câu thiếu hoặc ngoài nguồn đều từ chối: Wi-Fi, mức bồi thường cụ thể, lịch Tết và các câu ngoài chủ đề.

Các claim có quote nguyên văn trong chunk đã gửi; các citation thuộc context. Lượt từ chối không có claim/citation nên phép `all(...)` cũng trả true: không được đọc kết quả đó thành kiểm chứng ngữ nghĩa 100%. Coverage từ khóa có thể bỏ sót cách diễn đạt tương đương hoặc đánh giá cao một đoạn dài.

- [Báo cáo dev với model thật](evaluations/evaluation-cloudflare-dev.json)
- [Báo cáo regression với model thật](evaluations/evaluation-cloudflare-test.json)

## Lần chạy đầu và điều đã sửa

Lần đầu prompt v1: dev 5/5; regression 8/10 theo phép đo end-to-end. test-05 bị `provider_timeout`. test-08 nói đúng rằng tài liệu không có mức bồi thường nhưng gắn `abstained=false`, không khớp hợp đồng “đã đủ dữ kiện để trả lời câu hỏi”.

Prompt v2 bổ sung quy tắc tổng quát: một câu chỉ nói nguồn không có thông tin hoặc yêu cầu hỏi nơi khác vẫn phải đánh dấu thiếu thông tin. Không đổi fixture, nhãn, ngưỡng truy xuất hoặc model để làm xanh từng câu. Không tự retry hoặc giấu timeout; lần chạy v1 vẫn được giữ:

- [Dev v1](evaluations/evaluation-cloudflare-v1-dev.json)
- [Regression v1](evaluations/evaluation-cloudflare-v1-test.json)

Vì các câu regression đã được xem và dùng để phát hiện lỗi trước khi chỉnh prompt, lần chạy sau **không phải holdout độc lập hoặc blind test**. 15/15 chỉ mô tả chính lần chạy v2 trên bộ nhỏ này. Một lần đã từng timeout cũng cho thấy kết nối thành công không bảo đảm mọi lượt sau đều thành công.

## Tái chạy

Từ gốc repo 02:

```bash
backend/.venv/bin/python scripts/evaluate.py --engine baseline --split dev
backend/.venv/bin/python scripts/evaluate.py --engine cloudflare --split dev
backend/.venv/bin/python scripts/evaluate.py --engine cloudflare --split test
```

Baseline không gọi model; Cloudflare có gửi fixture/câu hỏi ra provider và dùng quota. Mỗi lần tạo database tạm, đăng ký tài khoản kiểm thử, tải đúng 8 fixture qua API rồi lập chỉ mục. Kết quả ghi vào backend/runtime; mỗi lần có bản lưu theo thời gian, không mất dấu kết quả trước.

Có thể kiểm lại riêng ca lỗi mà không ghi đè kết quả toàn tập:

```bash
backend/.venv/bin/python scripts/evaluate.py --engine cloudflare --split test --only test-05
```

## Phần chưa hoàn tất

M6 còn mở: bộ holdout độc lập lớn hơn, đánh giá từng claim theo ngữ nghĩa, tài liệu dài/nhiễu/mâu thuẫn/chỉ dẫn độc hại trong nguồn, đổi phiên bản khi model chạy và kiểm tải nhiều tài khoản. Test backend hiện kiểm quyền, nguồn và race bằng mock; đó không thay thế đánh giá hành vi model thật trên dữ liệu đa dạng.

Tại thời điểm lượt v2 chưa có hybrid retrieval. Bản hiện tại đã bổ sung BM25/RRF và đo token khi provider trả usage, nhưng vẫn chưa có quyết toán chi phí thực tế, SLO độ trễ, OCR, neural reranker hoặc hạ tầng nhiều instance. Không dùng kết quả trên để khẳng định production ready.
