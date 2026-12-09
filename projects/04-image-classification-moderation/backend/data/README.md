# Ảnh mẫu và nguồn

`samples/flower.jpg` và `samples/architecture.jpg` là ảnh mẫu đi kèm scikit-learn. Ảnh kiến trúc có tên gốc `china.jpg`. Bản ghi giấy phép và attribution upstream được giữ nguyên tại [ATTRIBUTION.txt](samples/ATTRIBUTION.txt).

- Ảnh kiến trúc: [nguồn Flickr danielbuechele](https://www.flickr.com/photos/danielbuechele/6061409035/).
- Ảnh hoa: [nguồn Flickr vultilion](https://www.flickr.com/photos/vultilion/6056698931/).
- Giấy phép được upstream ghi: [Creative Commons Attribution 2.0](https://creativecommons.org/licenses/by/2.0/).

`dark-flower.jpg` là bản giảm sáng 0,13 lần; `blurred-flower.jpg` là bản Gaussian blur bán kính 12, đều phái sinh từ ảnh hoa. Các biến đổi do script [prepare_samples.py](../../scripts/prepare_samples.py) thực hiện để thử tín hiệu chất lượng. Không sửa dự đoán model, không dùng các biến thể như dữ liệu test độc lập khi đánh giá accuracy.

Đây là ảnh cảnh vật/cây hoa để thử workflow. Không có bộ ảnh NSFW hoặc bạo lực; repo chưa được đánh giá tự động kiểm duyệt các loại nội dung đó.
