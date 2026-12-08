"""CLI theo từng bước; review cần hash/version của bản đã xem."""

import argparse
import json
from pathlib import Path
from report_flow.config import DATABASE_PATH
from report_flow.engine import WorkflowEngine
from report_flow.repository import Repository
from report_flow.schemas import StartRequest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DATABASE_PATH)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start")
    start.add_argument(
        "--dataset", choices=["sample-sales", "invalid-sales"], default="sample-sales"
    )
    start.add_argument("--request-key", required=True)
    for name in ["inspect", "events", "run-to-review"]:
        sub = commands.add_parser(name)
        sub.add_argument("--run-id", required=True)
    for name in ["advance", "resume", "cancel", "review"]:
        sub = commands.add_parser(name)
        sub.add_argument("--run-id", required=True)
        sub.add_argument("--expected-version", required=True, type=int)
        if name == "review":
            sub.add_argument("--decision", choices=["approve", "reject"], required=True)
            sub.add_argument("--report-sha256", required=True)
    args = parser.parse_args()
    repository = Repository(args.db)
    engine = WorkflowEngine(repository)
    if args.command == "start":
        result = engine.start(
            StartRequest(dataset_id=args.dataset, request_key=args.request_key)
        )
    elif args.command == "inspect":
        result = repository.get(args.run_id)
    elif args.command == "events":
        result = repository.events(args.run_id)
    elif args.command == "run-to-review":
        result = repository.get(args.run_id)
        for _ in range(8):
            if result["status"] not in {"created", "validated", "aggregated"}:
                break
            result = engine.advance(args.run_id, result["version"])
    elif args.command == "review":
        result = engine.review(
            args.run_id, args.expected_version, args.decision, args.report_sha256
        )
    else:
        result = getattr(engine, args.command)(args.run_id, args.expected_version)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
