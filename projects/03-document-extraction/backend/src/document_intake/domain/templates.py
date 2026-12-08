"""Schema nhỏ, tường minh; thêm loại tài liệu bằng một schema và quy tắc riêng."""

TEMPLATES = {
    "invoice": [
        ("invoice_number", "Số hóa đơn", True, ["số hóa đơn", "invoice number"]),
        ("issue_date", "Ngày lập", True, ["ngày lập", "ngày hóa đơn", "issue date"]),
        ("supplier", "Bên bán", True, ["bên bán", "đơn vị bán", "supplier"]),
        ("buyer", "Bên mua", True, ["bên mua", "đơn vị mua", "buyer"]),
        ("tax_id", "Mã số thuế bên bán", False, ["mã số thuế bên bán", "supplier tax id"]),
        ("currency", "Đơn vị tiền tệ", True, ["đơn vị tiền tệ", "currency"]),
        ("subtotal", "Tiền trước thuế", True, ["tiền trước thuế", "subtotal"]),
        ("tax_amount", "Tiền thuế", True, ["tiền thuế", "tax amount"]),
        ("total", "Tổng thanh toán", True, ["tổng thanh toán", "total"]),
    ],
    "contract": [
        ("contract_number", "Số hợp đồng", True, ["số hợp đồng", "contract number"]),
        ("signed_date", "Ngày ký", True, ["ngày ký", "signed date"]),
        ("party_a", "Bên A", True, ["bên a", "party a"]),
        ("party_b", "Bên B", True, ["bên b", "party b"]),
        ("currency", "Đơn vị tiền tệ", True, ["đơn vị tiền tệ", "currency"]),
        ("contract_value", "Giá trị hợp đồng", True, ["giá trị hợp đồng", "contract value"]),
        ("start_date", "Ngày hiệu lực", True, ["ngày hiệu lực", "start date"]),
        ("end_date", "Ngày kết thúc", True, ["ngày kết thúc", "end date"]),
        ("termination", "Điều khoản chấm dứt", False, ["chấm dứt", "termination"]),
    ],
}
MONEY_KEYS = {"subtotal", "tax_amount", "total", "contract_value"}
DATE_KEYS = {"issue_date", "signed_date", "start_date", "end_date"}
