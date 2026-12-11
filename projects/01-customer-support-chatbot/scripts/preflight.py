"""Kiểm môi trường M0 và tùy chọn tạo bản backup đã thử phục hồi."""

import argparse
import json
from pathlib import Path

from support_chat.maintenance import backup_database, preflight

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", type=Path, default=ROOT / "backend/runtime/venv312/bin/python")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--backup", action="store_true")
    args = parser.parse_args()
    report = preflight(ROOT, args.python, args.ollama_url)
    if args.backup:
        report["database_backup"] = backup_database(
            ROOT / "backend/runtime/support.sqlite3", ROOT / "backend/runtime/backups"
        )
    destination = ROOT / "backend/runtime/m0-preflight.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print("Đã lưu kiểm tra M0:", destination.relative_to(ROOT))
    for blocker in report["blockers"]:
        print("Còn thiếu:", blocker)
    if args.backup:
        print("Backup đã thử phục hồi:", report["database_backup"]["restore_verified"])
    return 0 if report["target_python"]["ready"] and report["ollama"]["ready"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
