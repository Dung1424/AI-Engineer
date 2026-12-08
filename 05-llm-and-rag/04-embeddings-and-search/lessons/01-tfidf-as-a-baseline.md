# Bài 04.01 — Baseline lexical TF-IDF

## Tìm theo dấu hiệu từ/ngram

TF-IDF biểu diễn văn bản theo từ/ngram và mức phổ biến trong corpus. Từ xuất hiện khắp nơi thường ít phân biệt hơn theo công thức IDF đã chọn. Vocabulary/IDF được fit khi lập index; query chỉ transform bằng cùng giao ước.

Với công thức smooth sklearn: idf=ln((1+n)/(1+df))+1. n=3, df=3 cho 1; df=1 cho ln(2)+1≈1.693. TF và L2 normalization cũng ảnh hưởng score.

## Giới hạn cần nhìn thấy

“Phí thẻ” thường giúp tìm đoạn có đúng cụm đó. “Chi phí làm thành viên” có thể cùng ý nhưng khác từ nên xếp kém. Không gọi TF-IDF là learned semantic embedding.

Project dùng unigram/bigram, lowercase và strip_accents unicode. Từ hoàn toàn chưa có trong vocabulary có thể tạo query vector 0 và không có hit dương. Không fit lại query để che hiện tượng đó.

## Áp dụng

Giữ lexical baseline khi thử embeddings để biết model mới cải thiện câu đồng nghĩa hay chỉ thêm chi phí. Mã riêng/tên sản phẩm/từ khóa chính xác vẫn có thể hợp lexical hoặc hybrid. Không phải mọi retrieval đều cần vector model lớn.

## Tự làm

**04.01A.** df=n thì smooth idf theo công thức nêu bằng bao nhiêu?

**04.01B.** Có nên fit vectorizer bằng mỗi query không?

[Lời giải theo mã 04.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Dùng TF-IDF làm mốc so và nêu đúng giới hạn lexical.

[Mục lục phần](../README.md) · [Bài trước](../../03-model-calls-and-prompts/lessons/04-timeouts-cost-and-logs.md) · [Bài tiếp](../../04-embeddings-and-search/lessons/02-cosine-and-zero-vectors.md)
