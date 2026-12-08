# Tài liệu gốc để đối chiếu cách triển khai

Đã đối chiếu ngày 08/12/2026. Các nguồn mô tả thư viện, không chứng minh độ chính xác trên tài liệu của repo.

| Chủ đề | Nguồn chính thức | Dùng trong repo |
| --- | --- | --- |
| Trích text PDF | [pypdf: Extract Text, 6.1.1](https://pypdf.readthedocs.io/en/6.1.1/user/extract-text.html) | Phân biệt PDF có chữ/scan, giới hạn content stream, hạn chế vị trí và bố cục |
| PaddleOCR Python API | [PaddleOCR 3.3.2 OCR pipeline](https://www.paddleocr.ai/v3.3.2/en/version3.x/pipeline_usage/OCR.html) | `PaddleOCR`, `predict`, `rec_texts`, `rec_scores`, `rec_boxes` |
| Cài engine CPU | [PaddleOCR 3.3.2 Installation](https://www.paddleocr.ai/v3.3.2/en/version3.x/installation.html) | PaddlePaddle và OCR là hai dependency riêng; chọn theo môi trường |
| API upload | [FastAPI UploadFile](https://fastapi.tiangolo.com/tutorial/request-files/) | Multipart và giới hạn ở server |
| Migration | [Alembic tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) | Migration chạy trước server |
| Transaction SQLite | [SQLite transactions](https://www.sqlite.org/lang_transaction.html) | Kiểm revision cùng transaction ghi ngắn |
| Tiền chính xác | [Python decimal](https://docs.python.org/3/library/decimal.html) | Không dùng float cho kiểm phép cộng VND |

Ứng dụng dùng **baseline có quy tắc**, không triển khai PP-StructureV3, Document AI cloud hoặc LLM extraction. Adapter OCR trả chữ/điểm/tọa độ; baseline và người dùng chịu trách nhiệm tiếp theo trong luồng dữ liệu.
