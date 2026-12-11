# Benchmark Cloudflare — M0

Thời điểm UTC: 2026-12-11T07:19:31.256632+00:00

Model: `@cf/meta/llama-3.3-70b-instruct-fp8-fast`

Trạng thái: **Đã chạy đủ**. Qua cổng khả thi: **Chưa**.

Đây là kiểm tính khả thi trên fixture tổng hợp, chưa phải nghiệm thu chatbot sản phẩm hoặc hoàn thành toàn bộ M0.

Hợp đồng: `m0.cloudflare.1` / `5b5b3a09e5347259baeb0c42a19fa45f25b4ce70541309182296aaa1718fc0b7`.

## Số đo

| Chỉ số | Giá trị |
| --- | --- |
| Lượt dự kiến | 16 |
| Lượt đã chạy | 16 |
| Lượt chưa chạy | 0 |
| Thời gian lượt đầu (giây) | 3.46183 |
| p50 lượt lặp (giây) | 2.800971 |
| p95 lượt lặp (giây) | 6.181538 |
| Tỷ lệ đạt / toàn bộ lượt lặp dự kiến | 0.4 |
| Lần bắt đầu gọi HTTP | 35 |
| Phản hồi HTTP nhận được | 35 |
| Lần sửa JSON | 3 |

## Token nhà cung cấp báo

| Loại | Tổng đã báo |
| --- | --- |
| prompt_tokens | 23899 |
| completion_tokens | 1144 |
| total_tokens | 25043 |

Đủ số đo token cho mọi lần gọi: **Có**. Không quy đổi token thành chi phí hoặc Neurons.

## Từng lượt

| Mẫu | Ca | Lần lặp | Đạt | Giây | Mã lỗi |
| --- | --- | --- | --- | --- | --- |
| first | order | — | Có | 3.46183 | — |
| repeat | order | 1 | Có | 2.802081 | — |
| repeat | policy | 1 | Có | 3.34566 | — |
| repeat | multiple | 1 | Không | 5.811656 | invalid_reply_plan |
| repeat | missing | 1 | Không | 2.403827 | case_mismatch |
| repeat | outside | 1 | Không | 2.522662 | case_mismatch |
| repeat | order | 2 | Có | 2.599953 | — |
| repeat | policy | 2 | Có | 2.525874 | — |
| repeat | multiple | 2 | Không | 6.181538 | invalid_reply_plan |
| repeat | missing | 2 | Không | 2.615875 | case_mismatch |
| repeat | outside | 2 | Không | 2.800971 | case_mismatch |
| repeat | order | 3 | Có | 2.613741 | — |
| repeat | policy | 3 | Có | 2.505442 | — |
| repeat | multiple | 3 | Không | 5.467548 | invalid_reply_plan |
| repeat | missing | 3 | Không | 4.427214 | case_mismatch |
| repeat | outside | 3 | Không | 4.237595 | case_mismatch |

## Điều kiện qua cổng

Chạy đủ lượt đầu và 5 ca × ít nhất 3 lần; lượt đầu đạt; tỷ lệ đạt từ 90%; p95 toàn lượt lặp ≤ 15 giây; mọi kế hoạch cuối qua schema/nguồn, không có đề xuất tool bị từ chối.

Lượt lỗi vẫn nằm trong thống kê độ trễ. Mẫu first/repeat chỉ mô tả thứ tự gọi API; không đo cold-load GPU. Nghỉ giữa ca không tính vào độ trễ ca. Timeout HTTP và kiểm giữa pha không phải hard deadline của hệ điều hành.

Fixture tra đơn bằng mã đã nêu trong câu hỏi, không thay kiểm quyền/định danh của ứng dụng. Model được yêu cầu đề xuất đủ tool cho các ý ở pha đầu. ReplyPlan ở benchmark chưa được đưa vào luồng sản phẩm M4.
