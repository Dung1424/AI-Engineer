"""Lỗi công khai có mã; thông tin nội bộ không đưa vào response."""


class AppError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


class NotFoundError(AppError):
    def __init__(self):
        super().__init__("not_found", "Không tìm thấy tài liệu hoặc lượt hỏi trong phiên này.", 404)


class ConflictError(AppError):
    def __init__(self, code, message):
        super().__init__(code, message, 409)


class ProviderError(AppError):
    def __init__(self, code, message):
        super().__init__(code, message, 503)


class InputError(AppError):
    def __init__(self, code, message):
        super().__init__(code, message, 422)
