# Đọc code theo một yêu cầu thật

Mở giao diện và thử một lượt trước. Sau đó đọc từng điểm bên dưới; không cần đọc mọi file cùng lúc.

## 1. Bắt đầu từ nút Tìm kiếm

Trong `frontend/src/App.vue`, form gọi `search()` từ `useSearch`. `frontend/src/composables/useSearch.ts` quản lý câu tìm, cách tìm, ngưỡng, kết quả và trạng thái đang chạy. Hàm `run()` khóa thao tác đồng thời và chuyển lỗi thành thông báo.

`frontend/src/services/api.ts` gửi JSON đến `POST /api/search`. Client không gửi `owner_id` hay vector tự tính; backend dùng kho cố định `local-workspace`. Nếu server trả lỗi, client đọc `error.message` thay vì hiển thị traceback/nội dung lỗi nội bộ.

**Dừng để kiểm:** tìm request trong DevTools Network. Payload có `mode`, `query`, `asset_id`, `top_k`, `min_score`; không có khóa `owner_id`.

## 2. Theo request qua backend

Đọc `backend/src/semantic_search/main.py`: `create_app()` ghép settings, engine/session, repository, provider và service. Đây là composition root; test thay encoder ngay ở đây.

Đọc `api/middleware.py`: gắn `owner_id = "local-workspace"`, kiểm Origin và dung lượng body, gắn `X-Request-ID` và header bảo mật. Tiếp đến `api/routes.py`: schema `SearchInput` được kiểm rồi chuyển cho `SearchService.search()`.

**Dừng để kiểm:** thử gọi một trường không được khai báo, ví dụ `owner_id`, API trả 422. Đây là kiểm hợp đồng input, còn việc chống truy cập chéo nằm ở repository.

## 3. Đọc quyết định của service

Trong `services/search.py`, tìm `search()`:

1. Chọn kind từ mode; đọc trạng thái model.
2. Lấy snapshot dữ liệu/vector theo owner.
3. Chặn chỉ mục cũ hoặc model không khớp.
4. Với câu tìm: gọi encoder. Với ảnh tương tự: lấy vector ảnh nguồn và ghi ID cần loại.
5. Gọi hàm xếp hạng thuần.
6. Kiểm snapshot vẫn còn hợp lệ trước khi trả response.

Service không biết JSX/Vue hay SQL cụ thể. Nó biết các bước cần hoàn thành để use case đúng.

## 4. Đi vào model

`providers/encoder.py` tạo process bằng đúng Python của `.venv`, chuyển input qua file JSON trong thư mục tạm, đặt biến offline và đợi tối đa thời gian cấu hình. Một slot inference ngăn nhiều request HTTP cùng nạp model trong một API process.

`providers/worker.py` thực hiện thao tác. Với văn bản, xem `text_segments()` rồi `SentenceTransformer.encode()`. Với CLIP, xem `create_model_and_transforms()`, `encode_text()` và `encode_image()`. Kết quả JSON gửi lại process cha; model và RAM được giải phóng khi process kết thúc.

**Dừng để kiểm:** ngắt model hoặc làm sai bundle trong một môi trường thử, backend trả lỗi “model chưa sẵn sàng”/inference failed, không tạo một vector giả để giao diện có kết quả.

## 5. Đọc phép toán độc lập

`domain/ranking.py` chỉ cần NumPy và dữ liệu đầu vào. Hàm `normalize()` kiểm shape, số chiều, giá trị hữu hạn và norm. Hàm `rank()` lọc ảnh nguồn, tính cosine, lọc ngưỡng, giữ đoạn tốt nhất mỗi asset rồi lấy top-k.

Đọc `backend/tests/test_ranking.py` cùng lúc. Ví dụ 2 chiều cho kết quả chính xác tính tay được. Test này kiểm thuật toán; nó không chứng minh model hiểu tiếng Việt tốt.

## 6. Đọc database và chống ghi đè cũ

`repositories/models.py` mô tả bảng; `migrations/versions/0001_initial.py` tạo bảng; `database.py` tạo session và transaction. Không tạo bảng trong mỗi request.

Trong `repositories/catalog.py`:

- `add()` kiểm trùng và giới hạn trong cùng transaction với thao tác ghi.
- `snapshot()` lấy dữ liệu/vector nhất quán rồi đóng session trước khi chạy model.
- `replace_index()` kiểm lại revision, kiểm vector và thay chỉ mục trong một transaction.
- `remove()` kiểm owner/revision, xóa asset, để FK cascade xóa vector.
- `confirm_snapshot()` chặn response đã lỗi thời trong lúc tính.

Đọc test `test_index_concurrent_change_rolls_back` và `test_search_checks_revision_after_inference`. Chúng tạo thay đổi đúng lúc model đang chạy để kiểm behavior, thay vì chỉ kiểm trạng thái thuận lợi.

## 7. Quay lại giao diện

`ResultList.vue` nhận dữ liệu đã xếp hạng; không tự đoán score hoặc đổi cosine thành %. `AssetDialog.vue` hiển thị nguồn, đoạn khớp, bản nháp và lỗi ngay tại thao tác.

Nội dung nguồn dùng nội suy Vue để escape HTML. Không dùng `v-html` cho ghi chú người dùng nhập. Ảnh mở qua endpoint `/api/assets/{id}/image` từ SQLite; không có thư mục upload public tùy tiện.

## 8. Bài tự thay đổi

Thêm một lựa chọn top-k = 7 trên giao diện, xác nhận API trả tối đa 7 tài nguyên sau khi gộp đoạn. Sau đó tự thêm một case tìm vào `scripts/evaluate.py`, ghi trước kết quả liên quan bạn chấp nhận và xem model có đạt không. Đây là hai thay đổi khác nhau: một thay đổi cách hiển thị, một thay đổi cách đo chất lượng.
