"""Chạy model tự viết và xuất các kết quả để đối chiếu."""

import argparse
import csv
import importlib
import json
import os
from pathlib import Path

import numpy as np

STAGE = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(STAGE / ".matplotlib-cache"))


def save_plots(output, x_train, y_train, x_test, y_test, model):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    history = model["loss_history"]
    visible_steps = min(61, len(history))
    figure, axis = plt.subplots(figsize=(8, 4.5), layout="constrained")
    axis.plot(range(visible_steps), history[:visible_steps], color="#167C72", linewidth=2)
    axis.set(title="Loss trong các bước đầu", xlabel="Số bước cập nhật", ylabel="MSE trên train")
    axis.grid(alpha=.2)
    figure.savefig(output / "loss_curve.png", dpi=160)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(8, 4.5), layout="constrained")
    axis.scatter(x_train, y_train, color="#167C72", label="Dữ liệu train", zorder=3)
    axis.scatter(x_test, y_test, color="#D18A3B", marker="s", label="Dữ liệu test giữ riêng", zorder=3)
    domain = np.linspace(min(x_train.min(), x_test.min()), max(x_train.max(), x_test.max()) + 1, 100)
    axis.plot(domain, model["weight"] * domain + model["bias"], color="#506C8E", label="Đường dự đoán")
    axis.set(title="Model sau khi học", xlabel="x", ylabel="y")
    axis.legend()
    axis.grid(alpha=.2)
    figure.savefig(output / "fit_curve.png", dpi=160)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=["exercises", "solutions"], default="exercises")
    parser.add_argument("--learning-rate", type=float, default=0.05)
    parser.add_argument("--steps", type=int, default=800)
    parser.add_argument("--output", type=Path, default=STAGE / "outputs" / "linear-regression")
    args = parser.parse_args()
    implementation = importlib.import_module(args.source)
    with (STAGE / "data" / "linear_samples.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    train = [row for row in rows if row["split"] == "train"]
    test = [row for row in rows if row["split"] == "test"]
    x_train = np.array([float(row["x"]) for row in train])
    y_train = np.array([float(row["y"]) for row in train])
    x_test = np.array([float(row["x"]) for row in test])
    y_test = np.array([float(row["y"]) for row in test])
    try:
        model = implementation.fit_linear_regression(x_train, y_train, args.learning_rate, args.steps)
        train_predictions = implementation.predict(x_train, model["weight"], model["bias"])
        test_predictions = implementation.predict(x_test, model["weight"], model["bias"])
        report = {
            "parameters": {"weight": float(model["weight"]), "bias": float(model["bias"])},
            "settings": {"learning_rate": args.learning_rate, "steps": args.steps},
            "initial_train_mse": float(model["loss_history"][0]),
            "train_mse": float(implementation.mean_squared_error(y_train, train_predictions)),
            "test_mse": float(implementation.mean_squared_error(y_test, test_predictions)),
            "prediction_for_x6": float(implementation.predict(np.array([6.]), model["weight"], model["bias"])[0]),
        }
        report_text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    except NotImplementedError as exc:
        print("CHƯA XONG:", exc)
        return 1
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        print("CẦN KIỂM TRA:", exc)
        return 1

    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(report_text + "\n", encoding="utf-8")
    with (output / "loss_history.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["step", "train_mse"])
        writer.writerows(enumerate(model["loss_history"]))
    with (output / "predictions.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["x", "y", "split", "prediction"])
        for row in rows:
            prediction = float(implementation.predict(np.array([float(row["x"])]), model["weight"], model["bias"])[0])
            writer.writerow([row["x"], row["y"], row["split"], prediction])
    save_plots(output, x_train, y_train, x_test, y_test, model)
    print(f"Tham số học được: weight={model['weight']:.6f}, bias={model['bias']:.6f}")
    print(f"MSE train: {report['train_mse']:.8g}; MSE test: {report['test_mse']:.8g}")
    print(f"Dự đoán tại x=6: {report['prediction_for_x6']:.6f}")
    print("Kết quả:", output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
