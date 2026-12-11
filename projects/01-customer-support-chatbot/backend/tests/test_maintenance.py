import hashlib
import json
import sqlite3
from pathlib import Path

import httpx
import pytest

from support_chat.maintenance import backup_database, probe_ollama, probe_python


def test_online_backup_reads_wal_and_restores_without_changing_source(tmp_path):
    source = tmp_path / "source.sqlite3"
    with sqlite3.connect(source) as writer:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("CREATE TABLE records(id INTEGER PRIMARY KEY, value TEXT)")
        writer.execute("INSERT INTO records(value) VALUES ('Nội dung thử')")
        writer.commit()
        report = backup_database(source, tmp_path / "backups")
        assert report["restore_verified"] is True
        assert report["snapshot"]["row_counts"] == {"records": 1}
        assert writer.execute("SELECT value FROM records").fetchone()[0] == "Nội dung thử"
    target = Path(report["backup"])
    assert hashlib.sha256(target.read_bytes()).hexdigest() == report["sha256"]
    assert json.loads(target.with_suffix(".json").read_text())["restore_verified"] is True
    second = backup_database(source, tmp_path / "backups")
    assert second["backup"] != report["backup"]
    assert not list((tmp_path / "backups").glob("*.partial"))


def test_backup_missing_or_corrupt_source_never_creates_empty_source(tmp_path):
    source = tmp_path / "missing.sqlite3"
    with pytest.raises(ValueError):
        backup_database(source, tmp_path / "backups")
    assert not source.exists()
    source.write_text("not-a-database")
    with pytest.raises(sqlite3.DatabaseError):
        backup_database(source, tmp_path / "backups")
    assert not list((tmp_path / "backups").glob("*.sqlite3"))
    assert not list((tmp_path / "backups").glob("*.partial"))


def test_probe_ollama_checks_real_protocol_without_accepting_arbitrary_hosts():
    requests = []

    def handler(request):
        requests.append(request.url.path)
        if request.url.path == "/api/version":
            return httpx.Response(200, json={"version": "fixture-version"})
        return httpx.Response(
            200, json={"models": [{"name": "fixture-model", "digest": "sha256:test", "size": 123}]}
        )

    with httpx.Client(
        base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handler)
    ) as client:
        with pytest.raises(ValueError):
            probe_ollama("https://example.com", client)
        assert requests == []
        report = probe_ollama("http://127.0.0.1:11434", client)
        assert report["ready"] is True
        assert report["models"][0]["digest"] == "sha256:test"
        assert requests == ["/api/version", "/api/tags"]


def test_probe_failure_is_blocked_not_demo():
    with httpx.Client(
        base_url="http://127.0.0.1:11434",
        transport=httpx.MockTransport(lambda request: httpx.Response(503)),
    ) as client:
        assert probe_ollama("http://127.0.0.1:11434", client)["ready"] is False
    assert probe_python("/not/an/interpreter")["ready"] is False
