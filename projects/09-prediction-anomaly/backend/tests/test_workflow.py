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
    assert client.delete(f"/api/datasets/{dataset['id']}").status_code == 204
    with app.state.store.session_factory() as session:
        for model in [Dataset, Run, Prediction, Review]:
            assert session.scalar(select(func.count()).select_from(model)) == 0


def test_owner_scope_for_all_data_paths(setup):
    client, app, _ = setup
    dataset = sample(client)
    run = ready_run(client, dataset["id"])
    stranger = TestClient(app, base_url="http://localhost")
    for path in [
        f"/api/datasets/{dataset['id']}",
        f"/api/runs/{run['id']}",
        f"/api/runs/{run['id']}/rows",
        f"/api/runs/{run['id']}/export",
    ]:
        assert stranger.get(path).status_code == 404
    assert stranger.get("/api/workspace").json()["datasets"] == []
    assert stranger.post(f"/api/datasets/{dataset['id']}/runs", json=command()).status_code == 404
    features = client.get(f"/api/runs/{run['id']}/rows").json()["rows"][0]["features"]
    assert (
        stranger.post(
            f"/api/runs/{run['id']}/predictions",
            json={"request_id": uuid.uuid4().hex, "features": features},
        ).status_code
        == 404
    )
    assert (
        stranger.put(
            f"/api/runs/{run['id']}/rows/1/review",
            json={"revision": 0, "status": "confirmed", "note": "Kiểm tra nguồn dữ liệu."},
        ).status_code
        == 404
    )
    assert stranger.delete(f"/api/datasets/{dataset['id']}").status_code == 404
    stranger.close()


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
