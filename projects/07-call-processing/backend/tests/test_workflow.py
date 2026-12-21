from conftest import authenticate, edit_input, job_input, run_job, sample, wait_job
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from call_notes.repositories.models import CallRecord, Job, Report, ReviewEvent, Transcript


def test_correction_preserves_report_source_and_requires_new_summary(setup):
    client, _, _ = setup
    detail = run_job(client, sample(client))
    call_id, report_id = detail["id"], detail["report"]["id"]
    payload = edit_input(detail)
    payload["segments"][0]["text"] = "Khách muốn kiểm tra đơn hàng."
    updated = client.put(f"/api/calls/{call_id}/transcript", json=payload).json()
    assert updated["current_version"] == 2
    assert updated["report"] is None
    assert (
        updated["transcript"]["segments"][0]["start"]
        == detail["transcript"]["segments"][0]["start"]
    )
    assert updated["transcript"]["source"] == "manual"
    historical = client.get(f"/api/calls/{call_id}/reports/{report_id}").json()
    assert historical["transcript"]["version"] == 1
    assert historical["transcript"]["source"] == "reference"
    assert historical["report"]["transcript_version"] == 1
    export = client.get(f"/api/calls/{call_id}/reports/{report_id}/export")
    assert export.json() == historical
    assert "attachment" in export.headers["content-disposition"]
    assert client.put(f"/api/calls/{call_id}/transcript", json=payload).status_code == 409
    review = {"revision": updated["revision"], "status": "reviewed", "note": "Đã nghe lại nguồn."}
    assert (
        client.put(f"/api/calls/{call_id}/reports/{report_id}/review", json=review).status_code
        == 409
    )
    final = run_job(client, updated)
    assert final["report"]["transcript_version"] == 2
    assert len(final["reports"]) == 2


def test_job_retry_same_key_even_when_revision_has_changed(setup):
    client, _, pipeline = setup
    detail = sample(client)
    payload = job_input(detail)
    url = f"/api/calls/{detail['id']}/jobs"
    response = client.post(url, json=payload)
    job_id = response.json()["job_id"]
    final, job = wait_job(client, detail["id"], job_id)
    assert job["status"] == "succeeded"
    assert final["revision"] > payload["revision"]
    replay = client.post(url, json=payload)
    assert replay.json() == {"job_id": job_id, "duplicate": True}
    assert pipeline.calls == 1
    payload["provider"] = "cloudflare_whisper"
    conflict = client.post(url, json=payload)
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "idempotency_conflict"


def test_active_job_guards_and_failure_keeps_old_report(setup):
    client, _, pipeline = setup
    detail = run_job(client, sample(client))
    old_report = detail["report"]["id"]
    pipeline.gate.clear()
    pipeline.started.clear()
    pipeline.failure = True
    call_id = detail["id"]
    response = client.post(f"/api/calls/{call_id}/jobs", json=job_input(detail))
    assert pipeline.started.wait(2)
    active = client.get(f"/api/calls/{call_id}").json()
    assert (
        client.put(f"/api/calls/{call_id}/transcript", json=edit_input(active)).status_code == 409
    )
    assert client.post(f"/api/calls/{call_id}/jobs", json=job_input(active)).status_code == 409
    assert (
        client.request(
            "DELETE", f"/api/calls/{call_id}", json={"revision": active["revision"]}
        ).status_code
        == 409
    )
    pipeline.gate.set()
    final, job = wait_job(client, call_id, response.json()["job_id"])
    assert job["status"] == "failed" and job["error_code"] == "test_failure"
    assert final["report"]["id"] == old_report


def test_transcription_creates_version_and_invalidates_current_report(setup):
    client, _, _ = setup
    initial = run_job(client, sample(client))
    final = run_job(client, initial, "transcribe", "cloudflare_whisper")
    assert final["transcript"]["source"] == "cloudflare_whisper"
    assert final["current_version"] == 2 and final["report"] is None
    assert len(final["reports"]) == 1


