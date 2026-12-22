"""Chạy trọn API, worker và model thật trên hai CSV hư cấu; không phải benchmark production."""

import json
import tempfile
import time
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from signal_lab.cli import initialize_database
from signal_lab.config import BACKEND_ROOT, Settings
from signal_lab.main import create_app


def require(response):
    if not response.is_success:
        raise RuntimeError(f"API {response.status_code}: {response.text}")
    return response.json()


def wait(client, run_id):
    deadline = time.monotonic() + 130
    while time.monotonic() < deadline:
        detail = require(client.get(f"/api/runs/{run_id}"))
        if detail["status"] == "ready":
            return detail
        if detail["status"] not in {"queued", "running"}:
            raise RuntimeError(detail["error"])
        time.sleep(0.05)
    raise RuntimeError("Huấn luyện chưa hoàn tất trong giới hạn.")


def main():
    results = []
    with tempfile.TemporaryDirectory(prefix="signal-eval-") as directory:
        settings = Settings(database_path=Path(directory) / "evaluation.sqlite3")
        initialize_database(settings)
        with TestClient(create_app(settings), base_url="http://localhost") as client:
            for name in ["support-load", "shifted-load", "flash-sale-incidents"]:
                dataset = require(client.post(f"/api/samples/{name}"))["dataset"]
                command = {"request_id": uuid.uuid4().hex, "tail_percent": 5}
                ack = require(client.post(f"/api/datasets/{dataset['id']}/runs", json=command))
                run = wait(client, ack["run_id"])
                report = run["report"]
                scored = require(client.get(f"/api/runs/{run['id']}/rows?split=test"))
                row = scored["rows"][0]
                payload = {"request_id": uuid.uuid4().hex, "features": row["features"]}
                prediction = require(
                    client.post(f"/api/runs/{run['id']}/predictions", json=payload)
                )["prediction"]
                assert abs(prediction["result"]["predicted"] - row["predicted"]) < 1e-9
                assert prediction["result"]["artifact_hash"] == run["artifact_hash"]
                assert require(client.post(f"/api/datasets/{dataset['id']}/runs", json=command))[
                    "duplicate"
                ]
                assert require(client.post(f"/api/runs/{run['id']}/predictions", json=payload))[
                    "duplicate"
                ]
                exported = require(client.get(f"/api/runs/{run['id']}/export"))
                assert len(exported["rows"]) == 718
                md_response = client.get(f"/api/runs/{run['id']}/export?format=markdown")
                assert md_response.is_success and "Báo cáo Đánh giá Mô hình" in md_response.text
                brief = require(
                    client.post(f"/api/runs/{run['id']}/brief", json={"mode": "deterministic"})
                )
                false_negatives = require(
                    client.get(f"/api/runs/{run['id']}/rows?mode=false_negatives")
                )
                assert false_negatives["total"] == report["alert_evaluation"]["test"]["fn"]
                results.append(
                    {
                        "sample": name,
                        "dataset_hash": dataset["hash"],
                        "artifact_hash": run["artifact_hash"],
                        "duration_ms": run["duration_ms"],
                        "selected_model": report["selected_model"],
                        "split": report["split"],
                        "purged_records": report["purged_records"],
                        "validation": report["validation"],
                        "test": report["test"],
                        "test_improvement_percent": report["test_improvement_percent"],
                        "interval_half_width": report.get("interval_half_width"),
                        "interval_coverage_test": report.get("interval_coverage_test"),
                        "drift": report.get("drift"),
                        "threshold": report["threshold"],
                        "alert_evaluation": report["alert_evaluation"],
                        "ops_verdict": brief["verdict"],
                        "prediction_roundtrip": True,
                        "idempotent_replay": True,
                        "exported_rows": len(exported["rows"]),
                        "warnings": report["warnings"],
                    }
                )
                print(
                    name,
                    "model:",
                    report["selected_model"],
                    "test MAE:",
                    report["test"][report["selected_model"]]["mae"],
                    "PSI:",
                    report.get("drift", {}).get("max_psi"),
                    "bỏ sót:",
                    false_negatives["total"],
                    flush=True,
                )
    path = BACKEND_ROOT / "runtime/evaluation-report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "scope": "Synthetic hourly data, actual scikit-learn training and API subprocess; not production benchmark",
                "sklearn_version": report["sklearn_version"],
                "seed": 42,
                "tail_percent": 5,
                "cases": results,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    print("Đã lưu:", path, flush=True)


if __name__ == "__main__":
    main()
