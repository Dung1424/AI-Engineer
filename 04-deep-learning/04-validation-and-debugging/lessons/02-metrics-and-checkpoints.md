# Bài 04.02 — Chọn checkpoint bằng validation, giữ test cho cuối

## Một epoch là một ứng viên

Giả sử validation loss sau 4 epoch là [0.8,0.5,0.6,0.7]. Theo quy tắc chọn loss thấp nhất, giữ weights của epoch 2, không phải luôn dùng epoch cuối. Lịch sử vẫn lưu cả bốn epoch để bạn hiểu quá trình.

Sao chép state_dict ở thời điểm tốt nhất cần giữ bản độc lập. Một biến chỉ tham chiếu trạng thái đang sống có thể thay đổi theo các bước train sau. Project clone/deepcopy trạng thái tốt nhất, khôi phục nó rồi mới chấm test.

## Metric không chỉ một con số

Với 10 lớp, accuracy đếm tổng tỷ lệ đúng. Macro F1 lấy trung bình F1 của từng lớp, nên cần xem cả support khi diễn giải lớp ít mẫu. Confusion matrix có hàng là nhãn thật, cột là nhãn dự đoán trong project. Ghi rõ thứ tự nhãn 0–9.

Validation loss là tiêu chí lựa chọn được khai báo. Có thể chọn bằng macro F1 nếu hợp mục tiêu, nhưng không đổi tiêu chí sau khi nhìn test để chọn phương án mình thích.

## Inference checkpoint khác resume checkpoint

Để suy luận cần kiến trúc, state_dict, preprocessing và ánh xạ lớp. Để tiếp tục chính xác buổi train thường còn cần optimizer/scheduler state, epoch và RNG state, cùng trạng thái sampler nếu cần. Project lưu artifact inference, không hứa resume bit-for-bit.

Early stopping có thể dừng khi validation không cải thiện theo patience. Nó dùng validation như một phần quá trình chọn, không dùng test loss từng epoch để quyết định dừng.

## Tự làm

**04.02A.** Validation loss [0.8,0.5,0.6,0.7] chọn epoch nào?

**04.02B.** Chỉ lưu weights có đủ để tiếp tục chính xác trạng thái Adam bị ngắt không?

[Lời giải theo mã 04.02](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Chọn và lưu đúng trạng thái tốt nhất, phân biệt inference với resume.

[Mục lục phần](../README.md) · [Bài trước](../../04-validation-and-debugging/lessons/01-train-eval-and-inference.md) · [Bài tiếp](../../04-validation-and-debugging/lessons/03-debug-with-one-batch.md)