def test_owner_isolation_for_read_write_audio_snapshots_exports(setup):
    client, app, _ = setup
    detail = run_job(client, sample(client))
    call_id, report_id = detail["id"], detail["report"]["id"]
    # Không mở lifespan thứ hai vì startup sẽ phục hồi các job còn dở.
    stranger = TestClient(app, base_url="http://localhost")
    authenticate(stranger, email="other@may.vn", name="Đội khác", password="OtherUser1234!")
    for path in [
        "",
        "/audio",
        "/transcripts/1",
        f"/reports/{report_id}",
        f"/reports/{report_id}/export",
    ]:
        assert stranger.get(f"/api/calls/{call_id}{path}").status_code == 404
    assert stranger.get("/api/workspace").json()["calls"] == []
    assert stranger.post(f"/api/calls/{call_id}/jobs", json=job_input(detail)).status_code == 404
    assert (
        stranger.put(f"/api/calls/{call_id}/transcript", json=edit_input(detail)).status_code == 404
    )
    assert (
        stranger.put(
            f"/api/calls/{call_id}/reports/{report_id}/review",
            json={"revision": detail["revision"], "status": "reviewed", "note": "Kiểm tra nguồn."},
        ).status_code
        == 404
    )
    assert (
        stranger.request(
            "DELETE", f"/api/calls/{call_id}", json={"revision": detail["revision"]}
        ).status_code
        == 404
    )
    stranger.close()


def test_review_revision_and_cascade_delete(setup):
    client, app, _ = setup
    detail = run_job(client, sample(client))
    call_id, report_id = detail["id"], detail["report"]["id"]
    payload = {"revision": detail["revision"], "status": "reviewed", "note": "Đã nghe lại toàn bộ."}
    url = f"/api/calls/{call_id}/reports/{report_id}/review"
    updated = client.put(url, json=payload).json()
    assert updated["report"]["review_status"] == "reviewed"
    assert client.put(url, json=payload).status_code == 409
    deleted = client.request(
        "DELETE", f"/api/calls/{call_id}", json={"revision": updated["revision"]}
    )
    assert deleted.status_code == 204 and not deleted.content
    with app.state.repository.session_factory() as session:
        for model in [CallRecord, Transcript, Report, Job, ReviewEvent]:
            assert session.scalar(select(func.count()).select_from(model)) == 0


def test_duplicate_sample_never_resets_corrected_transcript(setup):
    client, _, _ = setup
    detail = sample(client)
    payload = edit_input(detail)
    payload["segments"][0]["text"] = "Nội dung đã hiệu chỉnh."
    updated = client.put(f"/api/calls/{detail['id']}/transcript", json=payload).json()
    duplicate = client.post("/api/samples/vietnamese").json()
    assert duplicate["duplicate"]
    assert duplicate["call"]["current_version"] == updated["current_version"]
    assert (
        client.get(f"/api/calls/{detail['id']}").json()["transcript"]["segments"][0]["text"]
        == "Nội dung đã hiệu chỉnh."
    )


def test_strict_edit_shape_and_request_origin(setup):
    client, _, _ = setup
    detail = sample(client)
    url = f"/api/calls/{detail['id']}/transcript"
    payload = edit_input(detail)
    payload["segments"][0]["start"] = 999
    assert client.put(url, json=payload).status_code == 422
    payload = edit_input(detail)
    payload["segments"].reverse()
    assert client.put(url, json=payload).status_code == 422
    denied = client.post("/api/samples/english", headers={"Origin": "https://example.com"})
    assert denied.status_code == 403
    assert client.get("/api/workspace").headers["cache-control"] == "no-store"


def test_interrupted_job_does_not_resume_or_write_late_result(setup):
    client, app, pipeline = setup
    detail = sample(client)
    pipeline.gate.clear()
    response = client.post(f"/api/calls/{detail['id']}/jobs", json=job_input(detail))
    assert pipeline.started.wait(2)
    app.state.repository.interrupt_pending()
    pipeline.gate.set()
    final, job = wait_job(client, detail["id"], response.json()["job_id"])
    assert job["status"] == "interrupted"
    assert final["report"] is None
