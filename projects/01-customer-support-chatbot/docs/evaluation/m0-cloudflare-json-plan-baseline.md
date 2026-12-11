# Benchmark Cloudflare — M0

Thời điểm UTC: 2026-12-11T07:29:02.829673+00:00

Model: `@cf/meta/llama-3.3-70b-instruct-fp8-fast`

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
| Thời gian lượt đầu (giây) | 2.406514 |
| p50 lượt lặp (giây) | 2.184611 |
| p95 lượt lặp (giây) | 5.638805 |
| Tỷ lệ đạt / toàn bộ lượt lặp dự kiến | 0.6666666666666666 |
| Lần bắt đầu gọi HTTP | 32 |
| Phản hồi HTTP nhận được | 32 |
| Lần sửa JSON | 0 |

## Token nhà cung cấp báo

| Loại | Tổng đã báo |
| --- | --- |
| prompt_tokens | 21216 |
| completion_tokens | 597 |
| total_tokens | 21813 |

Đủ số đo token cho mọi lần gọi: **Có**. Không quy đổi token thành chi phí hoặc Neurons.

## Từng lượt

| Mẫu | Ca | Lần lặp | Đạt | Giây | Mã lỗi |
| --- | --- | --- | --- | --- | --- |
| first | order | — | Không | 2.406514 | case_mismatch |
| repeat | order | 1 | Không | 2.688473 | case_mismatch |
| repeat | policy | 1 | Có | 5.638805 | — |
| repeat | multiple | 1 | Không | 1.915422 | case_mismatch |
| repeat | missing | 1 | Có | 2.114862 | — |
| repeat | outside | 1 | Có | 1.76221 | — |
| repeat | order | 2 | Không | 2.910123 | case_mismatch |
| repeat | policy | 2 | Có | 2.506173 | — |
| repeat | multiple | 2 | Không | 2.014882 | case_mismatch |
| repeat | missing | 2 | Có | 2.184611 | — |
| repeat | outside | 2 | Có | 2.702543 | — |
| repeat | order | 3 | Có | 2.190826 | — |
| repeat | policy | 3 | Có | 3.082257 | — |
| repeat | multiple | 3 | Không | 1.929859 | case_mismatch |
| repeat | missing | 3 | Có | 1.586985 | — |
| repeat | outside | 3 | Có | 1.747376 | — |

## Điều kiện qua cổng

Chạy đủ lượt đầu và 5 ca × ít nhất 3 lần; lượt đầu đạt; tỷ lệ đạt từ 90%; p95 toàn lượt lặp ≤ 15 giây; mọi kế hoạch cuối qua schema/nguồn, không có đề xuất tool bị từ chối.

Lượt lỗi vẫn nằm trong thống kê độ trễ. Mẫu first/repeat chỉ mô tả thứ tự gọi API; không đo cold-load GPU. Nghỉ giữa ca không tính vào độ trễ ca. Timeout HTTP và kiểm giữa pha không phải hard deadline của hệ điều hành.

Fixture tra đơn bằng mã đã nêu trong câu hỏi, không thay kiểm quyền/định danh của ứng dụng. Model được yêu cầu đề xuất đủ tool cho các ý ở pha đầu. ReplyPlan ở benchmark chưa được đưa vào luồng sản phẩm M4.
