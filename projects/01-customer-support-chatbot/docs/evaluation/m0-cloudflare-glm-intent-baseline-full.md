# Benchmark Cloudflare — M0

Thời điểm UTC: 2026-12-11T08:11:34.820977+00:00

Model: `@cf/zai-org/glm-4.7-flash`

Luồng xử lý: `intent`. Bộ ca: `baseline`.

Trạng thái: **Đã chạy đủ**. Qua cổng khả thi: **Có**.

Đây là kiểm tính khả thi trên fixture tổng hợp, chưa phải nghiệm thu chatbot sản phẩm hoặc hoàn thành toàn bộ M0.

Hợp đồng: `m0.cloudflare.intent.1` / `3c4a73fd9b36fcff47476412aa27d5bd15c9e671326e27327252df5fcb55620b`.

## Số đo

| Chỉ số | Giá trị |
| --- | --- |
| Lượt dự kiến | 16 |
| Lượt đã chạy | 16 |
| Lượt chưa chạy | 0 |
| Thời gian lượt đầu (giây) | 7.348118 |
| p50 lượt lặp (giây) | 0.999817 |
| p95 lượt lặp (giây) | 8.187469 |
| Tỷ lệ đạt / toàn bộ lượt lặp dự kiến | 1.0 |
| Lần bắt đầu gọi HTTP | 16 |
| Phản hồi HTTP nhận được | 16 |
| Lần sửa JSON | 0 |

## Token nhà cung cấp báo

| Loại | Tổng đã báo |
| --- | --- |
| prompt_tokens | 5454 |
| completion_tokens | 838 |
| total_tokens | 6292 |

Đủ số đo token cho mọi lần gọi: **Có**. Không quy đổi token thành chi phí hoặc Neurons.

## Từng lượt

| Mẫu | Ca | Lần lặp | Đạt | Giây | Mã lỗi |
| --- | --- | --- | --- | --- | --- |
| first | order | — | Có | 7.348118 | — |
| repeat | order | 1 | Có | 0.908532 | — |
| repeat | policy | 1 | Có | 1.186837 | — |
| repeat | multiple | 1 | Có | 1.250156 | — |
| repeat | missing | 1 | Có | 0.734321 | — |
| repeat | outside | 1 | Có | 0.90431 | — |
| repeat | order | 2 | Có | 0.912715 | — |
| repeat | policy | 2 | Có | 1.301703 | — |
| repeat | multiple | 2 | Có | 1.403884 | — |
| repeat | missing | 2 | Có | 0.821906 | — |
| repeat | outside | 2 | Có | 8.187469 | — |
| repeat | order | 3 | Có | 0.818608 | — |
| repeat | policy | 3 | Có | 0.862808 | — |
| repeat | multiple | 3 | Có | 1.816325 | — |
| repeat | missing | 3 | Có | 1.36119 | — |
| repeat | outside | 3 | Có | 0.999817 | — |

## Điều kiện qua cổng

Chạy đủ lượt đầu và 5 ca × ít nhất 3 lần; lượt đầu đạt; tỷ lệ đạt từ 90%; p95 toàn lượt lặp ≤ 15 giây; mọi kế hoạch cuối qua schema/nguồn, không có đề xuất tool bị từ chối.

Lượt lỗi vẫn nằm trong thống kê độ trễ. Mẫu first/repeat chỉ mô tả thứ tự gọi API; không đo cold-load GPU. Nghỉ giữa ca không tính vào độ trễ ca. Timeout HTTP và kiểm giữa pha không phải hard deadline của hệ điều hành.

Fixture tra đơn bằng mã đã nêu trong câu hỏi, không thay kiểm quyền/định danh của ứng dụng. Luồng intent dùng IntentPlan một lần, backend lấy mã và dựng nội dung; native/json-plan dùng hai pha. Kết quả chỉ thuộc mode/suite trong báo cáo, chưa tự nghiệm thu toàn bộ M0 hoặc áp dụng vào chatbot sản phẩm M4.
