# Công nghệ và Ollama tùy chọn

## Phần chạy được không cần model

Go `net/http` nhận API; `encoding/csv` parse; `math/big.Rat` tính; SQLite qua `database/sql` + `modernc.org/sqlite` v1.64.0 lưu dữ liệu. go.mod hiện yêu cầu Go >=1.26 theo dependency; go.sum giữ checksum, không tắt GOSUMDB để cài cho nhanh. Vue có package-lock và dùng npm ci.

Mẫu nhận xét là thuật toán chọn fact theo thứ tự xác định, **không phải LLM**. Nó dùng Go dựng câu từ kết quả và chạy được offline sau khi dependency đã cài. Chưa dùng framework Eino trong bản hiện tại.

Nguồn chính thức: [Go CSV](https://pkg.go.dev/encoding/csv), [Go big.Rat](https://pkg.go.dev/math/big#Rat), [driver SQLite](https://pkg.go.dev/modernc.org/sqlite@v1.64.0), [database/sql](https://pkg.go.dev/database/sql). Tính toán exact không tự bảo đảm query đúng ý nghĩa nghiệp vụ.

## Bật adapter Ollama

Cài/mở Ollama từ [nguồn chính thức](https://ollama.com/download), tải model:

```bash
ollama pull qwen2.5:1.5b
ollama list
```

Nếu chưa có ứng dụng chạy service, dùng `ollama serve` trong Terminal khác; không mở hai service cùng cổng 11434. Repo mặc định gọi HTTP loopback, không dùng cloud API. Sau khi model sẵn sàng, tải lại thư viện trên UI để cập nhật trạng thái.

Adapter dùng GET `/api/tags` tìm đúng tên/digest, POST `/api/generate` với JSON schema, stream false, temperature 0, num_ctx 8192, num_predict 256, keep_alive 0. Không theo redirect, không lấy proxy từ môi trường, chỉ nhận URL HTTP loopback. Không nhận URL model từ request của người dùng.

Schema chỉ có `selected_fact_ids`: 1–4 ID đã biết, không trùng, không trường dư. Validator kiểm lại sau HTTP; kiểm digest trước/sau, output done, không bị cắt do length; trần response 128 KiB. Ngân sách context theo byte UTF-8 có dự phòng, không phải tokenizer model chính xác; quá dài sẽ từ chối, không cắt source. Nhãn nhóm quá dài có thể làm adapter từ chối; dùng mẫu xác định.

Nguồn giao thức: [Generate API](https://docs.ollama.com/api/generate), [Structured outputs](https://docs.ollama.com/capabilities/structured-outputs).

**Phạm vi thực tế:** lần kiểm 09/12/2026, API báo Ollama/model chưa sẵn sàng. Không chạy inference thật, không tải thêm model hoặc thay cấu hình thư mục người dùng. Test adapter dùng HTTP giả lập và có ghi riêng trong đánh giá. Không coi JSON mock là bằng chứng model hiểu tốt bảng dữ liệu.

## Biến môi trường

Go đọc biến môi trường của process, **không tự đọc file .env**. `backend/.env.example` chỉ làm mẫu cấu hình. Mặc định:

| Biến | Giá trị |
| --- | --- |
| `REPORT_DATABASE_PATH` | `runtime/reports.sqlite3`, tương đối với cwd backend |
| `REPORT_OLLAMA_URL` | `http://127.0.0.1:11434` |
| `REPORT_OLLAMA_MODEL` | `qwen2.5:1.5b` |
| `REPORT_ALLOWED_ORIGINS` | Danh sách local, script tự đặt theo cổng |

Ví dụ đổi model trong Terminal trước khi chạy:

```bash
export REPORT_OLLAMA_MODEL=qwen2.5:1.5b
python3 scripts/dev.py
```

Worker có deadline 90 giây, HTTP model 75 giây; request status 1 giây. Server dừng cancel job; lỗi model giữ nguyên analysis và các note cũ. Chỉ một API process/worker trên DB, chưa distributed queue hoặc GPU pipeline.
