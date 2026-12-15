"""Đánh giá đa tầng độc lập UI: phân loại, trích xuất trường/dòng hàng và kiểm tra nghiệp vụ."""

import json
from pathlib import Path

from document_intake.domain.schemas import Page
from document_intake.domain.validation import validate_fields
from document_intake.services.extraction import (
    classify_document_rules,
    extract_fields,
    extract_line_items_rules,
)

ROOT = Path(__file__).resolve().parents[1]


def main():
    cases = json.loads((ROOT / "backend/data/evaluation-cases.json").read_text(encoding="utf-8"))
    results = []
    classified_correct = 0
    total_fields = 0
    matched_fields = 0
    validation_exact = 0

    for case in cases:
        text = case.get("text", "")
        if case.get("sample"):
            text = (ROOT / "backend/data/samples" / case["sample"]).read_text(encoding="utf-8")
        if case.get("replace"):
            text = text.replace(*case["replace"])
        text += case.get("append", "")
        page = Page(number=1, text=text, method="text")
        predicted_kind, confidence = classify_document_rules([page])
        if predicted_kind == case["kind"]:
            classified_correct += 1
        fields = extract_fields(case["kind"], [page])
        line_items = extract_line_items_rules([page]) if case["kind"] == "invoice" else []
        checks = validate_fields(case["kind"], fields, line_items)
        values = {field.key: field.normalized for field in fields}
        actual_errors = sorted({check.code for check in checks if check.severity == "error"})
        field_results = {
            key: {"expected": value, "actual": values.get(key), "match": values.get(key) == value}
            for key, value in case["expected"].items()
        }
        total_fields += len(field_results)
        matched_fields += sum(item["match"] for item in field_results.values())
        validation_ok = actual_errors == sorted(case["expected_errors"])
        if validation_ok:
            validation_exact += 1
        items_ok = (
            len(line_items) == case["expected_line_items"]
            if "expected_line_items" in case
            else True
        )
        evidence_ok = all(
            text[item.start : item.end] == item.quote for field in fields for item in field.evidence
        )
        passed = (
            all(item["match"] for item in field_results.values())
            and validation_ok
            and items_ok
            and evidence_ok
        )
        results.append(
            {
                "id": case["id"],
                "split": case["split"],
                "passed": passed,
                "classification": {
                    "expected": case["kind"],
                    "actual": predicted_kind,
                    "confidence": confidence,
                    "match": predicted_kind == case["kind"],
                },
                "fields": field_results,
                "line_items_count": len(line_items),
                "actual_errors": actual_errors,
                "evidence_ok": evidence_ok,
            }
        )

    report = {
        "scope": "12 synthetic Vietnamese invoice/contract cases; multi-stage rules/validation eval (not OCR benchmark)",
        "cases": len(results),
        "passed": sum(result["passed"] for result in results),
        "stages": {
            "classification_accuracy": round(classified_correct / max(1, len(results)), 4),
            "field_exact_match": round(matched_fields / max(1, total_fields), 4),
            "validation_exact_match": round(validation_exact / max(1, len(results)), 4),
        },
        "results": results,
    }
    output = ROOT / "backend/runtime/evaluation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Đạt {report['passed']}/{report['cases']} tình huống | "
        f"Phân loại: {report['stages']['classification_accuracy'] * 100:.1f}% · "
        f"Trường: {report['stages']['field_exact_match'] * 100:.1f}% · "
        f"Kiểm tra: {report['stages']['validation_exact_match'] * 100:.1f}%"
    )
    print(f"Báo cáo: {output}")
    return 0 if report["passed"] == report["cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
