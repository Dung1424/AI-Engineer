# Nguồn dữ liệu mẫu

## Ghi chú

`backend/data/samples/notes.json` có 8 đoạn tự viết để học retrieval: đổi trả, giao hàng, tài khoản, thanh toán, bảo hành, cây cảnh, kiến trúc và Python. Đây là tình huống giả định phục vụ học; không phải chính sách của một cửa hàng thật.

## Ảnh

| File | Nguồn | Cách dùng |
| --- | --- | --- |
| `flower.jpg` | Ảnh mẫu flower của scikit-learn; nguồn Flickr trong ATTRIBUTION.txt | Ảnh hoa gốc |
| `architecture.jpg` | Ảnh mẫu china của scikit-learn; nguồn Flickr trong ATTRIBUTION.txt | Đổi tên file để người học dễ nhận biết |
| `blurred-flower.jpg` | Bản Gaussian blur radius 12 đã có trong repo 04, từ cùng ảnh flower | Đối chứng ảnh tương tự; không phải ảnh độc lập |
| `astronaut.png` | NASA/Eileen Collins qua scikit-image v0.26.0 | Thêm chủ thể khác để thử truy xuất |

Hai ảnh scikit-learn được phân phối với attribution **CC BY 2.0**; giữ nguyên nội dung upstream ở `backend/data/samples/ATTRIBUTION.txt`, gồm link ảnh và giấy phép. Bản mờ giữ cùng nguồn, có ghi thao tác biến đổi trong bảng trên. Nguồn Flickr:

- [Kiến trúc](https://www.flickr.com/photos/danielbuechele/6061409035/)
- [Hoa](https://www.flickr.com/photos/vultilion/6056698931/)
- [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/)

Ảnh astronaut được [tài liệu scikit-image](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.astronaut) mô tả là ảnh từ NASA Great Images, public domain. File lấy từ [scikit-image v0.26.0](https://github.com/scikit-image/scikit-image/blob/v0.26.0/src/skimage/data/astronaut.png). Giữ ảnh cho mục đích minh họa học tập, không hàm ý NASA hay người trong ảnh bảo trợ ứng dụng.

Khi thêm bộ mẫu, backend xử lý các ảnh qua cùng bước sanitization như ảnh tải lên. Không có vector viết tay hoặc kết quả được gán sẵn. Ảnh hoa gốc và ảnh mờ có quan hệ trực tiếp, nên một lần tìm đúng cặp này chỉ là kiểm luồng hoạt động, không chứng minh khả năng tổng quát trên ảnh mới.
