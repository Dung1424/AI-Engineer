# Chuẩn bị môi trường chặng 6

Bạn cần Python 3.9–3.13 và kiến thức hàm, dict, JSON, exception từ chặng 1. Core chạy cục bộ bằng CPU, không cần GPU, API key, model hay Ollama. Mỗi chặng dùng một `.venv` riêng để tránh lệch thư viện.

## Cài lần đầu trên macOS

Nếu đang dùng venv chặng trước, gõ `deactivate` trước. Mở Terminal và chạy từng dòng:

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/06-tools-and-workflows
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python 00-setup/check_environment.py
```

`venv` tạo môi trường; `activate` đưa Python của môi trường lên trước trong PATH; `python -m pip` cài thư viện cho đúng Python đang dùng. `requirements.txt` cài project ở chế độ editable: sửa code trong `project/src` có hiệu lực khi chạy lại. Phải đứng trong thư mục chặng khi cài file này.

## Mỗi lần học lại

```bash
cd /Users/dangtiendung/Downloads/AI-Engineer/06-tools-and-workflows
source .venv/bin/activate
python 01-tools-and-workflows/example.py
```

Thoát môi trường bằng `deactivate`; không xóa project. Nếu báo thiếu `report_flow`, kiểm `python -m pip --version` rồi cài lại requirements bằng Python đang kích hoạt. Không cần `sudo pip`.

## Lần chạy đầu nên thấy gì?

Lab 01 in `Float: 0.30000000000000004`, `Decimal từ chuỗi: 0.3` và dòng A001 `20.20 USD`. Đây là lý do phép tính tiền dùng `Decimal` từ chuỗi đầu vào.

```bash
python project/demo.py
python -m report_flow.agent_demo
python -m pytest project/tests -q
```

Demo báo cáo có `status=completed`, `aggregate.total=91.45`; agent mặc định có `mode=scripted_tool_demo`. Tests hiện có 28 ca. Các lab dùng database tạm; demo ghi vào `outputs/report-capstone/`, có thể tạo lại từ dữ liệu mẫu.

Muốn tái tạo phiên bản đã kiểm trên Python 3.9/macOS arm64, dùng `requirements-verified-py39.txt` thay requirements thường trong venv mới. Đây là bản chụp một môi trường; không bảo đảm cùng wheels cho mọi hệ điều hành/Python. Xem [ENVIRONMENT.md](../ENVIRONMENT.md).

[Buổi học đầu tiên](../START_HERE.md) · [Mục lục](../README.md)
