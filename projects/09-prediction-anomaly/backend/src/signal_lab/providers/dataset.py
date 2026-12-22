"""CSV cố định schema; không đoán cột, không âm thầm bỏ dòng thiếu/sai."""

import csv
import hashlib
import io
import json
from datetime import datetime, timedelta, timezone

from pydantic import ValidationError

from signal_lab.domain.errors import AppError
from signal_lab.domain.schemas import FEATURES, TARGET, Features

MAX_BYTES = 2 * 1024 * 1024


def parse_dataset(data, title):
    title = title.strip()
    if not 1 <= len(title) <= 100:
        raise AppError("invalid_title", "Tiêu đề cần từ 1 đến 100 ký tự.", 422)
    if not data or len(data) > MAX_BYTES:
        raise AppError("file_limit", "CSV cần có dữ liệu, tối đa 2 MiB.", 413)
    try:
        text = data.decode("utf-8-sig")
        if "\x00" in text:
            raise ValueError()
        reader = csv.DictReader(io.StringIO(text), strict=True)
        required = ["observed_at", *FEATURES, TARGET]
        header = reader.fieldnames or []
        if len(header) != len(set(header)) or set(header) not in (
            set(required),
            set([*required, "incident"]),
        ):
            raise AppError(
                "invalid_schema",
                "CSV cần đúng schema observed_at, 7 đặc trưng, next_hour_tickets; incident là cột tùy chọn.",
                422,
            )
        rows, previous_time, previous_target = [], None, None
        integer_fields = {"hour", "day_of_week", "active_users", "previous_tickets", TARGET}
        for record, raw in enumerate(reader, 1):
            if record > 1000:
                raise AppError(
                    "row_limit", "Bản local nhận tối đa 1.000 giờ, không tự cắt phần dư.", 413
                )
            if None in raw or any(value is None or len(value) > 100 for value in raw.values()):
                raise ValueError()
            values = {}
            for name in [*FEATURES, TARGET]:
                value = raw[name].strip()
                if name in integer_fields:
                    if not value.isascii() or not value.isdecimal():
                        raise ValueError()
                    values[name] = int(value)
                else:
                    values[name] = float(value)
            features = Features.model_validate({key: values[key] for key in FEATURES}).model_dump()
            if not 0 <= values[TARGET] <= 10000:
                raise ValueError()
            observed = datetime.fromisoformat(raw["observed_at"].strip().replace("Z", "+00:00"))
            if (
                observed.utcoffset() is None
                or observed.minute
                or observed.second
                or observed.microsecond
            ):
                raise ValueError()
            # Giờ/thứ tính theo offset ghi trong file; lưu lại UTC để so khoảng thời gian.
            if features["hour"] != observed.hour or features["day_of_week"] != observed.weekday():
                raise AppError(
                    "calendar_mismatch",
                    f"Bản ghi {record}: hour/day_of_week không khớp observed_at.",
                    422,
                )
            observed = observed.astimezone(timezone.utc)
            if previous_time is not None and observed - previous_time != timedelta(hours=1):
                raise AppError(
                    "invalid_timeline",
                    f"Bản ghi {record}: các giờ cần tăng liên tục, không trùng hoặc thiếu.",
                    422,
                )
            if previous_target is not None and features["previous_tickets"] != previous_target:
                raise AppError(
                    "lag_mismatch",
                    f"Bản ghi {record}: previous_tickets cần khớp kết quả thực tế giờ liền trước.",
                    422,
                )
            incident = raw.get("incident", "").strip()
            if incident not in {"", "0", "1"}:
                raise ValueError()
            rows.append(
                {
                    "record": record,
                    "observed_at": observed.isoformat(),
                    "features": features,
                    "actual": values[TARGET],
                    "incident": int(incident) if incident else None,
                }
            )
            previous_time, previous_target = observed, values[TARGET]
        if len(rows) < 120:
            raise AppError(
                "insufficient_rows",
                "Cần ít nhất 120 giờ liên tục để chia train/validation/test và khoảng bỏ cách.",
                422,
            )
    except AppError:
        raise
    except (
        UnicodeError,
        csv.Error,
        ValueError,
        TypeError,
        OverflowError,
        ValidationError,
    ) as error:
        raise AppError(
            "invalid_csv",
            "CSV không hợp lệ: UTF-8, dấu phẩy, giá trị hữu hạn đúng miền và không thiếu ô đặc trưng/target.",
            422,
        ) from error
    encoded = json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return {
        "title": title,
        "hash": hashlib.sha256(encoded.encode()).hexdigest(),
        "rows": rows,
        "row_count": len(rows),
        "start_at": rows[0]["observed_at"],
        "end_at": rows[-1]["observed_at"],
        "labeled_rows": sum(row["incident"] is not None for row in rows),
    }


def parse_batch_csv(data):
    """Đọc CSV vận hành mới (1–500 giờ) để quét dự đoán hàng loạt và kiểm tra PSI Data Drift."""
    if not data or len(data) > MAX_BYTES:
        raise AppError("file_limit", "File CSV batch cần có dữ liệu và tối đa 2 MiB.", 413)
    try:
        text = data.decode("utf-8-sig")
        if "\x00" in text:
            raise ValueError()
        reader = csv.DictReader(io.StringIO(text), strict=True)
        header = reader.fieldnames or []
        if len(header) != len(set(header)) or not set(FEATURES).issubset(set(header)):
            raise AppError(
                "invalid_schema",
                "File batch CSV cần chứa đủ 7 cột đặc trưng (hour, day_of_week, active_users, requests_per_minute, error_rate, latency_ms, previous_tickets); cột observed_at là tùy chọn.",
                422,
            )
        rows = []
        integer_fields = {"hour", "day_of_week", "active_users", "previous_tickets"}
        for record, raw in enumerate(reader, 1):
            if record > 500:
                raise AppError("row_limit", "Quét hàng loạt nhận tối đa 500 dòng mỗi lần.", 413)
            if None in raw or any(value is None or len(value) > 100 for value in raw.values()):
                raise ValueError()
            values = {}
            for name in FEATURES:
                val = raw[name].strip()
                if name in integer_fields:
                    if not val.isascii() or not val.isdecimal():
                        raise ValueError()
                    values[name] = int(val)
                else:
                    values[name] = float(val)
            features = Features.model_validate(values).model_dump()
            rows.append(
                {
                    "record": record,
                    "observed_at": (raw.get("observed_at") or "").strip(),
                    "features": features,
                }
            )
        if not rows:
            raise AppError("empty_dataset", "File batch CSV cần có ít nhất 1 dòng dữ liệu.", 422)
        return rows
    except AppError:
        raise
    except (
        UnicodeError,
        csv.Error,
        ValueError,
        TypeError,
        OverflowError,
        ValidationError,
    ) as error:
        raise AppError(
            "invalid_csv",
            "File batch CSV sai cấu trúc hoặc có giá trị ngoài miền cho phép.",
            422,
        ) from error
