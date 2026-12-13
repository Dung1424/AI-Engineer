"""Kiểm tra môi trường và backup online; không migrate hoặc seed dữ liệu."""

import hashlib
import json
import platform
import shutil
import sqlite3
import subprocess
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def database_summary(connection):
    integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        raise ValueError("Database không qua kiểm tra integrity; không coi backup là hợp lệ.")
    if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("Database có foreign key lỗi; không coi backup là hợp lệ.")
    tables = connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    counts = {}
    for (name,) in tables:
        quoted = '"' + name.replace('"', '""') + '"'
        counts[name] = connection.execute("SELECT COUNT(*) FROM " + quoted).fetchone()[0]
    return {"integrity": integrity, "row_counts": counts}


def backup_database(source, directory):
    """Tạo snapshot qua SQLite API rồi thử phục hồi trong RAM để đối chiếu."""
    source = Path(source).resolve()
    if not source.is_file():
        raise ValueError("Chưa có database nguồn; không tự tạo file rỗng thay dữ liệu.")
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    name = "support-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = directory / (name + "-" + uuid.uuid4().hex[:8] + ".sqlite3")
    temporary = destination.with_suffix(".partial")
    # mode=ro không làm thay đổi database nguồn hoặc tự tạo khi sai đường dẫn.
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
            with closing(sqlite3.connect(temporary)) as snapshot:
                original.backup(snapshot)
                snapshot_summary = database_summary(snapshot)
        with closing(sqlite3.connect(temporary.as_uri() + "?mode=ro", uri=True)) as snapshot:
            with closing(sqlite3.connect(":memory:")) as restored:
                snapshot.backup(restored)
                restored_summary = database_summary(restored)
        if restored_summary != snapshot_summary:
            raise ValueError("Bản phục hồi không khớp snapshot; giữ nguyên database nguồn.")
        temporary.rename(destination)
        destination.chmod(0o600)
        digest = hashlib.sha256(destination.read_bytes()).hexdigest()
        result = {
            "created_at": utc_now(),
            "source": str(source),
            "backup": str(destination),
            "sha256": digest,
            "bytes": destination.stat().st_size,
            "snapshot": snapshot_summary,
            "restore_verified": True,
        }
        destination.with_suffix(".json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
        )
        return result
    finally:
        temporary.unlink(missing_ok=True)


def probe_python(executable):
    script = (
        "import json,sys,sqlite3; from importlib.metadata import version; "
        "print(json.dumps({'version':list(sys.version_info[:3]),"
        "'sqlite':sqlite3.sqlite_version,'packages':"
        "{p:version(p) for p in ['fastapi','httpx','pydantic','SQLAlchemy','pytest']}}))"
    )
    try:
        process = subprocess.run(
            [str(executable), "-c", script], capture_output=True, text=True, timeout=15
        )
        if process.returncode:
            return {"ready": False, "reason": "Interpreter thiếu dependency hoặc chạy lỗi."}
        result = json.loads(process.stdout)
        result["ready"] = result["version"][:2] == [3, 12]
        return result
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return {"ready": False, "reason": "Chưa chạy được Python mục tiêu."}


def probe_ollama(base_url, client=None):
    parsed = urlparse(base_url)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in {"", "/"}
    ):
        raise ValueError("M0 chỉ kiểm Ollama HTTP loopback, không gửi request ra dịch vụ ngoài.")
    owned_client = client is None
    client = client or httpx.Client(base_url=base_url, timeout=4, trust_env=False)
    try:
        version = client.get("/api/version")
        version.raise_for_status()
        tags = client.get("/api/tags")
        tags.raise_for_status()
        return {
            "ready": True,
            "version": version.json()["version"],
            "models": [
                {"name": row["name"], "digest": row.get("digest"), "bytes": row.get("size")}
                for row in tags.json()["models"]
            ],
        }
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return {"ready": False, "reason": "Ollama chưa chạy hoặc phản hồi không hợp lệ."}
    finally:
        if owned_client:
            client.close()


def preflight(project_root, python_path, ollama_url):
    root = Path(project_root).resolve()
    disk = shutil.disk_usage(root)
    python = probe_python(python_path)
    ollama = probe_ollama(ollama_url)
    return {
        "created_at": utc_now(),
        "phase": "M0",
        "host": {"os": platform.system(), "architecture": platform.machine()},
        "launcher_python": platform.python_version(),
        "target_python": python,
        "disk_free_bytes": disk.free,
        "ollama": ollama,
        "benchmark_completed": False,
        "gate_passed": False,
        "blockers": [
            *([] if python["ready"] else ["Python 3.12 và dependency chưa sẵn sàng."]),
            *([] if ollama["ready"] else ["Cần khởi động Ollama trước khi đo model thật."]),
            "Chưa có benchmark model thật; preflight đạt không đồng nghĩa M0 hoàn thành.",
        ],
    }
