# AI Path — Không gian học AI Engineer

Giao diện Vue cho bộ học hiện có: tổng quan sáu chặng, mục lục theo phần, đọc bài, xem code/đáp án, tìm kiếm, ghi chú, đánh dấu và tiến độ tự học. Nội dung được đọc từ các thư mục chặng gốc và các repo; không viết lại hoặc thay thế kiến thức bằng bản tóm tắt.

## Chạy trên máy

Cần Node.js từ 22.12 và npm. Tại thư mục này:

```bash
npm ci
npm run dev
```

Mở [http://127.0.0.1:5176/](http://127.0.0.1:5176/). Nhấn Ctrl+C trong Terminal để dừng. Cổng cố định 5176, chỉ bind `127.0.0.1`; không tự tắt ứng dụng khác nếu cổng đã dùng.

## Cách dùng để học

1. Chọn một chặng từ trang Tổng quan hoặc thanh điều hướng. Mở hướng dẫn môi trường trước khi chạy code.
2. Đọc lần lượt từng bài. Mục lục bên phải giúp tìm lại phần cần ôn; màn hình nhỏ ưu tiên không gian đọc.
3. Mở **Thực hành & đáp án** để xem các file Python của phần. Đáp án được mở bằng thao tác riêng để có thời gian tự làm trước.
4. Mở **Ghi chú của tôi**, viết điều vừa hiểu; ghi chú lưu tự động trên trình duyệt. Nút đánh dấu ở đầu bài giữ bài để đọc lại.
5. Tự đánh dấu hoàn thành sau khi hiểu và làm được ví dụ. Dùng Bài trước/Bài tiếp theo hoặc Học tiếp từ trang Tổng quan.

Tìm kiếm toàn văn bằng nút trên thanh đầu trang hoặc **Cmd+K / Ctrl+K**, hỗ trợ từ khóa không dấu. **Thư viện** chứa bài học, workbook, đáp án đầy đủ, nguồn tham khảo, dữ liệu, hình và mã nguồn. **Dự án thực hành** liên kết hướng dẫn và kiến trúc của các project đã có.

Thanh **Đang mở** dưới đầu trang giữ các trang/bài học đã mở để chuyển qua lại nhanh. Bấm tên để chuyển, **×** để đóng; nút cuối thanh chỉ giữ tab hiện tại. Đóng tab đang xem sẽ chuyển về tab bên trái (hoặc bên phải nếu không có tab bên trái). Danh sách tối đa 40 tab lưu trong `sessionStorage`, còn khi tải lại trang trong cùng phiên trình duyệt; các cửa sổ trình duyệt quản lý danh sách riêng. Đóng tab không xóa ghi chú hay tiến độ.

**Kiến thức mở rộng** là mục riêng cho các tài liệu trong `docs/`: bản đồ model, cách hệ thống AI hoạt động, sổ tay thuật ngữ, lộ trình tham khảo và cẩm nang Word. Bài Markdown mở đọc trực tiếp với mục lục, lưu bài và ghi chú; bản Word có nút tải về. Các tài liệu này không nằm trong mẫu số tiến độ bài học. Khi mở tài liệu từ tìm kiếm hoặc sổ tay, nút quay lại vẫn dẫn về mục Kiến thức mở rộng.

## Nội dung gốc và cập nhật

`scripts/build-content.mjs` duyệt sáu thư mục chặng, `projects/`, `docs/`, README gốc và hướng dẫn này. Script chỉ đọc các loại file được cho phép và tạo bản web vào `public/content/`. Bản tạo được bỏ khỏi Git; `npm run dev`, `npm run build` và `npm test` đều tạo lại từ nguồn.

Khi sửa Markdown/code/hình gốc trong lúc server vẫn chạy, chạy `npm run content` trong Terminal khác rồi tải lại trang để đọc bản mới. Sửa code Vue/CSS được Vite cập nhật trực tiếp. Khi bắt đầu một phiên học, chỉ cần `npm run dev` là có bộ nội dung mới nhất.

Sáu chặng hiện có **186 bài học chính**: Python 7, toán 34, ML 41, DL 40, LLM/RAG 32 và tools/workflows 32. Số tài liệu và file hiển thị trên giao diện được tính từ nguồn mỗi lần tạo mục lục. README của phần, workbook, ghi chú đọc sâu và code không bị tính thêm vào mẫu số bài học.

File nguồn được giữ nguyên bytes khi sao chép. Liên kết tương đối được chuyển sang trình đọc trong ứng dụng; ảnh, bảng, code tô màu, công thức KaTeX và sơ đồ Mermaid được hiển thị riêng. Python, API và các project vẫn chạy theo hướng dẫn trên Terminal; trang học không thực thi code Python.

## Tiến độ và bản sao

Ghi chú, bài đã lưu, bài đã hoàn thành, bài mở gần nhất và cỡ chữ lưu ở `localStorage` của origin đang dùng. Xóa dữ liệu trình duyệt, dùng trình duyệt khác hoặc đổi `127.0.0.1` sang `localhost` có thể tạo một bộ tiến độ riêng. Không có tài khoản hoặc đồng bộ máy chủ trong bản này.

Các tab cùng origin nhận cập nhật tiến độ qua sự kiện storage. Khi lưu, ứng dụng ghép phần thay đổi với dữ liệu mới nhất để việc mở bài ở tab cũ không ghi đè ghi chú của tab khác. Nếu cùng sửa một ghi chú, bản lưu sau được dùng; đây không phải trình soạn thảo cộng tác thời gian thực.

Trong **Sổ tay**, chọn **Xuất bản sao** để tải JSON. **Nhập bản sao** kiểm phiên bản/đường dẫn và ghép tiến độ, giữ ghi chú đang có nếu trùng bài. File nhập tối đa 1 MiB; ghi chú tối đa 8.000 ký tự/bài. Nội dung ghi chú được hiển thị như văn bản, không thực thi HTML.

## Các lớp code

| Thư mục | Trách nhiệm |
| --- | --- |
| `scripts/` | Đọc nguồn, lập mục lục/search index và sao chép nội dung tĩnh |
| `src/services/` | Tải nội dung, tìm kiếm, phân giải liên kết và render Markdown |
| `src/composables/` | Quy tắc tiến độ, ghi chú, bookmark và nhập/lưu trạng thái |
| `src/views/` | Tổng quan, chặng, bài đọc, thư viện, project và sổ tay |
| `src/components/` | Các phần giao diện dùng lại, Markdown, code/đáp án, tìm kiếm |

Router và các trang được tách để tải theo nhu cầu. Chỉ tải chỉ mục toàn văn khi mở tìm kiếm; Mermaid chỉ được nạp khi trang có sơ đồ. Markdown tắt raw HTML, KaTeX tắt trust và Mermaid dùng chế độ strict. Bộ duyệt nguồn bỏ qua `node_modules`, venv, runtime/database, output, cache, model và các file ẩn; không sao chép `.env`.

## Kiểm tra và build

```bash
npm test
npm run build
```

Build tạo `dist/`. Có thể thử bản build bằng `npm run preview` sau khi dừng server dev trên cùng cổng. Dependency cố định theo `package-lock.json`; `node_modules`, cache, `dist` và `public/content` được ignore.

UI giúp tiếp cận đầy đủ nội dung đã có trong repo; đánh dấu hoàn thành là tự ghi nhận, không phải chấm điểm hay chứng nhận năng lực. Chất lượng kiến thức và phạm vi model của từng chặng/project vẫn theo tài liệu gốc.

## Kết quả kiểm tra bản đầu

Ngày **08/12/2026**, Node 26.0.0/npm 11.12.1 trên macOS arm64: **32 tests đạt**, TypeScript và Vite build đạt. Kiểm tra tự động gồm đủ 186 bài, toàn bộ file tĩnh khớp bytes nguồn, liên kết/ảnh nội bộ có trong mục lục, render toàn bộ Markdown, toán/code/HTML, tìm kiếm, mở đáp án, lưu/nhập tiến độ, ghép thay đổi giữa các tab, mục Kiến thức mở rộng và mở/đóng/khôi phục tab điều hướng.

Đã kiểm tra trên trình duyệt desktop và viewport mobile **390×844**: mục lục chặng, bài đọc có ảnh, tìm kiếm không dấu, công thức KaTeX, sơ đồ Mermaid, xem code và mở đúng lời giải theo mã bài. Trang tổng quan/bài đọc/thực hành đã thử không tràn ngang; console không ghi nhận lỗi JavaScript tại lần kiểm cuối. Mermaid được tải riêng khi cần; Vite vẫn có cảnh báo kích thước một số chunk của thư viện sơ đồ.
