# Đọc code theo luồng

1. README.md: mục đích, chạy cả frontend/backend và sử dụng.
2. frontend/src/App.vue → KnowledgeWorkspace.vue → composables: tài khoản, kho và câu hỏi.
3. api/auth_routes.py → services/auth.py → repositories/auth.py: phiên và quyền.
4. services/library.py → parsing.py → chunking.py → repositories/library.py: nhập và phiên bản.
5. services/indexing.py → providers/cloudflare.py → repositories/indexes.py: vector và công bố.
6. services/answering.py → retrieval.py → CloudflareGenerator → repositories/questions.py: câu hỏi đến kết quả.
7. domain/schemas.py: hợp đồng input và output; tests: điều kiện quyền, nguồn và concurrency.
8. docs/IMPLEMENTATION_PLAN.md: tiến độ, điều kiện hoàn thành và phần còn thiếu.

Trên app học, mục đích được kể bằng ngôn ngữ sản phẩm; luồng hoạt động ở một trang liên tục; kiến trúc trình bày hệ thống, thư mục rồi từng lớp; Chạy dự án tập trung lệnh chạy/dừng.
