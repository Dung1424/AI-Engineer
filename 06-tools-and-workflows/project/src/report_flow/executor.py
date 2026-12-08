"""Allowlist và schema trước handler; retry chỉ lỗi tạm thời,deadline hợp tác."""

import time
from pydantic import ValidationError
from report_flow.errors import PermanentToolError, TransientToolError, ToolTimeout
from report_flow.tools import REGISTRY


class ToolExecutor:
    def __init__(
        self, registry=None, max_attempts=2, timeout_seconds=0.5, clock=time.monotonic
    ):
        if max_attempts < 1 or timeout_seconds <= 0:
            raise ValueError("Budget tool phải dương.")
        self.registry = registry if registry is not None else REGISTRY
        self.max_attempts, self.timeout_seconds, self.clock = (
            max_attempts,
            timeout_seconds,
            clock,
        )

    def execute(self, name, arguments, context, allowed, emit):
        if name not in allowed or name not in self.registry:
            raise PermanentToolError("Tool không có trong allowlist của bước này.")
        definition = self.registry[name]
        if definition.effect not in {"read", "draft"}:
            raise PermanentToolError(
                "Executor này chỉ chạy tool read/draft; ghi publication qua transaction riêng."
            )
        try:
            parsed = definition.input_model.model_validate(arguments)
        except ValidationError as exc:
            raise PermanentToolError("Tool arguments sai schema.") from exc
        last_error = None
        for attempt in range(1, self.max_attempts + 1):
            emit("tool_attempt", {"tool": name, "attempt": attempt})
            context.clock = self.clock
            context.deadline = self.clock() + self.timeout_seconds
            try:
                context.check_deadline()
                output = definition.handler(context, parsed)
                context.check_deadline()
                output = definition.output_model.model_validate(output).model_dump()
            except TransientToolError as exc:
                last_error = exc
                emit(
                    "tool_retryable_error",
                    {
                        "tool": name,
                        "attempt": attempt,
                        "error_type": type(exc).__name__,
                    },
                )
                continue
            except ValidationError as exc:
                raise PermanentToolError("Tool result sai schema.") from exc
            emit("tool_succeeded", {"tool": name, "attempt": attempt})
            return output
        raise last_error
