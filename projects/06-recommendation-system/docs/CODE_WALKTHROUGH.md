# Đọc code theo một lần bấm Yêu thích

## 1. Nhìn UI trước

Mở một bài rồi thích nó. Bộ đếm thay đổi, item biến mất khỏi gợi ý, nhưng vẫn có trong catalog và “Sở thích & hoạt động”. Đây là một sự thay đổi trạng thái thật được lưu vào SQLite, không phải frontend chỉ đổi màu nút.

Trong `frontend/src/components/ResourceCard.vue`, nút thích phát event riêng với nút đọc. `App.vue` chuyển thành ý định `action: "like", item_id, value: true/false`.

## 2. Composable và API client

`frontend/src/composables/useRecommendations.ts` thêm revision hiện tại và request ID, khóa thao tác xung đột rồi gọi API. Nó chưa tự sửa điểm/thứ hạng; sau ghi thành công mới tải lại hồ sơ và gợi ý.

`frontend/src/services/api.ts` gửi JSON tới `POST /api/feedback`, kèm cookie cùng origin. Lỗi giữ cả code và HTTP status để composable biết retry cùng mã hay yêu cầu tải hồ sơ mới. Đọc test retry: mất phản hồi phải gửi lại **cùng mã**, không tạo thêm một ý định view mới.

## 3. Biên backend

Trong `backend/src/recommendation/main.py`, tìm `create_app()`: nơi ghép settings, repository, dataset và service. Middleware tạo/đọc phiên, kiểm Host/Origin/body, gắn request ID. Schema strict không cho thêm `owner_id` hay gửi value kiểu chuỗi.

`api/routes.py` chỉ chuyển request đã kiểm cho service. Bài toán owner do backend xác định, không tin một ID người dùng tùy ý từ trình duyệt.

## 4. Service đến transaction

`services/recommendations.py::feedback()` kiểm item có trong catalog, mở rộng preset nếu cần rồi gọi repository. `repositories/profiles.py::mutate()` làm các bước sau trong một transaction:

1. Tìm/tạo profile của owner.
2. Kiểm request từng được xử lý chưa và hash ý định có khớp không.
3. Với request mới, kiểm revision và quota.
4. Dùng `domain/profile.py::apply_change()` để tính trạng thái mới.
5. Nếu thực sự đổi trạng thái thì tăng revision; ghi event và commit.

Đọc test `test_duplicate_retry_after_later_write_is_safe`: một yêu cầu cũ gửi lại sau thao tác khác vẫn không tăng view lần hai. Test reset cũng kiểm retry reset cũ không xóa trạng thái mới.

## 5. Lấy gợi ý mới

`RecommendationService.recommendations()` lấy snapshot rồi gọi `domain/ranking.py::recommend()`. Theo thứ tự: trọng số hồ sơ → lọc ứng viên → điểm content/CF/popularity → fallback hoặc active weights → cộng điểm → xếp hạng/top-k → bằng chứng.

Hãy tính một dòng bằng tay từ `components`, `active_weights`, `contributions`. Tổng đóng góp phải bằng score. Lý do không được nói một nguồn đóng góp trong khi điểm nguồn đó bằng 0.

Sau tính, `confirm_revision()` kiểm hồ sơ không đổi trong khoảng xử lý. Nếu đổi thì trả 409. Đọc test `test_snapshot_rechecked_after_scoring` để thấy tình huống bị xen ngang thật sự được tạo ra.

## 6. Model có từ đâu?

Đọc `providers/dataset.py` để thấy mốc thời gian được áp dụng **trước** fit. Đọc `providers/model.py::fit_model()` để theo pandas pivot và cosine; `save_model()/load_model()` cho biết artifact được ghi/nạp thế nào.

Lệnh build nằm trong `cli.py`; script dev gọi nó trước lúc mở API. `scripts/evaluate.py` dùng cùng domain ranking cho bốn phương pháp, không viết một thuật toán chấm điểm khác với serving.

## 7. Quay lại phần giải thích

`ResourceCard.vue` hiển thị reason và bảng đóng góp; `ResourceDialog.vue` đọc nguồn mẫu; `ActivityPanel.vue` quản lý trạng thái thích/ẩn và nhật ký. Nội dung được escape bởi Vue.

Giao diện chỉ mở phần đã có bằng chứng trong response. Cộng đồng ở đây là tập mẫu cố định, không lấy hồ sơ riêng của phiên khác để tạo lời giải thích.

## 8. Tự thử thay đổi có mục tiêu

Thay trọng số thích từ 4 sang 2 trong **hồ sơ online**, dự đoán trước thay đổi thứ hạng trên một hồ sơ hỗn hợp. Cập nhật test công thức và tài liệu. Việc này không tự đổi trọng số bảng cộng đồng trong build; muốn đổi cả hai cần xác định rõ và build lại đúng recipe.

Sau đó dùng tập phát triển để so sánh; giữ tập test riêng. Đừng chọn trọng số chỉ vì một thẻ bạn thích tình cờ đứng đầu.
