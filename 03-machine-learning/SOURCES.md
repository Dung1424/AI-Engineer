# Nguồn chính thức và cách dùng

Cách chia 41 bài và các ví dụ tiếng Việt là phần biên soạn cho lộ trình này. Dùng các nguồn sau để đối chiếu khái niệm/API, không cần học trọn mọi nguồn cùng lúc.

| Nguồn | Dùng cho |
| --- | --- |
| [INRIA scikit-learn MOOC: mục lục](https://inria.github.io/scikit-learn-mooc/toc.html) | Dữ liệu, pipeline, model, validation và metric theo một khóa nền tảng. |
| [scikit-learn 1.6 Getting Started](https://scikit-learn.org/1.6/getting_started.html) | Giao ước fit/predict và hệ sinh thái estimator. |
| [Common pitfalls](https://scikit-learn.org/1.6/common_pitfalls.html) | Preprocessing nhất quán và rò rỉ dữ liệu. |
| [Cross-validation](https://scikit-learn.org/1.6/modules/cross_validation.html) | Các cách chia, nhóm/thời gian và score qua fold. |
| [Metrics](https://scikit-learn.org/1.6/modules/model_evaluation.html) | Định nghĩa metric, averaging và scorer. |
| [Threshold](https://scikit-learn.org/1.6/modules/classification_threshold.html) | Tách model xác suất/score với quyết định và chọn threshold. |
| [Model persistence](https://scikit-learn.org/1.6/model_persistence.html) | Bundle, môi trường tương thích và điều kiện tin cậy khi load joblib. |
| [User guide](https://scikit-learn.org/1.6/user_guide.html) | Hồi quy, cây/ensemble, KNN, SVM, NB, clustering và PCA. |
| [FastAPI lifespan](https://fastapi.tiangolo.com/advanced/events/) | Nạp model khi khởi động, giữ route mỏng. |
| [Pydantic strict mode](https://docs.pydantic.dev/latest/concepts/strict_mode/) | Giao ước request có kiểm soát kiểu và miền giá trị. |

Code cố định scikit-learn 1.6.1 để tương thích môi trường Python 3.9 đang dùng và có bộ đối chiếu riêng, không gọi đây là phiên bản mới nhất. Khi đổi bộ thư viện, chạy lại test và đối chiếu tài liệu đúng phiên bản. Mốc đủ dùng trong từng bài là hướng dẫn học thực hành cho người học này, không phải chứng nhận chung của ngành.
