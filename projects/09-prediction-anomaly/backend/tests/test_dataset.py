import csv
import io

import pytest

from signal_lab.config import BACKEND_ROOT
from signal_lab.domain.errors import AppError
from signal_lab.providers.dataset import parse_dataset


def csv_data(change=None, remove=None, count=120):
    rows = list(csv.DictReader(io.StringIO((BACKEND_ROOT / "data/support-load.csv").read_text())))[
        :count
    ]
    if change:
        change(rows)
    fields = [field for field in rows[0] if field != remove]
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode()


@pytest.mark.parametrize(
    "field,value",
    [
        ("active_users", "NaN"),
        ("error_rate", "1.2"),
        ("latency_ms", "inf"),
        ("previous_tickets", ""),
        ("hour", "0.5"),
        ("next_hour_tickets", "10001"),
        ("incident", "maybe"),
    ],
)
def test_invalid_values_never_silently_dropped(field, value):
    with pytest.raises(AppError):
        parse_dataset(csv_data(lambda rows: rows[0].update({field: value})), "Mẫu")


def test_calendar_gaps_lag_and_schema():
    changes = [
        lambda rows: rows[0].update(hour="23"),
        lambda rows: rows[1].update(observed_at=rows[0]["observed_at"]),
        lambda rows: rows[1].update(previous_tickets="999"),
    ]
    for change in changes:
        with pytest.raises(AppError):
            parse_dataset(csv_data(change), "Mẫu")
    with pytest.raises(AppError):
        parse_dataset(csv_data(remove="active_users"), "Mẫu")
    with pytest.raises(AppError):
        parse_dataset(csv_data(count=119), "Mẫu")


def test_optional_labels_and_canonical_source_hash():
    first = parse_dataset(csv_data(remove="incident"), "Một")
    second = parse_dataset(b"\xef\xbb\xbf" + csv_data(remove="incident"), "Hai")
    assert first["labeled_rows"] == 0 and first["hash"] == second["hash"]
    assert first["rows"][0]["incident"] is None
    assert first["rows"][0]["observed_at"].endswith("+00:00")
