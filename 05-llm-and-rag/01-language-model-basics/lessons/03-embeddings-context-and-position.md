# Bài 01.03 — Embedding, vị trí và context

## Tra một vector cho một ID

Bảng embedding [vocabulary,dimension] đổi ID thành vector. Vocabulary=5, dimension=3 có 15 phần tử trong bảng học độc lập. E[2]=[0.2,−0.1,0.7] là một hàng; chuỗi ba ID thành ma trận [3,3], batch hai chuỗi cùng dài thành [2,3,3].

Thứ tự “chó cắn người” khác “người cắn chó”. Transformer cần cơ chế vị trí theo kiến trúc; tiny LM của bài dùng cộng position embedding học được, còn model khác có thể dùng cơ chế như rotary.

## Context không phải weights

Weights được học khi train. Context gồm những gì app gửi trong lần suy luận: prompt, lịch sử, câu hỏi và tài liệu. Đưa PDF vào prompt không tự fine-tune model. Lịch sử thường do app lưu rồi chọn phần gửi lại.

Cửa sổ minh họa 4096 token, cần 500 đầu ra và 600 hướng dẫn/câu hỏi/lịch sử thì còn 2996 trước overhead khác. Đây không phải cấu hình của mọi model. Giới hạn ký tự của project không thay phép đếm token chính xác.

## Hai embedding dễ lẫn

Token embedding trong LLM và vector toàn câu/tài liệu để retrieval không tự cùng giao ước. Với search cần model/pooling/normalization phù hợp, không tùy ý lấy một token vector làm embedding của cả tài liệu.

## Tự làm

**01.03A.** Bảng vocabulary 100, dimension 8 có bao nhiêu phần tử?

**01.03B.** Đưa tài liệu mới vào context có tự cập nhật weights không?

[Lời giải theo mã 01.03](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được ID→vector và tách context khỏi trạng thái đã học.

[Mục lục phần](../README.md) · [Bài trước](../../01-language-model-basics/lessons/02-tokenization-and-ids.md) · [Bài tiếp](../../01-language-model-basics/lessons/04-pretraining-fine-tuning-and-rag.md)
