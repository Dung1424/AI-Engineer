# Bài 07.05 — Checkpoint: giữ weights cùng ý nghĩa đầu vào/đầu ra

## Weights không tự giải thích mọi thứ

state_dict chứa tensor tham số và buffer được đăng ký, không tự chứa toàn bộ code kiến trúc hoặc ý nghĩa lớp. Cùng một vector 10 logits có thể bị gán sai nhãn nếu thứ tự classes đổi.

Project lưu format_version, architecture, classes, preprocessing, model_version, torch_version, selected_epoch và state_dict. Loader tạo đúng TinyCNN, kiểm tra metadata, load_state_dict strict, đưa về eval. Nó nạp CPU bằng map_location='cpu'.

## Thử lưu/nạp bằng một ảnh

Giữ một ảnh PNG, dự đoán bằng model hiện tại, lưu rồi nạp và dự đoán lại. Tensor và score cần khớp trong sai số số học phù hợp. Test của project còn so request API với cùng PredictionService offline, không chỉ kiểm tra HTTP 200.

API không nhận file checkpoint do người gọi upload. weights_only=True hạn chế những đối tượng có thể được giải tuần tự, nhưng không biến mọi file không tin cậy thành an toàn; chỉ nạp artifact có nguồn kiểm soát. Không dùng weights_only=False để chữa một file lạ không nạp được.

## Phiên bản và tái lập

Loader học tập yêu cầu đúng phiên bản torch và giao ước đã lưu, nhằm phát hiện sai môi trường sớm. Muốn chuyển phiên bản, cần chủ động kiểm tra/đóng gói lại thay vì sửa metadata để né lỗi.

Đây là inference artifact; nếu cần resume chính xác buổi train, bổ sung optimizer/RNG/scheduler và trạng thái cần thiết. Nêu rõ loại artifact để người sau không hiểu nhầm.

## Tự làm

**07.05A.** Có state_dict nhưng mất classes và preprocessing có đủ bảo đảm kết quả API mang đúng nghĩa không?

**07.05B.** weights_only=True có nghĩa được phép nạp mọi file checkpoint không rõ nguồn không?

[Lời giải theo mã 07.05](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Đóng gói đủ hợp đồng inference và kiểm tra lưu/nạp trên cùng ảnh.

[Mục lục phần](../README.md) · [Bài trước](../../07-image-project/lessons/04-read-reports-and-errors.md) · [Bài tiếp](../../08-serving-and-next-steps/lessons/01-upload-api-flow.md)
