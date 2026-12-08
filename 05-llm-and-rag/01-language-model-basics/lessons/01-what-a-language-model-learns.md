# Bài 01.01 — Language model học gì, khác ứng dụng chat thế nào

## Từ phân loại ảnh sang dự đoán token

CNN chặng trước cho điểm mười chữ số. Một causal language model cho điểm những token có thể xuất hiện tiếp theo dựa vào phần chuỗi được phép nhìn. Vocabulary có thể lớn, nhưng đầu ra tại một vị trí vẫn là vector logits rồi phân bố token.

Sau “Hôm nay trời”, bộ ứng viên minh họa [nắng,mưa,bàn] có xác suất [0.5,0.4,0.1]. Chọn “nắng” rồi đưa chuỗi đã thêm token vào bước sinh kế tiếp. Đây là số tự đặt để hiểu cơ chế, không phải số đo của LLM thật.

## Model và ứng dụng là hai tầng

Ứng dụng chat còn có prompt, lịch sử, giao diện, retrieval và tools. Trọng số model không phải database luôn cập nhật. Câu trôi chảy có thể sai sự thật; xác suất token cao không là điểm xác nhận nguồn.

Vì vậy hãy tách công việc: code tính tổng CSV có kiểm chứng, retrieval tìm đoạn tài liệu, model có thể diễn đạt kết quả. Không giao mọi bước cho một lần sinh văn bản rồi đánh giá bằng độ tự nhiên.

## Mục tiêu chặng này

Bạn sẽ học token/embedding/attention bằng số nhỏ, đọc cách gọi model, rồi xây hỏi đáp tài liệu có nguồn. Project offline dùng tìm kiếm/trích đoạn rõ tên; adapter model thật là một chế độ khác và cần model sẵn sàng.

## Tự làm

**01.01A.** Câu trôi chảy có chắc đúng sự thật không?

**01.01B.** Ứng dụng chat có chỉ gồm weights không?

[Lời giải theo mã 01.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Tách được model, dự đoán token và hệ thống bao quanh.

[Mục lục phần](../README.md) · [Bài tiếp](../../01-language-model-basics/lessons/02-tokenization-and-ids.md)
