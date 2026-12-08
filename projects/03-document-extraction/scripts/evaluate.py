"""Đánh giá nhỏ cho baseline trường/kiểm tra, không đo chất lượng OCR."""

import json
from pathlib import Path

from document_intake.domain.schemas import Page
from document_intake.domain.validation import validate_fields
from document_intake.services.extraction import extract_fields

ROOT = Path(__file__).resolve().parents[1]


def main():
    cases = json.loads((ROOT / "backend/data/evaluation-cases.json").read_text())
    results = []
    for case in cases:
        text = case.get("text", "")
        if case.get("sample"):
            text = (ROOT / "backend/data/samples" / case["sample"]).read_text(encoding="utf-8")
        if case.get("replace"):
            text = text.replace(*case["replace"])
        text += case.get("append", "")
        page = Page(number=1, text=text, method="text")
        fields = extract_fields(case["kind"], [page])
        checks = validate_fields(case["kind"], fields)
        values = {field.key: field.normalized for field in fields}
        actual_errors = sorted({check.code for check in checks if check.severity == "error"})
        field_results = {
            key: {"expected": value, "actual": values.get(key), "match": values.get(key) == value}
            for key, value in case["expected"].items()
        }
        evidence_ok = all(
            text[item.start : item.end] == item.quote for field in fields for item in field.evidence
        )
        passed = (
            all(item["match"] for item in field_results.values())
            and actual_errors == sorted(case["expected_errors"])
            and evidence_ok
        )
        results.append(
            {
                "id": case["id"],
                "split": case["split"],
                "passed": passed,
                "fields": field_results,
                "actual_errors": actual_errors,
                "evidence_ok": evidence_ok,
            }
        )
    report = {
        "scope": "8 synthetic text cases; not an OCR benchmark",
        "cases": len(results),
        "passed": sum(result["passed"] for result in results),
        "results": results,
    }
    output = ROOT / "backend/runtime/evaluation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đạt {report['passed']}/{report['cases']} tình huống. Báo cáo: {output}")
    print(
        "Đây là kiểm tra baseline trên dữ liệu giả lập, chưa phải độ chính xác tài liệu/OCR thực tế."
    )
    return 0 if report["passed"] == report["cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
