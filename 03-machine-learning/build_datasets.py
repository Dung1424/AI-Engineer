"""Tạo lại hai CSV giả lập với seed cố định, không tải dữ liệu ngoài."""

import csv
import math
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parent


def write_csv(name, rows):
    path = ROOT / "data" / name
    path.parent.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    generator = random.Random(17)
    meals = []
    for index in range(240):
        reservations = generator.randint(0, 50)
        deliveries = generator.randint(0, 20)
        target = max(0, round(5 + 2 * reservations + deliveries + generator.gauss(0, 5)))
        meals.append({"sample_id": f"meal_{index:04d}", "reservations": reservations,
                      "delivery_orders": deliveries, "meal_count": target})
    write_csv("meals.csv", meals)
    generator = random.Random(29)
    tickets = []
    for index in range(960):
        length = generator.randint(20, 500)
        contacts = generator.choices([0, 1, 2, 3, 4], weights=[.45, .30, .15, .07, .03])[0]
        channel = generator.choice(["email", "chat", "phone"])
        tier = generator.choices(["standard", "premium"], weights=[.8, .2])[0]
        logit = -3.6 + .008 * length + .65 * contacts + .5 * (channel == "email") + .3 * (tier == "premium")
        probability = 1 / (1 + math.exp(-logit))
        label = int(generator.random() < probability)
        tickets.append({"ticket_id": f"ticket_{index:04d}",
                        "message_length": "" if generator.random() < .06 else length,
                        "previous_contacts": contacts,
                        "channel": "" if generator.random() < .04 else channel,
                        "customer_tier": "" if generator.random() < .03 else tier,
                        "needs_follow_up": label})
    write_csv("tickets.csv", tickets)
    print("Đã tạo 240 ca phục vụ và 960 ticket giả lập trong data/.")
    print("Chỉ chạy lại khi muốn tái tạo CSV; train không tự chạy bộ sinh này.")


if __name__ == "__main__":
    main()
