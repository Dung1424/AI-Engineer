from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
from pathlib import Path
import pytest
from report_flow.config import DATA_DIR
from report_flow.engine import WorkflowEngine
from report_flow.errors import (
    ConflictError,
    NotFoundError,
    TransientToolError,
    PermanentToolError,
)
from report_flow.executor import ToolExecutor
from report_flow.repository import Repository
from report_flow.schemas import StartRequest
from report_flow.tools import REGISTRY, ToolContext


@pytest.fixture
def engine(tmp_path):
    return WorkflowEngine(Repository(tmp_path / "workflow.sqlite3"))


def start(engine, key="test-001", dataset="sample-sales"):
    return engine.start(StartRequest(request_key=key, dataset_id=dataset))


def to_review(engine, state):
    while state["status"] in {"created", "validated", "aggregated"}:
        state = engine.advance(state["run_id"], state["version"])
    return state


def test_happy_path_totals_approval_and_no_duplicate(engine):
    state = to_review(engine, start(engine))
    assert state["status"] == "awaiting_review"
    assert (
        state["aggregate"]["total"] == "91.45" and state["aggregate"]["quantity"] == 12
    )
    assert [group["total"] for group in state["aggregate"]["groups"]] == [
        "24.00",
        "41.95",
        "25.50",
    ]
    with pytest.raises(NotFoundError):
        engine.repository.publication(state["run_id"])
    approved = engine.review(
        state["run_id"], state["version"], "approve", state["draft"]["report_sha256"]
    )
    complete = engine.advance(approved["run_id"], approved["version"])
    again = engine.advance(complete["run_id"], complete["version"])
    assert complete == again and complete["status"] == "completed"
    publication = engine.repository.publication(complete["publication_id"])
    assert (
        hashlib.sha256(publication["markdown"].encode()).hexdigest()
        == state["draft"]["report_sha256"]
    )
    assert [event["kind"] for event in engine.repository.events(state["run_id"])].count(
        "published_local"
    ) == 1


def test_duplicate_start_reuses_run(engine):
    first = start(engine)
    second = start(engine)
    assert first == second
    assert len(engine.repository.events(first["run_id"])) == 1


def test_snapshot_survives_source_change_and_key_detects_conflict(
    engine, tmp_path, monkeypatch
):
    source = tmp_path / "sample-sales.csv"
    source.write_bytes((DATA_DIR / "sample-sales.csv").read_bytes())
    monkeypatch.setattr("report_flow.datasets.DATA_DIR", tmp_path)
    state = start(engine)
    source.write_text(source.read_text().replace("10.10", "99.99"))
    with pytest.raises(ConflictError):
        start(engine)
    final = to_review(engine, state)
    assert final["aggregate"]["total"] == "91.45"


def test_invalid_csv_stops_before_aggregate(engine):
    state = start(engine, dataset="invalid-sales")
    result = engine.advance(state["run_id"], state["version"])
    assert result["status"] == "failed" and result["aggregate"] is None
    assert not any(
        event["payload"].get("tool") == "aggregate_sales"
        for event in engine.repository.events(state["run_id"])
    )


def test_restart_reuses_committed_step(engine):
    state = start(engine)
    validated = engine.advance(state["run_id"], state["version"])
    restarted = WorkflowEngine(Repository(engine.repository.path))
    state = to_review(restarted, validated)
    attempts = [
        event
        for event in restarted.repository.events(state["run_id"])
        if event["kind"] == "tool_attempt"
    ]
    assert [event["payload"]["tool"] for event in attempts] == [
        "validate_sales",
        "aggregate_sales",
        "render_report",
    ]


def test_stale_version_and_competing_advances(engine):
    state = start(engine)

    def advance():
        try:
            return engine.advance(state["run_id"], 0)["status"]
        except ConflictError:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: advance(), range(2)))
    assert sorted(outcomes) == ["conflict", "validated"]
    attempts = [
        event
        for event in engine.repository.events(state["run_id"])
        if event["kind"] == "tool_attempt"
    ]
    assert len(attempts) == 1


