# AI Path — Không gian học AI Engineer

Giao diện Vue cho bộ học hiện có: tổng quan sáu chặng, đọc bài, viết và chạy code, kiểm bài tập, xem đáp án, tìm kiếm, ghi chú và theo dõi tiến độ. Nội dung được đọc từ các thư mục chặng gốc và các repo; không viết lại hoặc thay thế kiến thức bằng bản tóm tắt.

## Chạy trên máy

Cần Node.js từ 22.12, npm và Python 3.9–3.12. Tại thư mục này:

```bash
npm ci
npm run setup:lab
npm run start:local
```

Mở [http://127.0.0.1:5176/](http://127.0.0.1:5176/). `start:local` tạo lại nội dung rồi chạy server nền độc lập; đóng Terminal hoặc kết thúc phiên lệnh vẫn tiếp tục học được. Gọi lại khi server đang chạy chỉ báo địa chỉ, không tạo thêm process. Cổng cố định 5176, chỉ bind `127.0.0.1`; không tự tắt ứng dụng khác nếu cổng đã dùng.

`setup:lab` chỉ cần chạy lần đầu hoặc khi cập nhật thư viện. Lệnh tạo môi trường riêng ở `runtime/python`, cài NumPy, pandas, scikit-learn, PyTorch, torchvision, matplotlib và thư viện phục vụ ví dụ API; sau đó nạp trước thư viện để lần chạy đầu không chậm vì tạo cache. Cần mạng khi cài, có thể mất vài phút và dùng vài GB ổ đĩa. Không cần kích hoạt venv thủ công để bấm chạy trên web. Máy đã cài xong có thể học các ví dụ dùng dữ liệu mẫu mà không gọi dịch vụ AI ngoài.

Kiểm tra bằng `npm run status:local`, dừng server do lệnh này quản lý bằng `npm run stop:local`. Log nằm trong `runtime/local-server.log`, được bỏ qua bởi Git. Sau khi khởi động lại máy cần chạy `npm run start:local` lại; chưa cài tự khởi động cùng macOS.

Khi phát triển vẫn có thể dùng `npm run dev` chạy ở Terminal và giữ Terminal mở; Ctrl+C sẽ dừng server đó. Không chạy đồng thời hai cách trên cổng 5176.

Nếu trang đã mở nhưng khi chuyển bài/code/tìm kiếm báo mất kết nối, kiểm tra server bằng lệnh status. Server dừng thì chạy start, sau đó bấm **Thử tải lại nội dung** trong bài hoặc tải lại trang. Ghi chú/tiến độ vẫn nằm trên trình duyệt; không cần xóa dữ liệu trình duyệt hoặc chạy backend các repo để đọc tài liệu.

## Cách dùng để học

1. Chọn một chặng từ trang Tổng quan hoặc thanh điều hướng. Mở hướng dẫn môi trường trước khi chạy code.
2. Đọc lần lượt từng bài. Mục lục bên phải giúp tìm lại phần cần ôn; màn hình nhỏ ưu tiên không gian đọc.
3. Mở **Thực hành & đáp án**, chọn `example.py` để sửa thử và bấm **Chạy code**. Chọn `exercises.py`, viết phần TODO rồi bấm **Kiểm tra bài làm**. Đáp án vẫn mở bằng thao tác riêng để có thời gian tự làm trước.
4. Mở **Ghi chú của tôi**, viết điều vừa hiểu; ghi chú lưu tự động trên trình duyệt. Nút đánh dấu ở đầu bài giữ bài để đọc lại.
5. Tự đánh dấu hoàn thành sau khi hiểu và làm được ví dụ. Dùng Bài trước/Bài tiếp theo hoặc Học tiếp từ trang Tổng quan.

Mỗi trang của sáu chặng có **một thanh Bài trước / Bài tiếp theo** ở đầu, giữ vị trí khi cuộn và dùng chung cho tab đọc, thực hành, ghi chú. Các dòng điều hướng riêng trong Markdown được bỏ khỏi bản hiển thị web để tránh lặp; file gốc vẫn giữ nguyên để đọc ngoài app. Trang mở riêng file code/tài liệu của phần có thêm **Về bài học**; các file cùng phần đi theo bài bạn vừa đọc. Mục lục ở giữa thanh giúp quay lại toàn chặng. Tài liệu chuẩn bị dẫn đến bài đầu, bài cuối dẫn sang chặng kế; cuối chặng 6 dẫn về mục lục để ôn tập. Chuyển bài không tự đánh dấu hoàn thành.

Tìm kiếm toàn văn bằng nút trên thanh đầu trang hoặc **Cmd+K / Ctrl+K**, hỗ trợ từ khóa không dấu. **Thư viện** chứa bài học, workbook, đáp án đầy đủ, nguồn tham khảo, dữ liệu, hình và mã nguồn. **Dự án thực hành** mở trang khám phá riêng của từng repo.

### Khám phá 10 dự án

Bấm **Khám phá dự án** hoặc tên repo trong danh sách để mở `/projects/:projectId`. Trang này có giao diện riêng với năm mục, thay vì đưa thẳng vào bài đọc README:

| Mục | Cách dùng |
| --- | --- |
| Mục đích dự án | Hiểu ai dùng, đầu vào, kết quả và một tình huống xuyên suốt |
| Luồng hoạt động | Chọn luồng chuẩn bị/sử dụng, bấm từng bước để xem input, xử lý, output, lý do và nhánh lỗi; mở đúng file phụ trách |
| Kiến trúc & code | Chọn lớp trong danh sách để xem trách nhiệm và mở file liên quan; repo 01 có kiến trúc đích theo kế hoạch và tách rõ code hiện tại/file cần tạo |
| Kế hoạch triển khai / Dữ liệu & AI | Repo 01 hiển thị các mốc M0–M7, công việc và điều kiện hoàn thành; các repo chưa có kế hoạch riêng vẫn giữ phần dữ liệu và AI |
| Chạy thử & tự kiểm | Mở lệnh cài đặt, thực hiện các tình huống có điều cần quan sát; tự mở phần giải thích và tra triệu chứng lỗi |

Nội dung được biên soạn riêng theo code và tài liệu từng repo, lưu tại `src/data/project-guides.json`; cấu trúc ở `src/types/project-guide.ts`. Đây là hướng dẫn giải thích, không phải trạng thái model live, không tự gọi API hay khởi động các repo. Khi backend một repo đổi luồng/schema, cập nhật phần hướng dẫn tương ứng và chạy kiểm thử liên kết nguồn.

Sau khi thêm hoặc sửa tài liệu, chạy `npm run content` rồi tải lại trang đang đọc. Server phát triển cần theo dõi `public/content` để nhận file mới; không bỏ thư mục này khỏi watcher, nếu không liên kết có thể mở nhầm HTML của app thay vì nội dung tài liệu.

Riêng repo 01, tab **Kế hoạch triển khai** (`?section=plan`) thay tab **Dữ liệu & AI**; URL cũ `?section=data` được chuyển sang kế hoạch. Mốc, điều kiện hoàn thành, phạm vi, sơ đồ và trách nhiệm các lớp lấy từ `projects/01-customer-support-chatbot/docs/IMPLEMENTATION_PLAN.md` mỗi lần chạy `npm run content` (cũng chạy trước dev/build/test). `src/data/project-code-map.json` chỉ bổ sung đường dẫn và ghi chú để đối chiếu code; file hiện có được kiểm theo mục lục để mở trong app, file chưa tạo được ghi rõ và không sinh liên kết hỏng. Kết quả dựng nằm trong `src/generated/`, được bỏ qua khi commit và tái tạo từ nguồn. Kiến trúc này là thiết kế đích; mục **Luồng hoạt động** tiếp tục giải thích code hiện có.

Trang dự án có tab riêng trên thanh **Đang mở**. Đổi mục khám phá dùng query của URL, có thể tải lại hoặc mở trực tiếp; không tạo thêm một tab ứng dụng cho mỗi mục. Khi mở file code/tài liệu, nút quay lại và liên kết bên phải dẫn về đúng trang dự án. README, kiến trúc, hợp đồng API và đánh giá gốc vẫn mở được để đọc sâu hơn.

Repo 01 đã đồng bộ nội dung đến M5: bốn luồng bot có nguồn, mua hàng/quản trị, khách–nhân viên và đồng bộ lịch sử. Bài thực hành có kiểm không gọi AI khi hỗ trợ, claim/retry, chặn bot muộn và giữ vị trí cuộn. Bản đồ code dẫn đến route staff, TicketRepository, migration 0005 và các phần frontend hiện có. Tab kế hoạch hiển thị trạng thái và báo cáo M5; M6/M7 vẫn chưa hoàn tất. Kết quả model thật ở M4/M5 được phân biệt với test tất định và nghiệm thu độc lập còn lại.

Phần Luồng hoạt động của repo 01 được viết như bài giải thích liền mạch cho từng tình huống. Thuật ngữ được giải nghĩa ngay trong đoạn kể khi xuất hiện, không tách thành bảng từ vựng hoặc các ô đầu vào/đầu ra. Người học đọc từ thao tác khách đến cách backend xử lý và kết quả; code cùng sơ đồ để mở thêm khi muốn đối chiếu.

Trong **Kiến trúc & code**, mỗi repo có sơ đồ khối và mũi tên riêng thể hiện API, service, xử lý/model, repository và database. Mục **Luồng hoạt động** có sơ đồ tương ứng với từng luồng, thể hiện cả nhánh điều kiện, chờ duyệt hoặc vòng lặp. Bộ sơ đồ code hiện tại nằm ở `src/data/project-diagrams.json`; riêng kiến trúc đích repo 01 lấy trực tiếp từ tài liệu kế hoạch như trên. Chọn **Phóng to**, dùng nút +/− hoặc **Vừa khung**; giữ chuột kéo hoặc cuộn để xem nhánh, nhấn Escape để đóng khung lớn. Các sơ đồ không biểu diễn tác vụ đang chạy trực tiếp.

Thanh **Đang mở** dưới đầu trang giữ các trang/bài học đã mở để chuyển qua lại nhanh. Bấm tên để chuyển, **×** để đóng; nút cuối thanh chỉ giữ tab hiện tại. Đóng tab đang xem sẽ chuyển về tab bên trái (hoặc bên phải nếu không có tab bên trái). Danh sách tối đa 40 tab lưu trong `sessionStorage`, còn khi tải lại trang trong cùng phiên trình duyệt; các cửa sổ trình duyệt quản lý danh sách riêng. Đóng tab không xóa ghi chú hay tiến độ.

## Viết và chạy ngay trong bài

Có ba lối vào cùng trình soạn thảo: tab **Thực hành & đáp án**, trang mở file mã nguồn và nút **Viết & chạy thử** trên ví dụ trong bài đọc. Code có số dòng, tô màu, thụt dòng và phím **Cmd/Ctrl+Enter** để chạy. Lệnh trong khối Bash/Terminal vẫn làm theo hướng dẫn môi trường của từng dự án.

| Nội dung | Cách thực hành |
| --- | --- |
| Python trong cả sáu chặng | Chạy bằng Python thật trên máy, có sẵn thư viện dữ liệu/ML/DL |
| `exercises.py`, `matrix_exercises.py`, `loss_exercises.py` | Kiểm bằng bộ tự kiểm của chặng; lỗi ghi rõ ở khu vực kết quả |
| Ví dụ Python trong bài đọc | Mở khung thực hành, sửa rồi chạy; biểu thức cuối có thể hiện giá trị |
| JavaScript, TypeScript | Chạy trong Node; TypeScript được chuyển sang JavaScript, không kiểm kiểu toàn dự án và không có DOM trình duyệt |
| SQL | SQLite tạm trong từng lần chạy; kết quả truy vấn hiện tối đa 100 dòng |
| HTML, CSS | Xem trước trong khung riêng, không thực thi script hoặc tải tài nguyên mạng |
| JSON | Kiểm cú pháp và định dạng kết quả ngay trên trình duyệt |
| File khác | Có thể soạn và tải bản của mình; ứng dụng nhiều file như Vue/FastAPI vẫn khởi động theo README của repo |

**Chạy code** thực thi nội dung đang viết. Một file chỉ định nghĩa hàm có thể kết thúc mà chưa in gì; thêm lời gọi hàm/`print()` để quan sát, hoặc dùng **Kiểm tra bài làm** để kiểm hợp đồng hàm. Chạy thành công không đồng nghĩa bài tập đã đúng. Kiểm bài cũng không tự đánh dấu đã hiểu lý thuyết.

Kết quả nằm ngay dưới trình soạn thảo: log, lỗi Python, thời gian chạy, mã thoát và ảnh/biểu đồ. Matplotlib dùng backend không mở cửa sổ; `plt.show()` hoặc biểu đồ còn mở khi chương trình kết thúc được lưu thành ảnh và hiện trong bài. Các file CSV/JSON/TXT/Markdown vừa tạo cũng có bản xem nội dung giới hạn.

Mở **Đầu vào & thời gian** để điền dữ liệu cho `input()` theo từng dòng, tham số Python như `--epochs 3` và giới hạn 10/30/60 giây. Có nút **Dừng chạy**. Mỗi phiên trình duyệt chạy một tác vụ, toàn server tối đa hai; vòng lặp vô hạn bị dừng theo thời gian. Log tối đa 100 KB; hiện tối đa 8 file kết quả, mỗi file tối đa 2 MB. Đây là môi trường cho bài học nhỏ, không dành cho huấn luyện dài hoặc mở server HTTP thường trực.

### Bản nháp và bản nguồn

Code đang viết được tự lưu trên trình duyệt theo từng đường dẫn; chuyển bài hoặc tải lại trang vẫn khôi phục. Mở cùng file từ trang mã nguồn hoặc tab thực hành dùng chung bản nháp. Ví dụ trong bài có bản nháp riêng. Dùng **Tải bài làm** để giữ file của mình; **Code gốc** khôi phục mẫu sau khi xác nhận. Bản xuất tiến độ trong Sổ tay chưa bao gồm bản nháp code, nên tải riêng những bài cần giữ lâu dài.

Khi chạy, server tạo bản sao nguồn và dữ liệu cần thiết tại `runtime/lab/` theo phiên, rồi ghi nội dung bạn gửi vào bản sao. Những file kết quả của lần trước còn trong bản sao để tiếp tục học. Các ví dụ phục vụ model dùng artifact mẫu đã có của giáo trình; nếu cài repo mới hoàn toàn thì cần chạy bước tạo model/index theo README chặng trước. Bản sao được tạo lần đầu; cập nhật bài gốc không tự ghi đè workspace đang học. Để học lại với nguồn mới, dừng server, di chuyển thư mục `runtime/lab` thành bản sao lưu rồi khởi động lại; bản nháp trình duyệt vẫn giữ để đối chiếu.

Trạng thái lần chạy giữ trong bộ nhớ server khoảng 30 phút và được dọn khi có yêu cầu chạy mới; khởi động lại server sẽ mất trạng thái này. Workspace không tự xóa theo thời gian. Mất phản hồi lúc gửi thì dùng **Xác nhận lần chạy cũ**: app gửi lại cùng mã để không tạo hai lần chạy cho cùng yêu cầu. Nếu sửa code sau lần chạy, kết quả cũ được ghi chú rõ để tránh nhầm.

### Phạm vi thực thi local

Code chạy bằng quyền tài khoản đang mở AI Path trên máy, có thể đọc/ghi file và gọi mạng nếu bạn viết code làm vậy. Bản sao thực hành **không phải sandbox của hệ điều hành**; chỉ chạy code bạn tin cậy. Không đưa server này lên Internet hoặc dùng làm dịch vụ cho người khác. Server chỉ nghe loopback, kiểm Host/Origin/token và tách phiên bằng cookie; process không kế thừa các biến môi trường chứa khóa của Terminal. Không có giới hạn RAM hoặc dung lượng đĩa cho code người học.

Python ở repo thực hành dùng venv riêng của repo nếu đã có; việc chạy một file không tự dựng cả backend/frontend, cấp API key hoặc mở các dịch vụ phụ thuộc. Sáu chặng học dùng môi trường chung đã chuẩn bị ở trên.

**Kiến thức mở rộng** là mục riêng cho các tài liệu trong `docs/`: bản đồ model, cách hệ thống AI hoạt động, sổ tay thuật ngữ, lộ trình tham khảo và cẩm nang Word. Bài Markdown mở đọc trực tiếp với mục lục, lưu bài và ghi chú; bản Word có nút tải về. Các tài liệu này không nằm trong mẫu số tiến độ bài học. Khi mở tài liệu từ tìm kiếm hoặc sổ tay, nút quay lại vẫn dẫn về mục Kiến thức mở rộng.

## Nội dung gốc và cập nhật

`scripts/build-content.mjs` duyệt sáu thư mục chặng, `projects/`, `docs/`, README gốc và hướng dẫn này. Script chỉ đọc các loại file được cho phép và tạo bản web vào `public/content/`. Bản tạo được bỏ khỏi Git; `npm run dev`, `npm run build` và `npm test` đều tạo lại từ nguồn.

Khi sửa Markdown/code/hình gốc trong lúc server vẫn chạy, chạy `npm run content` trong Terminal khác rồi tải lại trang để đọc bản mới. Sửa code Vue/CSS được Vite cập nhật trực tiếp. Khi bắt đầu một phiên học, chỉ cần `npm run dev` là có bộ nội dung mới nhất.

Sáu chặng hiện có **186 bài học chính**: Python 7, toán 34, ML 41, DL 40, LLM/RAG 32 và tools/workflows 32. Số tài liệu và file hiển thị trên giao diện được tính từ nguồn mỗi lần tạo mục lục. README của phần, workbook, ghi chú đọc sâu và code không bị tính thêm vào mẫu số bài học.

File nguồn được giữ nguyên bytes khi sao chép. Liên kết tương đối được chuyển sang trình đọc trong ứng dụng; ảnh, bảng, code tô màu, công thức KaTeX và sơ đồ Mermaid được hiển thị riêng. Code bài học có thể chạy ngay trong trang; các ứng dụng đầy đủ vẫn có hướng dẫn khởi động riêng.

## Tiến độ và bản sao

Ghi chú, bài đã lưu, bài đã hoàn thành, bài mở gần nhất và cỡ chữ lưu ở `localStorage` của origin đang dùng. Xóa dữ liệu trình duyệt, dùng trình duyệt khác hoặc đổi `127.0.0.1` sang `localhost` có thể tạo một bộ tiến độ riêng. Không có tài khoản hoặc đồng bộ máy chủ trong bản này.

Các tab cùng origin nhận cập nhật tiến độ qua sự kiện storage. Khi lưu, ứng dụng ghép phần thay đổi với dữ liệu mới nhất để việc mở bài ở tab cũ không ghi đè ghi chú của tab khác. Nếu cùng sửa một ghi chú, bản lưu sau được dùng; đây không phải trình soạn thảo cộng tác thời gian thực.

Trong **Sổ tay**, chọn **Xuất bản sao** để tải JSON. **Nhập bản sao** kiểm phiên bản/đường dẫn và ghép tiến độ, giữ ghi chú đang có nếu trùng bài. File nhập tối đa 1 MiB; ghi chú tối đa 8.000 ký tự/bài. Nội dung ghi chú được hiển thị như văn bản, không thực thi HTML.

## Các lớp code

| Thư mục | Trách nhiệm |
| --- | --- |
| `scripts/` | Đọc nguồn, lập mục lục/search index và sao chép nội dung tĩnh |
| `server/runner.ts` | API local: xác thực origin/phiên, tiếp nhận lần chạy, quản lý process và kết quả |
| `server/python_worker.py` | Nạp môi trường bài, chạy Python/SQL, kiểm bài và lưu biểu đồ |
| `src/services/` | Tải nội dung, tìm kiếm, phân giải liên kết và render Markdown |
| `src/composables/` | Quy tắc tiến độ, ghi chú, bookmark và nhập/lưu trạng thái |
| `src/views/` | Tổng quan, chặng, bài đọc, thư viện, project và sổ tay |
| `src/components/` | Các phần giao diện dùng lại, Markdown, code/đáp án, tìm kiếm |
| `src/components/code-lab/` | Trình soạn thảo CodeMirror, bản nháp và giao diện thực thi |

Router và các trang được tách để tải theo nhu cầu. Chỉ tải chỉ mục toàn văn khi mở tìm kiếm; Mermaid chỉ được nạp khi trang có sơ đồ. Markdown tắt raw HTML, KaTeX tắt trust và Mermaid dùng chế độ strict. Bộ duyệt nguồn bỏ qua `node_modules`, venv, runtime/database, output, cache, model và các file ẩn; không sao chép `.env`.

## Kiểm tra và build

```bash
npm test
npm run build
```

Build tạo `dist/`. Có thể thử bản build bằng `npm run preview` sau khi dừng server dev trên cùng cổng. Dependency cố định theo `package-lock.json`; `node_modules`, cache, `dist` và `public/content` được ignore.

UI giúp tiếp cận đầy đủ nội dung đã có trong repo; đánh dấu hoàn thành là tự ghi nhận, không phải chấm điểm hay chứng nhận năng lực. Chất lượng kiến thức và phạm vi model của từng chặng/project vẫn theo tài liệu gốc.

`python3 scripts/verify-lab.py` kiểm thực thi qua HTTP với cookie riêng khi AI Path đang mở: chạy ví dụ và dùng lời giải tham chiếu để kiểm mọi file bài tập của sáu chặng. Script kiểm hash để chắc file bài tập gốc không đổi; không dùng bản nháp của người học. Báo cáo nằm ở `runtime/lab-verification.json`. Đây là kiểm thử hạ tầng chạy code, không ghi nhận bạn đã làm bài.

## Kết quả kiểm tra bản đầu

Ngày **08/12/2026**, Node 26.0.0/npm 11.12.1 trên macOS arm64: **32 tests đạt**, TypeScript và Vite build đạt. Kiểm tra tự động gồm đủ 186 bài, toàn bộ file tĩnh khớp bytes nguồn, liên kết/ảnh nội bộ có trong mục lục, render toàn bộ Markdown, toán/code/HTML, tìm kiếm, mở đáp án, lưu/nhập tiến độ, ghép thay đổi giữa các tab, mục Kiến thức mở rộng và mở/đóng/khôi phục tab điều hướng.

Đã kiểm tra trên trình duyệt desktop và viewport mobile **390×844**: mục lục chặng, bài đọc có ảnh, tìm kiếm không dấu, công thức KaTeX, sơ đồ Mermaid, xem code và mở đúng lời giải theo mã bài. Trang tổng quan/bài đọc/thực hành đã thử không tràn ngang; console không ghi nhận lỗi JavaScript tại lần kiểm cuối. Mermaid được tải riêng khi cần; Vite vẫn có cảnh báo kích thước một số chunk của thư viện sơ đồ.

## Kiểm tra phần thực hành trên web — 10/12/2026

**60 tests đạt**, gồm kiểm bài của sáu chặng, giữ file gốc, stdin, biểu thức Python, SQLite, JavaScript/TypeScript, biểu đồ, hủy process, timeout, giới hạn log, chống gửi trùng, bản nháp và phục hồi sau lỗi mạng. Kiểm riêng qua HTTP: **88/88 ví dụ và lời giải tham chiếu chạy đạt**, yêu cầu sai Host/Origin/token bị từ chối và phiên khác không đọc được kết quả của nhau.

Trình duyệt đã thử viết/sửa bài, kiểm TODO báo chưa xong, sửa đúng thì đạt, tải lại vẫn còn bản nháp, mở ví dụ từ bài đọc và hiển thị biểu đồ matplotlib. Bố cục thực hành và biểu đồ đã thử tại 390×844, không tràn ngang.
