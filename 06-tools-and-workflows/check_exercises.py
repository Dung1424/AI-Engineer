"""Kiểm bài code;không tự đánh dấu phần giải thích đã hiểu."""

import argparse, hashlib, importlib.util, json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULES = {
    "01": "01-tools-and-workflows",
    "02": "02-contracts-and-permissions",
    "03": "03-workflow-and-state",
    "04": "04-errors-and-recovery",
    "05": "05-idempotency-and-transactions",
    "06": "06-bounded-agents",
    "07": "07-tracing-and-evaluation",
    "08": "08-report-project-and-api",
}


def rejects(function, *args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError("Đầu vào sai cần báo ValueError.")


def check_01(module):
    assert module.line_total(3, "0.10") == "0.30"
    assert module.line_total(2, "10.10") == "20.20"
    rejects(module.line_total, True, "1.00")
    rejects(module.line_total, 2, "NaN")
    rejects(module.line_total, 0, "1.00")


def check_02(module):
    good = {"name": "aggregate_sales", "arguments": {"group_by": "region"}}
    assert module.parse_tool_call(good, {"aggregate_sales"}) == good
    rejects(module.parse_tool_call, good, {"validate_sales"})
    rejects(module.parse_tool_call, {"name": "x", "arguments": "{}"}, {"x"})
    rejects(module.parse_tool_call, {**good, "extra": 1}, {"aggregate_sales"})


def check_03(module):
    assert module.next_state("created", "validate_ok") == "validated"
    assert module.next_state("awaiting_review", "reject") == "rejected"
    assert module.next_state("approved", "publish_ok") == "completed"
    assert (
        module.report_hash("Báo cáo") == hashlib.sha256("Báo cáo".encode()).hexdigest()
    )
    rejects(module.next_state, "awaiting_review", "publish_ok")
    rejects(module.next_state, "completed", "cancel")
    rejects(module.report_hash, " ")


def check_04(module):
    assert module.retryable("ToolTimeout") is True
    assert module.retryable("PermanentToolError") is False
    assert module.retry_delays(5, 0.5, 2) == [0.5, 1, 2, 2]
    assert module.retry_delays(1, 0.5, 2) == []
    rejects(module.retryable, "Unknown")
    rejects(module.retry_delays, 0, 0.5, 2)
    rejects(module.retry_delays, 2, math.nan, 2)


def check_05(module):
    expected = hashlib.sha256(
        json.dumps(
            {
                "dataset_id": "sample-sales",
                "snapshot_sha256": "a" * 64,
                "workflow_version": 1,
            },
            sort_keys=True,
        ).encode()
    ).hexdigest()
    assert module.request_fingerprint("sample-sales", "a" * 64, 1) == expected
    assert module.request_fingerprint("sample-sales", "b" * 64, 1) != expected
    assert module.check_expected_version(3, 3) is True
    rejects(module.check_expected_version, 3, 2)
    rejects(module.check_expected_version, 1, True)
    rejects(module.request_fingerprint, "sample-sales", "bad", 1)


def check_06(module):
    assert module.budget_allows(1, 2, 4, 4) is True
    assert module.budget_allows(4, 2, 4, 4) is False
    assert module.validate_tool_sequence(["validate_sales", "aggregate_sales"]) is True
    rejects(module.validate_tool_sequence, ["aggregate_sales"])
    rejects(module.validate_tool_sequence, ["publish_report"])
    rejects(module.budget_allows, -1, 0, 4, 4)


def check_07(module):
    assert module.reconcile(["24.00", "41.95", "25.50"], "91.45") is True
    assert module.reconcile(["1.00", "2.00"], "4.00") is False
    rejects(module.reconcile, ["NaN"], "1.00")
    rejects(module.reconcile, [], "0.00")


def check_08(module):
    assert module.validate_review("awaiting_review", "a" * 64, "a" * 64) is True
    rejects(module.validate_review, "awaiting_review", "a" * 64, "b" * 64)
    rejects(module.validate_review, "completed", "a" * 64, "a" * 64)
    rejects(module.validate_review, "awaiting_review", "bad", "bad")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--module", choices=MODULES)
    group.add_argument("--all", action="store_true")
    parser.add_argument(
        "--source", choices=["exercises", "solutions"], default="exercises"
    )
    args = parser.parse_args()
    selected = list(MODULES) if args.all else [args.module]
    passed = 0
    if args.source == "solutions":
        print("Đang kiểm đáp án;không tự hoàn thành bài của người học.")
    for number in selected:
        try:
            path = ROOT / MODULES[number] / f"{args.source}.py"
            spec = importlib.util.spec_from_file_location(
                f"flow_{number}_{args.source}", path
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            globals()[f"check_{number}"](module)
        except NotImplementedError as exc:
            print(f"CHƯA XONG | {number}: {exc}")
        except Exception as exc:
            print(f"CẦN SỬA | {number}: {type(exc).__name__}: {exc}")
        else:
            passed += 1
            print(f"ĐẠT | {number}: {MODULES[number]}")
    print(f"Kết quả: {passed}/{len(selected)} phần đạt kiểm tra code.")
    return 0 if passed == len(selected) else 1


if __name__ == "__main__":
    raise SystemExit(main())
