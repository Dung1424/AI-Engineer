# Bài 07.02 — Golden fixture và đối chiếu số

## Một đáp án biết trước

CSV năm dòng có tổng91.45 USD, số lượng12. Các khu central24.00, north41.95, south25.50. Golden fixture bắt lỗi parse/aggregate/render trên bộ nhỏ có thể tính tay.

Nếu chỉ so report với aggregate do cùng một công thức lỗi tạo ra, cả hai có thể khớp mà vẫn sai. Cần đáp án tay hoặc cách đối chiếu độc lập ở điểm quan trọng.

## Kiểm từng yêu cầu

Schema pass không chứng minh tổng đúng. Report đẹp không chứng minh quyền đúng. API200 không chứng minh completed. Chấm input, facts, state transitions, no duplicate và budget riêng.

Fixture nhỏ không đại diện mọi CSV. Thêm case ngày sai, cột thiếu, giá không chuẩn, ID trùng và biên. Đổi currency/đơn vị phải thêm hợp đồng tương ứng.

## Assertions hữu ích

Kiểm facts và invariants thay vì chỉ hard-code toàn chuỗi report. Thay trình bày hợp lệ không nên làm mất khả năng kiểm toán; đồng thời số khớp vẫn phải gắn đúng nguồn/đơn vị.

## Một phép kiểm chưa đủ

Tổng nhóm bằng tổng chung là một bất biến tốt, nhưng nếu code nhân sai toàn bộ giá hai lần thì cả hai vẫn có thể khớp nhau. Vì vậy golden fixture giữ đáp án độc lập từ phép tính tay: 5 dòng, 12 sản phẩm, 91.45 USD và ba tổng nhóm biết trước.

Thêm test dữ liệu sai như mã đơn trùng phải dừng trước aggregate. Như vậy bạn kiểm cả số đúng khi thành công và đường chặn khi không đủ điều kiện. Khi đánh giá agent, chấm facts/quyền/đường chạy trước độ trôi chảy của câu trả lời.

## Tự làm

**07.02A.** 24.00+41.95+25.50 bằng bao nhiêu?

**07.02B.** Hai output cùng công thức có đủ kiểm chứng độc lập không?

[Lời giải theo mã 07.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Dùng fixture/invariant và đối chiếu độc lập phù hợp.

[Mục lục phần](../README.md) · [Bài trước](../../07-tracing-and-evaluation/lessons/01-events-and-audit.md) · [Bài tiếp](../../07-tracing-and-evaluation/lessons/03-fault-injection.md)
