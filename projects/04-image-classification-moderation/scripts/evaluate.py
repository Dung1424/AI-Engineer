"""Đánh giá đa tầng Mây Lens: chất lượng, quét QR OpenCV, dHash blocklist và Policy động."""

import io
import json
import tempfile
from pathlib import Path

from PIL import Image

from image_review.config import Settings
from image_review.domain.policy import evaluate
from image_review.domain.schemas import Analysis, PerceptualMatch, Policy
from image_review.providers.image_worker import process
from image_review.providers.phash import compute_dhash, hamming_distance
from image_review.providers.qr import detect_qr_codes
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
    hashes = {}
    with tempfile.TemporaryDirectory(prefix="lens-evaluation-") as directory:
        for sample_id, sample in SAMPLES.items():
            analysis = process(
                ROOT / "backend/data/samples" / sample["filename"],
                Path(directory) / (sample_id + ".jpg"),
                False,
                settings.safety_directory,
            )
            hashes[sample_id] = analysis.perceptual_hash
            codes = {signal.code for signal in analysis.signals}
            passed = (
                len(analysis.perceptual_hash) == 16
                and analysis.qr.found is False
                and set(EXPECTED_SIGNALS[sample_id]) <= codes
                and "content_not_assessed" in codes
            )
            results.append(
                {
                    "id": sample_id,
                    "stage": "local_triage_and_quality",
                    "description": sample["description"],
                    "pipeline_passed": passed,
                    "expected_quality_signals": EXPECTED_SIGNALS[sample_id],
                    "analysis": analysis.model_dump(),
                }
            )

        # Kiểm tra tầng 0: dHash phát hiện bản resize + nén lại JPEG của flower.jpg và kích hoạt blocklist_match.
        flower_path = ROOT / "backend/data/samples/flower.jpg"
        with Image.open(flower_path) as img:
            resized = img.convert("RGB").resize((320, 214), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            resized.save(buf, format="JPEG", quality=68)
            resized_hash = compute_dhash(Image.open(io.BytesIO(buf.getvalue())))
        dist = hamming_distance(hashes["flower"], resized_hash)
        match = PerceptualMatch(
            matched_image_id="rejected-flower",
            matched_name="flower.jpg",
            matched_status="rejected",
            hamming_distance=dist,
            is_blocklist=True,
        )
        parsed_flower = Analysis.model_validate(results[0]["analysis"])
        _, blk_signals, blk_rec, blk_risk, blk_prio, blk_blur = evaluate(
            parsed_flower.quality,
            parsed_flower.safety,
            policy=Policy(),
            perceptual_matches=[match],
        )
        blk_codes = {sig.code for sig in blk_signals}
        blocklist_ok = (
            dist <= 8
            and "blocklist_match" in blk_codes
            and blk_rec == "check_content"
            and blk_prio == "critical"
            and blk_risk >= 85
            and blk_blur is True
        )
        results.append(
            {
                "id": "dhash-blocklist-resized",
                "stage": "perceptual_blocklist",
                "description": "Ảnh resize + re-encode khác SHA-256 vẫn bị bắt blocklist_match và bật Blur Guard.",
                "pipeline_passed": blocklist_ok,
                "hamming_distance": dist,
                "risk_score": blk_risk,
                "priority": blk_prio,
            }
        )

        # Kiểm tra tầng 1: OpenCV QRCodeDetector giải mã được QR nhúng trên ảnh.
        import cv2
        import numpy as np

        encoder = cv2.QRCodeEncoder.create()
        matrix = encoder.encode("https://promo.example/eval-qr")
        scaled = cv2.resize(matrix, (200, 200), interpolation=cv2.INTER_NEAREST)
        canvas = np.full((280, 280, 3), 255, dtype=np.uint8)
        canvas[40:240, 40:240] = cv2.cvtColor(scaled, cv2.COLOR_GRAY2BGR)
        qr = detect_qr_codes(Image.fromarray(canvas))
        qr_ok = qr.found and "https://promo.example/eval-qr" in qr.payloads
        results.append(
            {
                "id": "opencv-qr-detector",
                "stage": "qr_detection",
                "description": "Tầng 1 OpenCV QRCodeDetector bắt chính xác mã QR và giải mã nội dung an toàn.",
                "pipeline_passed": qr_ok,
                "payloads": qr.payloads,
            }
        )

        # Kiểm tra tầng 3: Policy động nâng ngưỡng blur -> ảnh flower chuyển sang cờ low_detail.
        strict_policy = Policy(blur_threshold=500.0)
        _, strict_signals, strict_rec, _, strict_prio, _ = evaluate(
            parsed_flower.quality,
            parsed_flower.safety,
            policy=strict_policy,
        )
        strict_ok = (
            "low_detail" in {sig.code for sig in strict_signals}
            and strict_rec == "check_quality"
            and strict_prio in {"high", "critical"}
        )
        results.append(
            {
                "id": "dynamic-policy-strict-blur",
                "stage": "dynamic_policy",
                "description": "Đổi ngưỡng Policy blur_threshold=500 tự động gắn cờ low_detail và nâng mức ưu tiên.",
                "pipeline_passed": strict_ok,
                "priority": strict_prio,
            }
        )

    report = {
        "scope": "Multi-stage quality, QR detection, dHash blocklist and dynamic policy evaluation",
        "total": len(results),
        "pipeline_passed": sum(result["pipeline_passed"] for result in results),
        "results": results,
    }
    output = ROOT / "backend/runtime/evaluation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Đánh giá đa tầng đạt {report['pipeline_passed']}/{report['total']} tình huống. Báo cáo: {output}"
    )
    for result in results:
        status = "PASS" if result["pipeline_passed"] else "FAIL"
        if "analysis" in result:
            q = result["analysis"]["quality"]
            print(
                f"  [{status}] {result['id']} → {q['width']}x{q['height']} | sáng={q['brightness']:.0f} "
                f"| biên={q['sharpness']:.1f} | dHash={result['analysis']['perceptual_hash']}"
            )
        else:
            print(f"  [{status}] {result['id']} → {result['description']}")
    return 0 if report["pipeline_passed"] == report["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
