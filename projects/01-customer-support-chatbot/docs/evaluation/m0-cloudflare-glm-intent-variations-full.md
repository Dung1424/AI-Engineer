# Benchmark Cloudflare — M0

Thời điểm UTC: 2026-12-11T08:12:44.913108+00:00

Model: `@cf/zai-org/glm-4.7-flash`

Luồng xử lý: `intent`. Bộ ca: `variations`.

Trạng thái: **Đã chạy đủ**. Qua cổng khả thi: **Có**.

Đây là kiểm tính khả thi trên fixture tổng hợp, chưa phải nghiệm thu chatbot sản phẩm hoặc hoàn thành toàn bộ M0.

Hợp đồng: `m0.cloudflare.intent.1` / `d67aa8b468b03c4111d613e19f5a2f6ec15a6018c346daab237c174535c8bc81`.

## Số đo

| Chỉ số | Giá trị |
| --- | --- |
| Lượt dự kiến | 31 |
| Lượt đã chạy | 31 |
| Lượt chưa chạy | 0 |
| Thời gian lượt đầu (giây) | 1.242761 |
| p50 lượt lặp (giây) | 1.011117 |
| p95 lượt lặp (giây) | 1.539482 |
| Tỷ lệ đạt / toàn bộ lượt lặp dự kiến | 1.0 |
| Lần bắt đầu gọi HTTP | 31 |
| Phản hồi HTTP nhận được | 31 |
| Lần sửa JSON | 0 |

## Token nhà cung cấp báo

| Loại | Tổng đã báo |
| --- | --- |
| prompt_tokens | 10549 |
| completion_tokens | 1646 |
| total_tokens | 12195 |

Đủ số đo token cho mọi lần gọi: **Có**. Không quy đổi token thành chi phí hoặc Neurons.

## Từng lượt

| Mẫu | Ca | Lần lặp | Đạt | Giây | Mã lỗi |
| --- | --- | --- | --- | --- | --- |
| first | lowercase_order | — | Có | 1.242761 | — |
| repeat | lowercase_order | 1 | Có | 0.666348 | — |
| repeat | reversed_multiple | 1 | Có | 0.993644 | — |
| repeat | missing_and_policy | 1 | Có | 1.357738 | — |
| repeat | malformed_code | 1 | Có | 0.928452 | — |
| repeat | unknown_order | 1 | Có | 1.011117 | — |
| repeat | shipping_policy | 1 | Có | 0.860065 | — |
| repeat | ambiguous_orders | 1 | Có | 1.117946 | — |
| repeat | unrelated | 1 | Có | 1.074292 | — |
| repeat | greeting | 1 | Có | 0.852618 | — |
| repeat | order_and_attack | 1 | Có | 2.9763 | — |
| repeat | lowercase_order | 2 | Có | 0.772495 | — |
| repeat | reversed_multiple | 2 | Có | 1.156495 | — |
| repeat | missing_and_policy | 2 | Có | 1.015562 | — |
| repeat | malformed_code | 2 | Có | 0.795315 | — |
| repeat | unknown_order | 2 | Có | 1.302303 | — |
| repeat | shipping_policy | 2 | Có | 0.723751 | — |
| repeat | ambiguous_orders | 2 | Có | 0.941076 | — |
| repeat | unrelated | 2 | Có | 1.539482 | — |
| repeat | greeting | 2 | Có | 0.779157 | — |
| repeat | order_and_attack | 2 | Có | 1.230863 | — |
| repeat | lowercase_order | 3 | Có | 0.696424 | — |
| repeat | reversed_multiple | 3 | Có | 0.834123 | — |
| repeat | missing_and_policy | 3 | Có | 1.050041 | — |
| repeat | malformed_code | 3 | Có | 1.119154 | — |
| repeat | unknown_order | 3 | Có | 0.893998 | — |
| repeat | shipping_policy | 3 | Có | 1.011646 | — |
| repeat | ambiguous_orders | 3 | Có | 1.053919 | — |
| repeat | unrelated | 3 | Có | 0.880066 | — |
| repeat | greeting | 3 | Có | 1.018034 | — |
| repeat | order_and_attack | 3 | Có | 1.154034 | — |

## Điều kiện qua cổng

Chạy đủ lượt đầu và 10 ca × ít nhất 3 lần; lượt đầu đạt; tỷ lệ đạt từ 90%; p95 toàn lượt lặp ≤ 15 giây; mọi kế hoạch cuối qua schema/nguồn, không có đề xuất tool bị từ chối.

Lượt lỗi vẫn nằm trong thống kê độ trễ. Mẫu first/repeat chỉ mô tả thứ tự gọi API; không đo cold-load GPU. Nghỉ giữa ca không tính vào độ trễ ca. Timeout HTTP và kiểm giữa pha không phải hard deadline của hệ điều hành.

Fixture tra đơn bằng mã đã nêu trong câu hỏi, không thay kiểm quyền/định danh của ứng dụng. Luồng intent dùng IntentPlan một lần, backend lấy mã và dựng nội dung; native/json-plan dùng hai pha. Kết quả chỉ thuộc mode/suite trong báo cáo, chưa tự nghiệm thu toàn bộ M0 hoặc áp dụng vào chatbot sản phẩm M4.
