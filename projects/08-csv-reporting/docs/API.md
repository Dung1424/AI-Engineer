# API repo 08

Base mặc định `http://127.0.0.1:8017/api`; Vue gọi cùng origin qua proxy. Cookie `csv_reports_session` do server cấp, HttpOnly, path `/api`, SameSite Strict. Các ví dụ dùng cookie jar riêng để giữ cùng phiên. ID từ phiên khác trả 404.

| Method/path | Đầu vào | Kết quả |
| --- | --- | --- |
| GET `/workspace` | Không | Thư viện, mẫu, trạng thái Ollama |
| POST `/datasets/upload` | Multipart `title`, `delimiter`, một `file` | 201 dataset metadata và duplicate |
| POST `/samples/{sales hoặc data-quality}` | Không | 201 CSV mẫu hoặc bản đã có |
| GET `/datasets/{id}?page=1` | Trang 1–100 | Dataset/profile, 50 row/trang, danh sách analyses |
| POST `/datasets/{id}/analyses` | Query JSON | 201 snapshot, duplicate |
| GET `/analyses/{id}` | Không | Snapshot và toàn bộ note metadata/lựa chọn |
| GET `/analyses/{id}/evidence` | scope, group_id, page | Row nguồn của phạm vi snapshot |
| POST `/analyses/{id}/notes` | request_id, provider | 202 note queued hoặc replay |
| PUT `/notes/{id}/review` | revision, status, note | Note đã tăng revision |
| GET `/analyses/{id}/export?format=json` | Không | JSON attachment gồm analysis/notes |
| GET `/analyses/{id}/export?format=csv` | Không | Bảng nhóm có chống formula theo quy tắc repo |
| DELETE `/datasets/{id}` | Không | 204, cascade báo cáo/notes; từ chối nếu note active |
| GET `/health/ready` | Không | Kiểm DB hoạt động |

## Ví dụ query

```json
{
  "metric": "sum",
  "value_column": "amount",
  "group_by": "category",
  "invalid_policy": "reject",
  "filters": [{"column": "status", "operator": "eq", "value": "completed"}]
}
```

Metric `count/sum/mean/min/max`; count cần `value_column` rỗng. Group rỗng tính toàn bộ. Policy `reject/exclude`; filters tối đa 3, AND, operator `eq/contains/gte/lte`. Không nhận SQL, code, cột chưa tồn tại hoặc operator lạ. Query bỏ filters/null được chuẩn hóa thành mảng rỗng.

## Dòng nguồn và số chính xác

Evidence scope `used` (mặc định), `group` (cần group_id), `excluded`, `filtered`; mỗi trang 50 dòng, total là tổng trong phạm vi. Record 1 là dòng dữ liệu đầu tiên; line là dòng vật lý trong CSV, có thể khác khi có header/quoted newline. `result.excluded` ghi reason `missing_value/invalid_number` của từng record bị loại.

Kết quả số là object `{ "exact": "1/3", "display": "0.333333", "rounded": true }`. Đây là chuỗi để giữ độ chính xác JSON/JavaScript. Client không tự cộng lại từ display; source record IDs và phân số exact nằm trong snapshot.

## Nhận xét và retry

```json
{"request_id":"0123456789abcdef0123456789abcdef","provider":"template"}
```

Provider `template/ollama`. request_id gồm 32 ký tự hex thường, unique trong analysis. Cùng key/provider trả cùng note, cùng key khác provider trả 409. Chỉ một queued/running trên một analysis; tối đa 8 toàn app. Poll GET analysis mỗi giây khi note active, dừng sau ready/failed/interrupted.

Lựa chọn lưu `selected_fact_ids`; client resolve thành fact text của đúng analysis. Mỗi note ready có `revision`, `review_status` mặc định draft. Review chỉ nhận status `reviewed/needs_changes`, note 5–600 ký tự và revision bắt buộc; không khớp trả 409. Có thể review một note ready lịch sử, chưa có audit mọi lần sửa review.

## Thử bằng curl

```bash
curl -c /tmp/may-reports-cookies.txt -b /tmp/may-reports-cookies.txt \
  -X POST http://127.0.0.1:8017/api/samples/sales
```

Lấy dataset ID trả về, gọi analysis bằng payload trên và cùng cookie jar. `/api` trả danh sách endpoint ngắn; hợp đồng đầy đủ ở tài liệu này, chưa có OpenAPI/Swagger tự sinh.

Lỗi ứng dụng trả `{ "error": { "code": "invalid_values", "message": "..." } }`. Các mã thường gặp: 422 CSV/query/selection sai; 413 body/file/row/cell vượt trần; 404 sai scope; 409 active/quota/revision/key conflict; 429 queue đầy; 503 model unavailable/server đang dừng. Middleware/route không khớp có thể trả định dạng HTTP mặc định. JSON không nhận trường dư, body JSON tối đa 64 KiB; upload tối đa 2 MiB cộng 64 KiB form.
