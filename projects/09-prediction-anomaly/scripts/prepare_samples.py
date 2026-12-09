"""Tạo chuỗi giờ hư cấu có seed, không dùng dữ liệu khách hàng hoặc gọi dịch vụ ngoài."""

import csv
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate(shifted=False):
    rng = random.Random(202609)
    start = datetime(2026, 9, 1, tzinfo=timezone(timedelta(hours=7)))
    previous = 90
    rows = []
    for index in range(720):
        timestamp = start + timedelta(hours=index)
        hour, weekday = timestamp.hour, timestamp.weekday()
        cycle = max(0, math.sin((hour - 7) * math.pi / 12))
        rpm = max(10, 180 + 230 * cycle + (30 if weekday < 5 else -35) + rng.gauss(0, 28))
        users = max(50, round(700 + rpm * 4.2 + rng.gauss(0, 90)))
        incident = int(rng.random() < 0.065)
        error_rate = max(0.001, 0.012 + rng.gauss(0, 0.003))
        latency = max(20, 95 + rpm * 0.18 + rng.gauss(0, 16))
        if incident:
            # Một số sự cố nhẹ khó tách; nhãn mô phỏng không bằng nhãn model.
            scale = rng.choice([0.25, 0.7, 1.0])
            error_rate += scale * rng.uniform(0.04, 0.22)
            latency += scale * rng.uniform(100, 1300)
        elif index % 103 == 0:
            # Đỉnh tải lành tính có thể bị cảnh báo nhầm.
            rpm *= 2.1
            users = round(users * 1.5)
        target = max(
            0,
            round(
                18
                + users * 0.018
                + rpm * 0.045
                + previous * 0.25
                + error_rate * 160
                + rng.gauss(0, 5)
            ),
        )
        if shifted and index >= 578:
            target += 90
        rows.append(
            {
                "observed_at": timestamp.isoformat(),
                "hour": hour,
                "day_of_week": weekday,
                "active_users": users,
                "requests_per_minute": round(rpm, 3),
                "error_rate": round(error_rate, 6),
                "latency_ms": round(latency, 3),
                "previous_tickets": previous,
                "next_hour_tickets": target,
                "incident": incident,
            }
        )
        previous = target
    return rows


def main():
    for name, shifted in [("support-load", False), ("shifted-load", True)]:
        rows = generate(shifted)
        path = ROOT / "backend/data" / f"{name}.csv"
        with path.open("w", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(name, len(rows), "giờ,", sum(row["incident"] for row in rows), "nhãn sự cố mô phỏng")


if __name__ == "__main__":
    main()
