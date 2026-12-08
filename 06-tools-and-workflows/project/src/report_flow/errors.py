"""Phân loại lỗi để quyết định trả lại,sửa dữ liệu hay thử lại."""


class FlowError(RuntimeError):
    pass


class ConflictError(FlowError):
    pass


class NotFoundError(FlowError):
    pass


class ToolError(FlowError):
    pass


class PermanentToolError(ToolError):
    pass


class TransientToolError(ToolError):
    pass


class ToolTimeout(TransientToolError):
    pass


class ProviderError(FlowError):
    pass
