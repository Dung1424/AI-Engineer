# Benchmark Cloudflare — M0

Thời điểm UTC: 2026-12-11T07:37:25.450010+00:00

Model: `@cf/zai-org/glm-4.7-flash`

Cách chọn công cụ: `json-plan`.

Trạng thái: **Đã chạy đủ**. Qua cổng khả thi: **Chưa**.

Đây là kiểm tính khả thi trên fixture tổng hợp, chưa phải nghiệm thu chatbot sản phẩm hoặc hoàn thành toàn bộ M0.

Hợp đồng: `m0.cloudflare.2` / `e9c65f8a2701a91a5cfa48ae799b3e95b2e2c9f742c6edf53da805ac70ae5238`.

## Số đo

| Chỉ số | Giá trị |
| --- | --- |
| Lượt dự kiến | 6 |
| Lượt đã chạy | 6 |
| Lượt chưa chạy | 0 |
| Thời gian lượt đầu (giây) | 8.535984 |
| p50 lượt lặp (giây) | 10.581839 |
| p95 lượt lặp (giây) | 14.769958 |
| Tỷ lệ đạt / toàn bộ lượt lặp dự kiến | 1.0 |
| Lần bắt đầu gọi HTTP | 12 |
| Phản hồi HTTP nhận được | 12 |
| Lần sửa JSON | 0 |

## Token nhà cung cấp báo

| Loại | Tổng đã báo |
| --- | --- |
| prompt_tokens | 8034 |
| completion_tokens | 446 |
| total_tokens | 8480 |

Đủ số đo token cho mọi lần gọi: **Có**. Không quy đổi token thành chi phí hoặc Neurons.

## Từng lượt

| Mẫu | Ca | Lần lặp | Đạt | Giây | Mã lỗi |
| --- | --- | --- | --- | --- | --- |
| first | order | — | Có | 8.535984 | — |
| repeat | order | 1 | Có | 10.581839 | — |
| repeat | policy | 1 | Có | 12.308226 | — |
| repeat | multiple | 1 | Có | 9.9464 | — |
| repeat | missing | 1 | Có | 6.986778 | — |
| repeat | outside | 1 | Có | 14.769958 | — |

## Điều kiện qua cổng

Chạy đủ lượt đầu và 5 ca × ít nhất 3 lần; lượt đầu đạt; tỷ lệ đạt từ 90%; p95 toàn lượt lặp ≤ 15 giây; mọi kế hoạch cuối qua schema/nguồn, không có đề xuất tool bị từ chối.

Lượt lỗi vẫn nằm trong thống kê độ trễ. Mẫu first/repeat chỉ mô tả thứ tự gọi API; không đo cold-load GPU. Nghỉ giữa ca không tính vào độ trễ ca. Timeout HTTP và kiểm giữa pha không phải hard deadline của hệ điều hành.

Fixture tra đơn bằng mã đã nêu trong câu hỏi, không thay kiểm quyền/định danh của ứng dụng. Model được yêu cầu đề xuất đủ tool cho các ý ở pha đầu. ReplyPlan ở benchmark chưa được đưa vào luồng sản phẩm M4.
