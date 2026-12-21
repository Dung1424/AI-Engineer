"""Bộ tiêu chí chấm điểm QA động (Rubric) kèm mô tả mốc điểm và luật điểm liệt (Fatal Error)."""

import copy

RUBRIC_PRESETS = [
    {
        "id": "cskh_default",
        "name": "CSKH tổng đài (Chuẩn)",
        "description": "Phù hợp tổng đài chăm sóc khách hàng, xử lý đơn hàng và khiếu nại.",
        "criteria": [
            {
                "key": "greeting_politeness",
                "label": "Chào hỏi & Thái độ",
                "max_score": 20,
                "scoring_guide": "18-20đ: chào đầy đủ tên/bộ phận, xưng hô lễ phép suốt cuộc gọi; 10-15đ: có chào nhưng thiếu trang trọng; 0-8đ: cộc lốc, thiếu tôn trọng hoặc không chào.",
            },
            {
                "key": "empathy_listening",
                "label": "Lắng nghe & Thấu hiểu",
                "max_score": 20,
                "scoring_guide": "18-20đ: xin lỗi chân thành, đồng cảm đúng nỗi bức xúc của khách; 10-15đ: lắng nghe cơ bản nhưng chưa xoa dịu tốt; 0-8đ: đổ lỗi cho khách/bên thứ ba, thờ ơ.",
            },
            {
                "key": "resolution_clarity",
                "label": "Giải pháp & Độ rõ ràng",
                "max_score": 25,
                "scoring_guide": "22-25đ: tra cứu rõ nguyên nhân, đưa phương án giải quyết cụ thể và dễ hiểu; 12-18đ: có hướng xử lý nhưng còn chung chung; 0-10đ: đùn đẩy, không đưa cách giải quyết.",
            },
            {
                "key": "commitment_followup",
                "label": "Cam kết & Bước tiếp theo",
                "max_score": 20,
                "scoring_guide": "18-20đ: chốt rõ mốc thời gian cụ thể và kênh liên hệ lại (SMS/email/gọi lại); 10-15đ: có hứa xử lý nhưng mơ hồ thời gian; 0-8đ: để khách tự chờ không có cam kết.",
            },
            {
                "key": "closing_professionalism",
                "label": "Kết thúc cuộc gọi",
                "max_score": 15,
                "scoring_guide": "13-15đ: cảm ơn, xác nhận khách yên tâm và chào kết lịch sự; 7-11đ: kết thúc ngắn gọn trung tính; 0-6đ: cúp máy lạnh nhạt, cắt lời.",
            },
        ],
        "fatal_rules": [
            {
                "key": "customer_insult",
                "label": "Xúc phạm hoặc coi thường khách hàng",
                "description": "Nhân viên chửi bới, mạt sát, quát nạt hoặc tỏ thái độ thách thức trực tiếp với khách hàng.",
            },
            {
                "key": "data_leak",
                "label": "Tiết lộ thông tin bảo mật trái phép",
                "description": "Nhân viên đọc lộ mật khẩu, mã OTP hoặc dữ liệu tài khoản của khách hàng khác.",
            },
        ],
    },
    {
        "id": "sales_consulting",
        "name": "Tư vấn & Bán hàng (Sales)",
        "description": "Tập trung khai thác nhu cầu, trình bày giá trị sản phẩm và chốt bước tiếp theo.",
        "criteria": [
            {
                "key": "opening_rapport",
                "label": "Mở đầu & Tạo thiện cảm",
                "max_score": 15,
                "scoring_guide": "13-15đ: chào chuyên nghiệp, thân thiện, giới thiệu rõ vai trò; 8-12đ: chào cơ bản; 0-7đ: thiếu lịch sự hoặc vội vàng.",
            },
            {
                "key": "needs_discovery",
                "label": "Khai thác nhu cầu khách hàng",
                "max_score": 25,
                "scoring_guide": "22-25đ: nắm rõ quy mô, mục đích sử dụng và ngân sách/vấn đề khách đang gặp; 12-18đ: hỏi lướt chưa đào sâu; 0-10đ: nói một chiều, không lắng nghe nhu cầu.",
            },
            {
                "key": "value_pitch",
                "label": "Tư vấn giải pháp & Báo giá rõ",
                "max_score": 25,
                "scoring_guide": "22-25đ: nêu đúng gói phù hợp, lợi ích, ưu đãi và chi phí minh bạch; 12-18đ: giải thích còn thiếu chi tiết; 0-10đ: tư vấn sai hoặc mập mờ giá.",
            },
            {
                "key": "next_step_closing",
                "label": "Chốt bước tiếp theo & Lịch hẹn",
                "max_score": 20,
                "scoring_guide": "18-20đ: thống nhất rõ hành động (gửi báo giá/hợp đồng mẫu/demo) kèm mốc giờ và email; 10-15đ: nhắc gửi nhưng thiếu thời hạn; 0-8đ: không có bước tiếp theo.",
            },
            {
                "key": "closing_courtesy",
                "label": "Chào kết chuyên nghiệp",
                "max_score": 15,
                "scoring_guide": "13-15đ: cảm ơn chân thành, chúc khách tốt lành; 7-11đ: kết thúc bình thường; 0-6đ: kết thúc cụt ngủn.",
            },
        ],
        "fatal_rules": [
            {
                "key": "false_promise",
                "label": "Cam kết sai sự thật để chốt đơn",
                "description": "Nhân viên bịa ưu đãi, hứa tính năng hoặc chính sách hoàn tiền không có thật.",
            },
            {
                "key": "aggressive_pressure",
                "label": "Ép buộc hoặc xúc phạm khách hàng",
                "description": "Nhân viên thúc ép thô lỗ hoặc tỏ thái độ khó chịu khi khách cân nhắc.",
            },
        ],
    },
    {
        "id": "warranty_finance",
        "name": "Bảo hành & Tài chính (Chặt chẽ)",
        "description": "Nhấn mạnh xác minh thông tin khách hàng (KYC), xử lý leo thang và minh bạch chính sách.",
        "criteria": [
            {
                "key": "kyc_verification",
                "label": "Chào hỏi & Xác minh thông tin (KYC)",
                "max_score": 25,
                "scoring_guide": "22-25đ: chào chuẩn và chủ động hỏi xác minh SĐT/email/mã đơn/CCCD trước khi xử lý; 12-18đ: xác minh chưa đủ; 0-10đ: bỏ qua xác minh hoặc thái độ kém.",
            },
            {
                "key": "deescalation",
                "label": "Đồng cảm & Hạ nhiệt bức xúc",
                "max_score": 20,
                "scoring_guide": "18-20đ: bình tĩnh xin lỗi, kiểm soát căng thẳng tốt dù khách dọa khiếu nại; 10-15đ: giữ bình tĩnh nhưng chưa đồng cảm; 0-8đ: tranh cãi hoặc đổ lỗi cho khách.",
            },
            {
                "key": "policy_transparency",
                "label": "Giải thích chính sách & Quy trình minh bạch",
                "max_score": 25,
                "scoring_guide": "22-25đ: nêu rõ nguyên nhân, quyền lợi và bước thẩm định/hoàn tiền/bảo hành; 12-18đ: giải thích còn mơ hồ; 0-10đ: từ chối vô căn cứ hoặc né tránh trách nhiệm.",
            },
            {
                "key": "sla_commitment",
                "label": "Cam kết SLA & Chuyển cấp kịp thời",
                "max_score": 20,
                "scoring_guide": "18-20đ: cam kết thời hạn xử lý/gọi lại cụ thể và chủ động chuyển cấp khi cần; 10-15đ: có hẹn nhưng chưa chắc chắn; 0-8đ: bắt khách tự chờ dài ngày không rõ hạn.",
            },
            {
                "key": "closing_confirm",
                "label": "Xác nhận lại & Chào kết",
                "max_score": 10,
                "scoring_guide": "8-10đ: nhắc lại cam kết và chào kết lịch sự; 4-7đ: kết thúc ngắn; 0-3đ: cúp máy lạnh nhạt.",
            },
        ],
        "fatal_rules": [
            {
                "key": "blame_and_refuse",
                "label": "Đùn đẩy hoàn toàn trách nhiệm / Xúc phạm khách",
                "description": "Nhân viên từ chối kiểm tra giao dịch/bảo hành một cách thô lỗ hoặc xúc phạm khách hàng.",
            },
            {
                "key": "security_breach",
                "label": "Vi phạm bảo mật dữ liệu khách hàng",
                "description": "Đọc lộ thông tin nhạy cảm của khách hàng khi chưa xác minh danh tính.",
            },
        ],
    },
]


def default_rubric() -> dict:
    preset = copy.deepcopy(RUBRIC_PRESETS[0])
    return {
        "name": preset["name"],
        "criteria": preset["criteria"],
        "fatal_rules": preset["fatal_rules"],
        "updated_at": "",
    }


def list_presets() -> list:
    return copy.deepcopy(RUBRIC_PRESETS)
