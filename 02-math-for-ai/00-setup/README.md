# Bài 00 Chuẩn bị học toán bằng Python

Chặng này có môi trường `.venv` riêng trong thư mục `02-math-for-ai`. Các bài được viết cho Python 3.9 trở lên. NumPy giúp đối chiếu phép tính, Matplotlib giúp xuất đồ thị để đọc lại.

Mở Terminal, chạy lần lượt:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/02-math-for-ai
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python 00-setup/check_environment.py
```

Tạo và cài gói một lần. Mỗi buổi học mới, chỉ cần vào thư mục chặng và `source .venv/bin/activate`. Kiểm tra đường dẫn Python có `.venv`, NumPy và Matplotlib có phiên bản được in ra.

Đồ thị được lưu thành file PNG để mở xem, không yêu cầu bật cửa sổ vẽ trên Mac. Sáu hình minh họa đã có trong `figures/`; có thể dựng lại bằng `python build_visuals.py` sau khi cài thư viện.

Chuẩn bị thêm giấy/bút hoặc một file ghi chú. Với mỗi ví dụ, viết đầu vào và dự đoán kết quả trước khi chạy. Khi sai, ghi phép tính bị nhầm; đó là cách biết mình đang hiểu bước nào.

Đọc và tính tay phần 01 trước khi cài thư viện cũng được. Bắt đầu ở [01.01 Số, đơn vị và tỷ lệ](../01-algebra-and-functions/lessons/01-numbers-and-ratios.md). Gặp ký hiệu chưa rõ thì tra [SYMBOLS.md](../SYMBOLS.md).
