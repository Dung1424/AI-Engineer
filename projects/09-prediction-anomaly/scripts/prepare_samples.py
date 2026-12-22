"""Tạo chuỗi giờ hư cấu có seed và file batch test cho Repo 09, không dùng dữ liệu khách hàng."""

import csv
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generate(mode="stable"):
    seed = {"stable": 202609, "shifted": 202609, "flash_sale": 202611}[mode]
    rng = random.Random(seed)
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
        if mode == "flash_sale":
            # Chiến dịch Flash Sale ngày 10, 20 và 26 (đặc biệt giờ 20-23h) kèm chuỗi sự cố cổng thanh toán
            if index in range(216, 224) or index in range(456, 464) or index in range(620, 636):
                rpm *= 1.85
                users = round(users * 1.65)
                if index in range(624, 632):
                    incident = 1
                    error_rate += rng.uniform(0.12, 0.28)
                    latency += rng.uniform(600, 1800)
        if incident:
            scale = rng.choice([0.25, 0.7, 1.0])
            error_rate += scale * rng.uniform(0.04, 0.22)
            latency += scale * rng.uniform(100, 1300)
        elif index % 103 == 0:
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
        if mode == "shifted" and index >= 578:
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


def write_batch_test_files():
    out_dir = ROOT / "test-data"
    out_dir.mkdir(parents=True, exist_ok=True)
    fields = [
        "observed_at",
        "hour",
        "day_of_week",
        "active_users",
        "requests_per_minute",
        "error_rate",
        "latency_ms",
        "previous_tickets",
    ]
    start = datetime(2026, 10, 1, tzinfo=timezone(timedelta(hours=7)))
    rng = random.Random(202612)

    normal_rows = []
    prev = 95
    for idx in range(24):
        ts = start + timedelta(hours=idx)
        h, wd = ts.hour, ts.weekday()
        cycle = max(0, math.sin((h - 7) * math.pi / 12))
        rpm = max(10, 180 + 230 * cycle + rng.gauss(0, 20))
        users = max(80, round(700 + rpm * 4.2 + rng.gauss(0, 70)))
        err = max(0.002, 0.012 + rng.gauss(0, 0.002))
        lat = max(30, 95 + rpm * 0.18 + rng.gauss(0, 12))
        normal_rows.append(
            {
                "observed_at": ts.isoformat(),
                "hour": h,
                "day_of_week": wd,
                "active_users": users,
                "requests_per_minute": round(rpm, 3),
                "error_rate": round(err, 6),
                "latency_ms": round(lat, 3),
                "previous_tickets": prev,
            }
        )
        prev = max(40, round(18 + users * 0.018 + rpm * 0.045 + prev * 0.25))

    drift_rows = []
    prev = 210
    for idx in range(24):
        ts = start + timedelta(hours=idx)
        h, wd = ts.hour, ts.weekday()
        cycle = max(0, math.sin((h - 7) * math.pi / 12))
        rpm = max(50, 420 + 380 * cycle + rng.gauss(0, 35))
        users = max(300, round(2400 + rpm * 4.5 + rng.gauss(0, 140)))
        outage = idx in {9, 10, 11, 18, 19}
        err = 0.24 + rng.uniform(0, 0.15) if outage else 0.045 + rng.uniform(0, 0.02)
        lat = 1850 + rng.uniform(0, 900) if outage else 340 + rng.uniform(0, 80)
        drift_rows.append(
            {
                "observed_at": ts.isoformat(),
                "hour": h,
                "day_of_week": wd,
                "active_users": users,
                "requests_per_minute": round(rpm, 3),
                "error_rate": round(err, 6),
                "latency_ms": round(lat, 3),
                "previous_tickets": prev,
            }
        )
        prev = round(prev + (45 if outage else 5))

    for fname, data_rows in [
        ("batch-normal-24h.csv", normal_rows),
        ("batch-incident-drift-24h.csv", drift_rows),
    ]:
        with (out_dir / fname).open("w", newline="", encoding="utf-8") as target:
            writer = csv.DictWriter(target, fieldnames=fields)
            writer.writeheader()
            writer.writerows(data_rows)
        print("test-data:", fname, len(data_rows), "giờ")


def main():
    for name, mode in [
        ("support-load", "stable"),
        ("shifted-load", "shifted"),
        ("flash-sale-incidents", "flash_sale"),
    ]:
        rows = generate(mode)
        path = ROOT / "backend/data" / f"{name}.csv"
        with path.open("w", newline="", encoding="utf-8") as target:
            writer = csv.DictWriter(target, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(name, len(rows), "giờ,", sum(row["incident"] for row in rows), "nhãn sự cố mô phỏng")
    write_batch_test_files()


if __name__ == "__main__":
    main()
