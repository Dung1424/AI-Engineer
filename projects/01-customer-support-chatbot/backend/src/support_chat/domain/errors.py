"""Lỗi có chủ đích để API ánh xạ; không trả nội dung exception của provider cho client."""


class AppError(Exception):
    def __init__(self, code, message, status_code=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class NotFoundError(AppError):
    def __init__(self):
        super().__init__("not_found", "Không tìm thấy cuộc trò chuyện hoặc nội dung này.", 404)


class ConflictError(AppError):
    def __init__(self, code, message):
        super().__init__(code, message, 409)


class ProviderError(AppError):
    def __init__(
        self,
        code="provider_unavailable",
        message="Chưa kết nối được model. Kiểm tra cấu hình nhà cung cấp rồi thử lại.",
    ):
        super().__init__(code, message, 503)


class AuthenticationError(AppError):
    def __init__(self):
        super().__init__("authentication_required", "Phiên đã hết hạn hoặc chưa đăng nhập.", 401)
