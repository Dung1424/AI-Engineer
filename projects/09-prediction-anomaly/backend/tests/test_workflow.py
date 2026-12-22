import uuid

from conftest import command, ready_run, sample, wait_run
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from signal_lab.repositories.models import Dataset, Prediction, Review, Run


def test_run_replay_and_conflict(setup):
    client, _, pipeline = setup
    dataset = sample(client)
    payload = command()
    url = f"/api/datasets/{dataset['id']}/runs"
    ack = client.post(url, json=payload).json()
    detail = wait_run(client, ack["run_id"])
    assert detail["status"] == "ready"
    assert client.post(url, json=payload).json() == {"run_id": detail["id"], "duplicate": True}
    assert pipeline.calls == 1
    assert client.post(url, json={**payload, "tail_percent": 10}).status_code == 409
    assert "artifact" not in detail and len(detail["artifact_hash"]) == 64


def test_rows_predictions_review_export_and_cascade(setup):
    client, app, _ = setup
    dataset = sample(client)
    run = ready_run(client, dataset["id"])
    run_id = run["id"]
    rows = client.get(f"/api/runs/{run_id}/rows?split=test").json()
    row = rows["rows"][0]
    assert rows["total"] == 142 and len(rows["rows"]) == 25
    payload = {"request_id": uuid.uuid4().hex, "features": row["features"]}
    prediction = client.post(f"/api/runs/{run_id}/predictions", json=payload)
    assert prediction.status_code == 201, prediction.text
    prediction = prediction.json()["prediction"]
    assert abs(prediction["result"]["predicted"] - row["predicted"]) < 1e-9
    assert prediction["result"]["artifact_hash"] == run["artifact_hash"]
    retry = client.post(f"/api/runs/{run_id}/predictions", json=payload).json()
    assert retry["duplicate"] and retry["prediction"]["id"] == prediction["id"]
    assert (
        client.post(
            f"/api/runs/{run_id}/predictions",
            json={
                **payload,
                "features": {**row["features"], "hour": (row["features"]["hour"] + 1) % 24},
            },
        ).status_code
        == 409
    )
    alerts = client.get(f"/api/runs/{run_id}/rows?mode=alerts").json()
    alert = alerts["rows"][0]
    review = {"revision": 0, "status": "needs_context", "note": "Đã xem chỉ số, cần đối chiếu log."}
    url = f"/api/runs/{run_id}/rows/{alert['record']}/review"
    assert client.put(url, json=review).json()["revision"] == 1
    assert client.put(url, json=review).status_code == 409
    assert client.put(url, json={**review, "incident": 0}).status_code == 422
    exported = client.get(f"/api/runs/{run_id}/export").json()
    assert len(exported["rows"]) == 718 and exported["reviews"][0]["note"] == review["note"]
    assert exported["report"]["alert_evaluation"] == run["report"]["alert_evaluation"]
    assert (
        client.get(f"/api/runs/{run_id}/export?format=csv")
        .headers["content-type"]
        .startswith("text/csv")
    )
    md_res = client.get(f"/api/runs/{run_id}/export?format=markdown")
    assert md_res.status_code == 200
    assert md_res.headers["content-type"].startswith("text/markdown")
    assert "Báo cáo Đánh giá Mô hình" in md_res.text

    # Batch predict CSV endpoint
    batch_csv = (
        "observed_at,hour,day_of_week,active_users,requests_per_minute,error_rate,latency_ms,previous_tickets\n"
        "2026-10-01T00:00:00Z,10,1,1600,240,0.013,160,100\n"
        "2026-10-01T01:00:00Z,11,1,4900,760,0.118,790,320\n"
    ).encode("utf-8")
    batch_res = client.post(
        f"/api/runs/{run_id}/batch-predict",
        files={"file": ("batch.csv", batch_csv, "text/csv")},
    )
    assert batch_res.status_code == 200, batch_res.text
    batch_data = batch_res.json()
    assert batch_data["summary"]["total_rows"] == 2
    assert batch_data["summary"]["alert_count"] >= 1
    assert "max_psi" in batch_data["drift"]

    # Deterministic Ops Brief endpoint (offline)
    brief_res = client.post(f"/api/runs/{run_id}/brief", json={"mode": "deterministic"})
    assert brief_res.status_code == 200, brief_res.text
    brief_data = brief_res.json()
    assert brief_data["provider"] == "deterministic"
    assert brief_data["verdict"] in {"ready_to_deploy", "tune_threshold", "retrain_needed"}
    assert len(brief_data["findings"]) >= 3

    assert client.delete(f"/api/datasets/{dataset['id']}").status_code == 204
    with app.state.store.session_factory() as session:
        for model in [Dataset, Run, Prediction, Review]:
            assert session.scalar(select(func.count()).select_from(model)) == 0


