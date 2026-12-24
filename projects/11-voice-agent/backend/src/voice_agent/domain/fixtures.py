"""Dữ liệu mẫu thực tế cho tổng đài Mây Voice: đơn hàng, khung giờ hẹn, chính sách và giọng nói."""

ORDERS = [
    {
        "id": "ORD-901",
        "customer_name": "Nguyễn Minh Anh",
        "customer_tier": "vip",
        "item": "Gói dịch vụ Pro 12 tháng",
        "amount_vnd": 1200000,
        "days_since_purchase": 1,
        "payment_status": "double_charged",
        "delivery_status": "active",
    },
    {
        "id": "ORD-902",
        "customer_name": "Trần Quốc Bảo",
        "customer_tier": "standard",
        "item": "Tai nghe chống ồn Studio",
        "amount_vnd": 650000,
        "days_since_purchase": 12,
        "payment_status": "paid",
        "delivery_status": "delivered",
    },
    {
        "id": "ORD-903",
        "customer_name": "Lê Thảo Vy",
        "customer_tier": "vip",
        "item": "Áo khoác công tác Navy",
        "amount_vnd": 890000,
        "days_since_purchase": 1,
        "payment_status": "paid",
        "delivery_status": "damaged",
    },
    {
        "id": "ORD-904",
        "customer_name": "Phạm Văn Hùng",
        "customer_tier": "standard",
        "item": "Cáp sạc nhanh Type-C",
        "amount_vnd": 150000,
        "days_since_purchase": 3,
        "payment_status": "paid",
        "delivery_status": "delivered",
    },
]

APPOINTMENT_SLOTS = [
    "09:00 ngày mai",
    "14:00 ngày mai",
    "16:00 ngày mai",
    "09:00 ngày kia",
    "14:00 ngày kia",
]

POLICIES = [
    {
        "id": "refund",
        "title": "Chính sách hoàn tiền và đổi trả 7 ngày",
        "text": (
            "Hoàn 100% giá trị đơn hàng nếu bị trừ tiền trùng lặp (double_charged) hoặc hàng nhận bị lỗi, "
            "rách hỏng (damaged) trong vòng 7 ngày kể từ ngày mua. Mọi phiếu hoàn tiền đều do quản lý duyệt "
            "trong vòng 2 giờ làm việc, tổng đài AI không tự động chuyển khoản. Nếu khách đổi ý sau 7 ngày "
            "và sản phẩm bình thường thì không đủ điều kiện hoàn tiền, có thể tặng mã giảm giá 15%."
        ),
    },
    {
        "id": "warranty",
        "title": "Chính sách bảo hành & hẹn kỹ thuật viên",
        "text": (
            "Thiết bị điện tử được bảo hành 12 tháng chính hãng. Khách có thể đặt lịch kỹ thuật viên kiểm tra "
            "tại trung tâm hoặc hỗ trợ từ xa vào các khung giờ 09:00, 14:00 và 16:00 các ngày làm việc."
        ),
    },
    {
        "id": "hours",
        "title": "Giờ làm việc & kênh hỗ trợ",
        "text": (
            "Tổng đài AI Mây Voice trực 24/7. Tổng đài viên trực tiếp hỗ trợ từ 08:00 đến 21:00 tất cả các ngày. "
            "Khách VIP được ưu tiên nối máy trong 60 giây."
        ),
    },
    {
        "id": "shipping",
        "title": "Thời gian giao hàng & kiểm hàng",
        "text": (
            "Nội thành giao trong 24 giờ, liên tỉnh từ 2 đến 4 ngày làm việc. Khách được đồng kiểm ngoại quan "
            "khi nhận hàng; nếu phát hiện móp méo hay rách hộp hãy báo ngay để được hoàn hoặc đổi mới."
        ),
    },
]

VOICE_PROFILES = [
    {
        "id": "vi-VN-HoaiMyNeural",
        "label": "Hoài My (Nữ · Tổng đài viên)",
        "gender": "female",
    },
    {
        "id": "vi-VN-NamMinhNeural",
        "label": "Nam Minh (Nam · Tổng đài viên)",
        "gender": "male",
    },
]

QUICK_SCENARIOS = [
    {
        "id": "double-charge",
        "label": "Trừ tiền 2 lần (ORD-901)",
        "text": "Alo em ơi, anh vừa thanh toán đơn ORD-901 nhưng bị trừ tiền 2 lần trong thẻ, em kiểm tra rồi tạo yêu cầu hoàn tiền gấp giúp anh nhé.",
    },
    {
        "id": "book-slot",
        "label": "Đặt lịch kỹ thuật 14h ngày mai",
        "text": "Chào em, anh tên Trần Minh, số điện thoại 0912345678, muốn đặt lịch kỹ thuật viên kiểm tra tai nghe vào khung giờ 14:00 ngày mai được không?",
    },
    {
        "id": "late-refund",
        "label": "Đổi ý quá hạn 12 ngày (ORD-902)",
        "text": "Em kiểm tra đơn ORD-902 giúp anh, anh mua gần 2 tuần rồi nhưng giờ đổi ý không dùng nữa, cho anh hoàn tiền lại nhé.",
    },
    {
        "id": "warm-transfer",
        "label": "Yêu cầu gặp quản lý thật",
        "text": "Tôi rất bức xúc vì chờ lâu quá rồi, chuyển máy ngay cho nhân viên thật hoặc quản lý trực ca nghe máy giúp tôi!",
    },
]
