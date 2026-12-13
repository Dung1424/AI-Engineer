"""Chính sách fixture chỉ nạp khi gọi seed-demo; không dùng làm nguồn runtime."""

POLICIES = [
    {
        "id": "shipping",
        "title": "Giao hàng",
        "content": "Mây Store giao hàng tiêu chuẩn trong 2–4 ngày làm việc sau khi xác nhận đơn. Phí giao hàng 30.000đ; miễn phí cho đơn từ 500.000đ. Thời gian thực tế phụ thuộc địa chỉ nhận.",
    },
    {
        "id": "returns",
        "title": "Đổi trả",
        "content": "Được yêu cầu đổi trả trong 7 ngày kể từ khi nhận hàng nếu sản phẩm còn nguyên tem và chưa sử dụng. Hàng lỗi do cửa hàng được hỗ trợ phí gửi lại. Nhân viên xác nhận từng trường hợp; chatbot không tự duyệt hoàn tiền.",
    },
    {
        "id": "payment",
        "title": "Thanh toán",
        "content": "Cửa hàng chấp nhận chuyển khoản và thanh toán khi nhận hàng. Không cung cấp số tài khoản qua chatbot; sử dụng thông tin tại trang thanh toán chính thức. Không gửi mật khẩu hoặc mã OTP.",
    },
    {
        "id": "contact",
        "title": "Liên hệ",
        "content": "Nhân viên hỗ trợ từ 08:30 đến 17:30, thứ Hai đến thứ Bảy. Bạn có thể tạo yêu cầu hỗ trợ ngay trong giao diện. Đây là cửa hàng giả lập phục vụ học tập, không có tổng đài hay email thật.",
    },
]