def test_review_wrong_hash_and_reject(engine):
    state = to_review(engine, start(engine))
    with pytest.raises(ConflictError):
        engine.review(state["run_id"], state["version"], "approve", "0" * 64)
    rejected = engine.review(
        state["run_id"], state["version"], "reject", state["draft"]["report_sha256"]
    )
    with pytest.raises(ConflictError):
        engine.advance(rejected["run_id"], rejected["version"])
    with pytest.raises(NotFoundError):
        engine.repository.publication(state["run_id"])


def test_cancel_stops_progress(engine):
    state = start(engine)
    cancelled = engine.cancel(state["run_id"], state["version"])
    assert cancelled["status"] == "cancelled"
    with pytest.raises(ConflictError):
        engine.advance(state["run_id"], cancelled["version"])


def test_retry_only_transient_and_resume(tmp_path):
    calls = []

    def flaky(context, args):
        calls.append(1)
        if len(calls) <= 2:
            raise TransientToolError("Tạm thời chưa sẵn sàng.")
        return REGISTRY["validate_sales"].handler(context, args)

    registry = {
        **REGISTRY,
        "validate_sales": replace(REGISTRY["validate_sales"], handler=flaky),
    }
    engine = WorkflowEngine(
        Repository(tmp_path / "runs.sqlite3"),
        ToolExecutor(registry=registry, max_attempts=2),
    )
    state = start(engine)
    blocked = engine.advance(state["run_id"], 0)
    assert blocked["status"] == "blocked" and len(calls) == 2
    resumed = engine.resume(state["run_id"], blocked["version"])
    result = engine.advance(state["run_id"], resumed["version"])
    assert result["status"] == "validated" and len(calls) == 3


def test_permanent_error_not_retried(tmp_path):
    calls = []

    def invalid(context, args):
        calls.append(1)
        raise PermanentToolError("Sai dữ liệu.")

    registry = {
        **REGISTRY,
        "validate_sales": replace(REGISTRY["validate_sales"], handler=invalid),
    }
    engine = WorkflowEngine(
        Repository(tmp_path / "runs.sqlite3"), ToolExecutor(registry=registry)
    )
    state = start(engine)
    result = engine.advance(state["run_id"], 0)
    assert result["status"] == "failed" and len(calls) == 1


def test_sqlite_publication_and_checkpoint_rollback_together(engine, monkeypatch):
    state = to_review(engine, start(engine))
    state = engine.review(
        state["run_id"], state["version"], "approve", state["draft"]["report_sha256"]
    )
    original = engine.repository.save

    def crash(connection, current):
        if current["status"] == "completed":
            raise RuntimeError("Mô phỏng crash trước commit.")
        return original(connection, current)

    monkeypatch.setattr(engine.repository, "save", crash)
    with pytest.raises(RuntimeError):
        engine.advance(state["run_id"], state["version"])
    assert engine.repository.get(state["run_id"])["status"] == "approved"
    with pytest.raises(NotFoundError):
        engine.repository.publication(state["run_id"])
    monkeypatch.setattr(engine.repository, "save", original)
    assert engine.advance(state["run_id"], state["version"])["status"] == "completed"


def test_step_budget_stops_repeated_failures(tmp_path):
    def unavailable(context, args):
        raise TransientToolError("Unavailable")

    registry = {
        **REGISTRY,
        "validate_sales": replace(REGISTRY["validate_sales"], handler=unavailable),
    }
    engine = WorkflowEngine(
        Repository(tmp_path / "runs.sqlite3"),
        ToolExecutor(registry=registry, max_attempts=1),
    )
    state = start(engine)
    for _ in range(8):
        state = engine.advance(state["run_id"], state["version"])
        assert state["status"] == "blocked"
        state = engine.resume(state["run_id"], state["version"])
    final = engine.advance(state["run_id"], state["version"])
    assert final["status"] == "failed" and final["error"]["type"] == "budget_exhausted"
