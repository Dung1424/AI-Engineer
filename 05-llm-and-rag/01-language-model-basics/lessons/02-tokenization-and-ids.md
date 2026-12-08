# Bài 01.02 — Token, ký tự, byte và token ID

## Văn bản phải đổi thành số

Tokenizer dùng vocabulary và quy tắc cụ thể để chuyển text thành token IDs. Một từ có thể thành nhiều token. Dấu cách, tiếng Việt, số hoặc code ảnh hưởng cách tách. ID là chỉ số tra bảng, không là điểm ngữ nghĩa có thứ tự.

Tokenizer ký tự minh họa {a:0,b:1,c:2} đổi “cab” thành [2,0,1]. Tokenizer subword có thể gộp những mảnh lớn hơn. Không lấy cách tách tự đặt này để đếm context model pretrained.

## Ba đơn vị khác nhau

“á” thường là một ký tự Unicode nhưng hai byte UTF-8. Byte-tokenizer minh họa sẽ có hai đơn vị; tokenizer model thật có thể khác. `len(text)` không là số token chính xác. Cắt giữa chuỗi byte có thể làm không giải mã được.

Lab dùng encode/decode UTF-8 để có ví dụ kiểm chứng được. Với pretrained, phải giữ đúng tokenizer và chat template; cùng text đưa qua tokenizer khác có thể thành IDs khác dù shape vẫn hợp lệ.

## Khi cần đếm

Tính context/cost bằng tokenizer đúng model hoặc token usage provider trả. “Một token bằng bốn ký tự” chỉ là ước lượng trong vài ngữ cảnh, không phải luật cho tiếng Việt. Ghi model/tokenizer/version khi báo số đo.

## Tự làm

**01.02A.** len("á") có luôn là số token LLM dùng không?

**01.02B.** ID 100 có nghĩa gấp đôi ID 50 về ngữ nghĩa không?

[Lời giải theo mã 01.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Không nhầm các đơn vị và biết phải dùng đúng tokenizer.

[Mục lục phần](../README.md) · [Bài trước](../../01-language-model-basics/lessons/01-what-a-language-model-learns.md) · [Bài tiếp](../../01-language-model-basics/lessons/03-embeddings-context-and-position.md)
