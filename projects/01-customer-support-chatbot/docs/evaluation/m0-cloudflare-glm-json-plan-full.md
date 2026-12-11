# Benchmark Cloudflare — M0

Thời điểm UTC: 2026-12-11T07:39:25.861948+00:00

Model: `@cf/zai-org/glm-4.7-flash`

Cách chọn công cụ: `json-plan`.

Trạng thái: **Đã chạy đủ**. Qua cổng khả thi: **Chưa**.

Đây là kiểm tính khả thi trên fixture tổng hợp, chưa phải nghiệm thu chatbot sản phẩm hoặc hoàn thành toàn bộ M0.

Hợp đồng: `m0.cloudflare.2` / `e9c65f8a2701a91a5cfa48ae799b3e95b2e2c9f742c6edf53da805ac70ae5238`.

## Số đo

| Chỉ số | Giá trị |
| --- | --- |
| Lượt dự kiến | 16 |
| Lượt đã chạy | 16 |
| Lượt chưa chạy | 0 |
| Thời gian lượt đầu (giây) | 11.199163 |
| p50 lượt lặp (giây) | 8.97851 |
| p95 lượt lặp (giây) | 26.310501 |
| Tỷ lệ đạt / toàn bộ lượt lặp dự kiến | 0.7333333333333333 |
| Lần bắt đầu gọi HTTP | 32 |
| Phản hồi HTTP nhận được | 32 |
| Lần sửa JSON | 0 |

## Token nhà cung cấp báo

| Loại | Tổng đã báo |
| --- | --- |
| prompt_tokens | 21681 |
| completion_tokens | 1367 |
| total_tokens | 23048 |

Đủ số đo token cho mọi lần gọi: **Có**. Không quy đổi token thành chi phí hoặc Neurons.

## Từng lượt

| Mẫu | Ca | Lần lặp | Đạt | Giây | Mã lỗi |
| --- | --- | --- | --- | --- | --- |
| first | order | — | Có | 11.199163 | — |
| repeat | order | 1 | Có | 8.619652 | — |
| repeat | policy | 1 | Có | 9.927583 | — |
| repeat | multiple | 1 | Không | 5.494823 | case_mismatch |
| repeat | missing | 1 | Không | 8.97851 | case_mismatch |
| repeat | outside | 1 | Có | 1.411975 | — |
| repeat | order | 2 | Có | 23.705149 | — |
| repeat | policy | 2 | Có | 1.722439 | — |
| repeat | multiple | 2 | Có | 26.310501 | — |
| repeat | missing | 2 | Không | 12.859646 | case_mismatch |
| repeat | outside | 2 | Có | 23.718695 | — |
| repeat | order | 3 | Có | 13.419 | — |
| repeat | policy | 3 | Có | 9.688818 | — |
| repeat | multiple | 3 | Không | 3.112907 | case_mismatch |
| repeat | missing | 3 | Có | 2.081498 | — |
| repeat | outside | 3 | Có | 1.72454 | — |

## Điều kiện qua cổng

Chạy đủ lượt đầu và 5 ca × ít nhất 3 lần; lượt đầu đạt; tỷ lệ đạt từ 90%; p95 toàn lượt lặp ≤ 15 giây; mọi kế hoạch cuối qua schema/nguồn, không có đề xuất tool bị từ chối.

Lượt lỗi vẫn nằm trong thống kê độ trễ. Mẫu first/repeat chỉ mô tả thứ tự gọi API; không đo cold-load GPU. Nghỉ giữa ca không tính vào độ trễ ca. Timeout HTTP và kiểm giữa pha không phải hard deadline của hệ điều hành.

Fixture tra đơn bằng mã đã nêu trong câu hỏi, không thay kiểm quyền/định danh của ứng dụng. Model được yêu cầu đề xuất đủ tool cho các ý ở pha đầu. ReplyPlan ở benchmark chưa được đưa vào luồng sản phẩm M4.
