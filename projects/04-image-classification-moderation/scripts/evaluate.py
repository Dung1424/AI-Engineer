"""Chạy model thật trên 4 fixture, kiểm chất lượng và lưu cả các nhãn có thể sai."""

import json
import tempfile
from pathlib import Path

from image_review.config import Settings
from image_review.providers.image_worker import process
from image_review.services.images import SAMPLES

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SIGNALS = {
    "flower": [],
    "architecture": [],
    "dark": ["dark_image"],
    "blurred": ["low_detail"],
}


def main():
    settings = Settings(_env_file=None)
    results = []
    with tempfile.TemporaryDirectory(prefix="lens-evaluation-") as directory:
        for sample_id, sample in SAMPLES.items():
            analysis = process(
                ROOT / "backend/data/samples" / sample["filename"],
                Path(directory) / (sample_id + ".jpg"),
                settings.model_directory,
                False,
                settings.safety_directory,
            )
            codes = {signal.code for signal in analysis.signals}
            passed = (
                analysis.classification.status == "ready"
                and set(EXPECTED_SIGNALS[sample_id]) <= codes
                and "content_not_assessed" in codes
            )
            results.append(
                {
                    "id": sample_id,
                    "description": sample["description"],
                    "pipeline_passed": passed,
                    "expected_quality_signals": EXPECTED_SIGNALS[sample_id],
                    "analysis": analysis.model_dump(),
                }
            )
    report = {
        "scope": "Pipeline and quality checks on 2 public photos and 2 derivatives; not accuracy or safety validation",
        "total": len(results),
        "pipeline_passed": sum(result["pipeline_passed"] for result in results),
        "results": results,
    }
    output = ROOT / "backend/runtime/evaluation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Pipeline đạt {report['pipeline_passed']}/{report['total']} ảnh mẫu. Báo cáo: {output}")
    for result in results:
        predictions = result["analysis"]["classification"]["predictions"]
        print(result["id"], "→", predictions[0]["label"] if predictions else "chưa có nhãn")
    print("Không dùng tỷ lệ pipeline đạt làm độ chính xác phân loại hoặc kiểm duyệt.")
    return 0 if report["pipeline_passed"] == report["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