def test_local_workspace_shared_and_not_found(setup):
    client, app, _ = setup
    dataset = sample(client)
    run = ready_run(client, dataset["id"])
    second = TestClient(app, base_url="http://localhost")
    # Local workspace: mọi client nội bộ nhìn thấy cùng dữ liệu học tập
    assert len(second.get("/api/workspace").json()["datasets"]) == 1
    assert second.get(f"/api/datasets/{dataset['id']}").status_code == 200
    assert second.get(f"/api/runs/{run['id']}").status_code == 200
    # Mẫu thứ 3 flash-sale-incidents tải được
    flash = second.post("/api/samples/flash-sale-incidents")
    assert flash.status_code == 201, flash.text
    # ID không tồn tại trả 404
    for path in [
        "/api/datasets/missing-id",
        "/api/runs/missing-id",
        "/api/runs/missing-id/rows",
        "/api/runs/missing-id/export",
    ]:
        assert second.get(path).status_code == 404
    assert second.delete("/api/datasets/missing-id").status_code == 404
    second.close()


def test_active_guard_failure_keeps_old_model_and_startup_interrupt(setup):
    client, app, pipeline = setup
    dataset = sample(client)
    old = ready_run(client, dataset["id"])
    pipeline.gate.clear()
    pipeline.started.clear()
    pipeline.failure = True
    ack = client.post(f"/api/datasets/{dataset['id']}/runs", json=command(10)).json()
    assert pipeline.started.wait(2)
    assert client.post(f"/api/datasets/{dataset['id']}/runs", json=command(3)).status_code == 409
    assert client.delete(f"/api/datasets/{dataset['id']}").status_code == 409
    pipeline.gate.set()
    assert wait_run(client, ack["run_id"])["status"] == "failed"
    assert client.get(f"/api/runs/{old['id']}").json()["artifact_hash"] == old["artifact_hash"]
    pipeline.gate.clear()
    pipeline.started.clear()
    ack = client.post(f"/api/datasets/{dataset['id']}/runs", json=command(1)).json()
    assert pipeline.started.wait(2)
    app.state.store.interrupt()
    pipeline.gate.set()
    assert wait_run(client, ack["run_id"])["status"] == "interrupted"


def test_strict_feature_contract_and_origin(setup):
    client, _, _ = setup
    dataset = sample(client)
    run = ready_run(client, dataset["id"])
    row = client.get(f"/api/runs/{run['id']}/rows").json()["rows"][0]
    payload = {"request_id": uuid.uuid4().hex, "features": {**row["features"], "incident": 1}}
    assert client.post(f"/api/runs/{run['id']}/predictions", json=payload).status_code == 422
    assert (
        client.post(
            "/api/samples/shifted-load", headers={"Origin": "https://example.com"}
        ).status_code
        == 403
    )
    assert client.get("/api/workspace").headers["cache-control"] == "no-store"
    assert client.get(f"/api/runs/{run['id']}/rows?mode=guess").status_code == 422
