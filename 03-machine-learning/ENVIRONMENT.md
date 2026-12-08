# Môi trường và kết quả đối chiếu

Đã chạy trên macOS arm64 với Python **3.9.6**, ngày **07/12/2026**. Dùng môi trường riêng để kiểm chứng; bạn tạo `.venv` trong chặng theo [00-setup](00-setup/README.md), không cần sử dụng đường dẫn môi trường tạm của người biên soạn.

| Thành phần | Phiên bản đã chạy |
| --- | --- |
| NumPy | 2.0.2 |
| pandas | 2.3.3 |
| scikit-learn | 1.6.1 |
| SciPy | 1.13.1 |
| joblib | 1.5.3 |
| Matplotlib | 3.9.4 |
| FastAPI | 0.128.8 |
| Pydantic | 2.13.5 |
| Uvicorn | 0.39.0 |
| HTTPX | 0.28.1 |
| pytest | 8.4.2 |

`requirements.txt` cài project editable và các khoảng phiên bản khai báo trong `pyproject.toml`, riêng scikit-learn cố định ở 1.6.1. [requirements-verified-py39.txt](requirements-verified-py39.txt) ghi đầy đủ phiên bản thư viện của lần đối chiếu để có thể tái tạo gần hơn trên môi trường tương ứng:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements-verified-py39.txt
```

Chạy từ thư mục chặng trong một venv riêng. File pin này là bản ghi của Python 3.9/macOS arm64; một bản Python/OS khác có thể cần phiên bản phụ thuộc khác. Nó không chứa đường dẫn máy cá nhân hoặc một package project chưa xuất bản trên PyPI. Sau khi cài luôn chạy `python 00-setup/check_environment.py` và test project. Không gọi bộ phiên bản này là mới nhất.

## Lần chạy project đối chiếu

Với CSV đi kèm, seed 42 và giao thức đã mô tả trong [project](project/README.md):

| Mục | Giá trị quan sát |
| --- | --- |
| Số hàng train / validation / test | 576 / 192 / 192 |
| Họ model được chọn bằng CV train | Logistic regression |
| Threshold được chọn trên validation | 0.40 |
| AP trên test | 0.8336 |
| AP baseline trên cùng test | 0.3698 |
| F1 trên test | 0.7015 |
| Số mẫu test sai | 40 |

Các giá trị làm tròn dùng để đối chiếu thao tác, không phải mục tiêu bắt model khác phải đạt. CSV hoàn toàn giả lập, có nhiễu nhãn; đây không phải đo lường chất lượng trên khách hàng thật. Báo cáo JSON lưu đầy đủ hơn, bao gồm hash dữ liệu, cấu hình và phiên bản của lần chạy.

Đã kiểm tra **23 test project**: hợp đồng CSV, tập chia, preprocessing, tách test khỏi lựa chọn, metadata artifact, đầu vào API, model thiếu và API khớp dự đoán offline. Bộ đáp án code đạt **8/8 phần**. Bài của người học vẫn giữ các chỗ tự viết; kết quả tham khảo không đánh dấu tiến độ cho bạn.
