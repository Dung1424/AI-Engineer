"""Schema tường minh cho hóa đơn và hợp đồng Việt Nam; dễ mở rộng theo loại tài liệu."""

TEMPLATES = {
    "invoice": [
        (
            "invoice_number",
            "Số hóa đơn",
            True,
            ["số hóa đơn", "số hđ", "invoice number", "invoice no", "số"],
        ),
        (
            "issue_date",
            "Ngày lập",
            True,
            ["ngày lập", "ngày hóa đơn", "ngày phát hành", "issue date", "invoice date"],
        ),
        (
            "supplier",
            "Bên bán",
            True,
            ["bên bán", "đơn vị bán", "đơn vị bán hàng", "nhà cung cấp", "supplier", "seller"],
        ),
        (
            "buyer",
            "Bên mua",
            True,
            ["bên mua", "đơn vị mua", "đơn vị mua hàng", "khách hàng", "buyer", "customer"],
        ),
        (
            "tax_id",
            "Mã số thuế bên bán",
            False,
            ["mã số thuế bên bán", "mst bên bán", "mã số thuế", "mst", "supplier tax id", "tax id"],
        ),
        (
            "currency",
            "Đơn vị tiền tệ",
            True,
            ["đơn vị tiền tệ", "loại tiền", "tiền tệ", "currency"],
        ),
        (
            "subtotal",
            "Tiền trước thuế",
            True,
            [
                "tiền trước thuế",
                "cộng tiền hàng",
                "thành tiền chưa thuế",
                "tổng tiền hàng",
                "subtotal",
            ],
        ),
        (
            "tax_amount",
            "Tiền thuế",
            True,
            ["tiền thuế", "tiền thuế gtgt", "thuế gtgt", "thuế vat", "tax amount", "vat"],
        ),
        (
            "total",
            "Tổng thanh toán",
            True,
            [
                "tổng thanh toán",
                "tổng cộng tiền thanh toán",
                "tổng tiền thanh toán",
                "tổng cộng",
                "total",
                "grand total",
            ],
        ),
    ],
    "contract": [
        (
            "contract_number",
            "Số hợp đồng",
            True,
            ["số hợp đồng", "số hđ", "hợp đồng số", "contract number", "contract no"],
        ),
        (
            "signed_date",
            "Ngày ký",
            True,
            ["ngày ký", "ngày lập hợp đồng", "signed date", "date signed"],
        ),
        (
            "party_a",
            "Bên A",
            True,
            ["bên a", "bên thuê", "bên mua", "party a"],
        ),
        (
            "party_b",
            "Bên B",
            True,
            ["bên b", "bên cung cấp", "bên bán", "bên cho thuê", "party b"],
        ),
        (
            "currency",
            "Đơn vị tiền tệ",
            True,
            ["đơn vị tiền tệ", "loại tiền", "currency"],
        ),
        (
            "contract_value",
            "Giá trị hợp đồng",
            True,
            ["giá trị hợp đồng", "tổng giá trị hợp đồng", "tổng giá trị", "contract value"],
        ),
        (
            "start_date",
            "Ngày hiệu lực",
            True,
            ["ngày hiệu lực", "hiệu lực từ", "từ ngày", "start date", "effective date"],
        ),
        (
            "end_date",
            "Ngày kết thúc",
            True,
            ["ngày kết thúc", "đến ngày", "ngày hết hạn", "end date", "expiration date"],
        ),
        (
            "termination",
            "Điều khoản chấm dứt",
            False,
            ["chấm dứt", "điều khoản chấm dứt", "chấm dứt hợp đồng", "termination"],
        ),
    ],
}

MONEY_KEYS = {"subtotal", "tax_amount", "total", "contract_value"}
DATE_KEYS = {"issue_date", "signed_date", "start_date", "end_date"}
SUPPORTED_CURRENCIES = {
    "VND": "VND",
    "VNĐ": "VND",
    "Đ": "VND",
    "₫": "VND",
    "USD": "USD",
    "$": "USD",
    "EUR": "EUR",
    "€": "EUR",
}
STANDARD_VN_VAT_RATES = (0, 5, 8, 10)
