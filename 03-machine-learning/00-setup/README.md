# Chuẩn bị môi trường cho chặng Machine Learning

Chặng này chạy bằng CPU trên Mac M1; không cần GPU, dịch vụ cloud hay API key. Đọc bài đầu trước cũng được; cài môi trường khi chuẩn bị chạy lab.

## Tạo một môi trường riêng

Mở Terminal rồi chạy từng dòng:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/03-machine-learning
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python 00-setup/check_environment.py
```

Project hỗ trợ Python 3.9–3.13. Nếu `python3 --version` nằm ngoài khoảng đó, dùng một bản Python trong khoảng này để tạo venv. Máy đang có Python 3.9.6 vẫn chạy được bộ thư viện đã kiểm chứng. scikit-learn được cố định ở 1.6.1 để đồng nhất bài học, không có nghĩa đây là phiên bản mới nhất.

`cd` chuyển tới thư mục chặng. `venv` tạo môi trường trong `.venv`, còn `source` chọn môi trường cho Terminal hiện tại. `python -m pip` cài thư viện cho chính Python đang chọn. Nâng pip trước để pip cũ của Python 3.9 cài được project theo chế độ editable.

`requirements.txt` cài cả thư viện và package `ticket_ml` từ `project/src`. Chế độ editable cho phép sửa code nguồn rồi chạy lại mà không cài lại mỗi lần. Không đổi tên package theo dấu gạch của thư mục bài học.

## Mỗi lần mở Terminal mới

Chỉ cần quay lại thư mục và kích hoạt, không tạo lại venv:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/03-machine-learning
source .venv/bin/activate
python 01-foundations/example.py
```

Môi trường của chặng Python/toán và chặng này độc lập. Khi chuyển chặng, dùng đúng `.venv` của chặng đó. Thoát môi trường bằng `deactivate`; thao tác này không xóa thư viện hoặc bài đã làm.

## Kiểm tra trước khi học

Script kiểm tra vị trí Python, phiên bản, các thư viện cần thiết, package editable và hai CSV. Nếu một mục thiếu, đọc thông báo, cài lại bằng `python -m pip install -r requirements.txt` từ thư mục chặng rồi thử lại.

Nếu `ticket-ml-train` không được nhận diện, kiểm tra đã kích hoạt venv chưa. Có thể gọi cùng chương trình bằng `python -m ticket_ml.training`. Nếu thiếu module `ticket_ml`, việc cài requirements chưa thành công hoặc Terminal đang dùng môi trường khác; không chữa bằng cách chép file hoặc sửa `sys.path` trong từng bài.

[ENVIRONMENT.md](../ENVIRONMENT.md) lưu bộ phiên bản thực tế đã chạy. File pin đầy đủ đi kèm dùng để đối chiếu/cài lại môi trường Python 3.9, không bảo đảm mọi nền tảng đều cài giống nhau.

## Chạy bài và tự kiểm tra

```bash
python 01-foundations/example.py
python check_exercises.py --module 01
```

Lần đầu checker báo `CHƯA XONG` vì `exercises.py` còn chỗ để bạn tự viết. Đó không phải lỗi cài môi trường. Đọc bài, tự viết hàm rồi chạy lại; đáp án nằm ở `solutions.py` và không thay thế bài làm.

[Về mục lục](../README.md) · [Bài đầu tiên](../01-foundations/lessons/01-what-learning-means.md)
