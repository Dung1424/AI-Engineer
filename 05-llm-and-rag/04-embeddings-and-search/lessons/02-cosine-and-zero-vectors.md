# Bài 04.02 — Cosine, normalization và score

## Tự tính hướng vector

Cosine(u,v)=dot/(norm(u)*norm(v)) khi hai norm khác 0. [1,0] với [1,1] cho 1/√2≈0.7071; với [0,1] cho 0. Nhân một vector với 10 không đổi cosine nếu chiều hướng giữ nguyên.

Khi cả hai vector L2-normalized, cosine bằng dot. Metric/normalization cần lưu cùng index, không đoán mọi vector store có chung default.

## Zero vector là trường hợp riêng

Vector 0 không có hướng nên công thức chia 0 không xác định. Thư viện có thể dùng quy ước; ứng dụng phải hiểu. Adapter embedding của project từ chối zero/non-finite vector; query TF-IDF toàn từ lạ không có hit dương.

Cosine 0.8 không phải xác suất câu trả lời đúng 80%. Threshold tùy model/corpus/query. Đổi embedding backend làm phân bố score đổi; không lấy ngưỡng lexical cũ rồi coi tương đương.

## Áp dụng

Lab dùng vector hai chiều tự đặt để hiểu hình học, không tuyên bố chúng là embedding ngôn ngữ đã học. Khi xem retrieval report, đọc cả ID/text và câu hỏi để biết score đang tương ứng sự liên quan nào.

## Tự làm

**04.02A.** Cosine [1,0] và [0,1] bằng gì?

**04.02B.** Score 0.8 có nghĩa câu trả lời chắc đúng 80% không?

[Lời giải theo mã 04.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tính được cosine và không nhầm similarity với confidence.

[Mục lục phần](../README.md) · [Bài trước](../../04-embeddings-and-search/lessons/01-tfidf-as-a-baseline.md) · [Bài tiếp](../../04-embeddings-and-search/lessons/03-semantic-model-and-vector-space.md)
