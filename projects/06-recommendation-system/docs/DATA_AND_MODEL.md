# Dữ liệu mẫu và recipe model

## 1. Dữ liệu đến từ đâu?

Toàn bộ do người viết repo tự tạo để học, không thu thập lịch sử cá nhân thật. Catalog là 24 nội dung ngắn bằng tiếng Việt, thuộc 6 chủ đề: Python/backend, toán, Machine Learning, Computer Vision, LLM và workflow. Thời lượng/độ khó là metadata minh họa, không phải số đo đọc thực tế.

| File | Nội dung |
| --- | --- |
| `backend/data/catalog.json` | ID, tiêu đề, mô tả, chủ đề, tags và body đọc thử |
| `backend/data/community_events.csv` | user_id mẫu, item_id, view/like và occurred_at UTC |
| `backend/data/dataset.json` | Nhãn synthetic, seed 4062026, cutoff và danh sách item mới |

Quá trình tạo tương tác có seed cố định: mỗi hồ sơ chọn một chủ đề chính và một chủ đề phụ; lấy các item “ấm” thuộc hai nhóm, thêm một mục khám phá, rồi tạo 1–2 tương tác tương lai với item chưa xem. Có 72 hồ sơ, tổng 480 sự kiện. Mỗi chủ đề có một item bị giữ ngoài train cộng đồng, tổng 6 cold items.

Cách tạo khiến sở thích liên quan khá mạnh tới metadata chủ đề. Vì thế content-based có lợi thế trong bộ mẫu này. Số liệu giúp quan sát cơ chế, không đại diện hành vi người dùng thật. Dataset CSV đã được lưu để lần chạy khác dùng chính cùng dữ liệu, không tạo lại ngẫu nhiên mỗi request.

## 2. Chia thời gian

Mốc toàn cục **2026-02-01T00:00:00Z**:

- Trước mốc: **348** sự kiện của 72 hồ sơ để fit cộng đồng và popularity.
- Từ mốc trở đi: **132** sự kiện tương lai để đánh giá.
- Metadata 24 item giả định đã có trước mốc; 6 item không có tương tác train vẫn có metadata.

Không fit collaborative/popularity bằng toàn bộ CSV rồi mới giấu vài ô lúc chấm. Test tự động sửa các sự kiện tương lai và kiểm ma trận/count/fingerprint build vẫn giữ nguyên.

## 3. Recipe cụ thể

Feature text gồm `title`, `description`, `category_label`, `tags × 3`. Body đọc thử không đi vào TF-IDF. Cấu hình scikit-learn: word n-grams `(1,2)`, `strip_accents="unicode"`, `sublinear_tf=True`, chuẩn hóa L2 mặc định. Đây không có tokenizer tách từ tiếng Việt chuyên biệt.

Cộng đồng: pandas pivot user–item, view = 1, like = 4, lấy max khi lặp; item cosine; shrink bằng `cooccurrence/(cooccurrence+3)`; cặp dưới 2 người bằng 0; diagonal bằng 0. Popularity đếm user duy nhất, chia cho count lớn nhất.

Hồ sơ online dùng chính sách khác với bảng cộng đồng: tối đa 3 lượt xem đóng góp, thích thêm 4, ẩn làm 0. Đây là lựa chọn baseline được khai báo, không phải các hằng số tối ưu phổ quát.

Recipe ID ở `providers/dataset.py`: `tfidf-word12-tags3-itemcos-maxfeedback-shrink3-v1`. Fingerprint tính từ recipe, catalog, tương tác train đã chuẩn hóa và cutoff; sự kiện tương lai không đi vào fingerprint model. Khi đổi thuật toán/chính sách build, phải đổi recipe ID.

## 4. Build và phục vụ

```bash
cd backend
.venv/bin/recommendation build-model
```

Artifact tại `runtime/model.json`, gồm payload và checksum. Nó bị loại khỏi Git, cùng database, `.venv`, node_modules và các báo cáo runtime. Mỗi máy có thể dựng lại từ dữ liệu nguồn và lock.

API nạp model một lần và giữ ma trận chỉ đọc. Nếu thay catalog hoặc artifact khi API đã mở, cần restart để toàn bộ dependency dùng cùng phiên bản. `scripts/dev.py` tự build trước mỗi phiên chạy local.

## 5. Đổi dữ liệu của bạn sau này

Đầu tiên giữ hợp đồng ID, loại sự kiện và timestamp. Xác định thời điểm một item thực sự có thể được gợi ý; nếu chưa xuất hiện ở mốc đánh giá thì không được lén dùng metadata tương lai. Phân biệt viewed/liked với exposure: không tương tác không đồng nghĩa không thích.

Repo hiện chưa nhận upload dataset hoặc gộp lịch sử từ nhiều người dùng thật. Không chỉ thay CSV rồi coi mọi chính sách và kết quả đánh giá ở đây vẫn đúng cho nghiệp vụ khác.

## Tài liệu gốc

- [scikit-learn 1.6: TfidfVectorizer](https://scikit-learn.org/1.6/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html)
- [scikit-learn 1.6: cosine_similarity](https://scikit-learn.org/1.6/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html)
- [pandas: pivot_table](https://pandas.pydata.org/docs/reference/api/pandas.pivot_table.html)
- [Implicit: các mô hình item–item nearest neighbours](https://benfred.github.io/implicit/api/models/cpu/knn.html)

Repo tự triển khai item–item bằng NumPy/scikit-learn để người học đọc công thức; không cài thư viện Implicit, ALS hay model deep learning.
