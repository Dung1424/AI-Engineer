"""Đánh giá tự động 5 kịch bản cốt lõi của Mây Vision (Geometry, Dwell Time, Retail, Parking, Warehouse)."""

import json
import tempfile
from pathlib import Path

from video_analytics.config import Settings
from video_analytics.domain.geometry import detect_line_crossing, point_in_polygon
from video_analytics.domain.rules import RuleEvaluationEngine, TrackedDetection
from video_analytics.providers.detector import YoloByteTrackProvider
from video_analytics.providers.sample_generator import ensure_sample_videos
from video_analytics.services.pipeline import VideoAnalysisPipeline


def main() -> int:
    results = []
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        samples = ensure_sample_videos(tmp / "samples")
        cfg = Settings(runtime_dir=str(tmp))
        detector = YoloByteTrackProvider(cfg)
        pipeline = VideoAnalysisPipeline(detector_provider=detector, runtime_dir=tmp)

        # Ca 1: Toán hình học Point-in-Polygon & Oriented Line Crossing
        poly = [(0.5, 0.2), (0.9, 0.2), (0.9, 0.8), (0.5, 0.8)]
        ok_geo = (
            point_in_polygon((0.7, 0.5), poly)
            and not point_in_polygon((0.2, 0.5), poly)
            and detect_line_crossing((0.3, 0.5), (0.6, 0.5), (0.45, 0.1), (0.45, 0.9))
            != detect_line_crossing((0.6, 0.5), (0.3, 0.5), (0.45, 0.1), (0.45, 0.9))
        )
        results.append({"case": "geometry_invariants", "passed": ok_geo})

        # Ca 2: Lọc báo động giả nhờ Dwell Time + Chống đếm lặp Tripwire
        rules = [
            {
                "id": "R-LINE",
                "name": "Cửa",
                "rule_type": "tripwire_line",
                "points": [[0.5, 0.1], [0.5, 0.9]],
                "target_classes": ["person"],
                "min_dwell_sec": 0.0,
                "cooldown_sec": 3.0,
                "enabled": True,
            },
            {
                "id": "R-ZONE",
                "name": "Vùng cấm",
                "rule_type": "polygon_intrusion",
                "points": [[0.6, 0.2], [0.95, 0.2], [0.95, 0.8], [0.6, 0.8]],
                "target_classes": ["person"],
                "min_dwell_sec": 1.5,
                "cooldown_sec": 4.0,
                "enabled": True,
            },
        ]
        eng = RuleEvaluationEngine(rules=rules, width=1000, height=500)
        # Đi lướt nhanh 0.6s qua vùng cấm -> không được báo động
        e1 = eng.process_frame([TrackedDetection(1, "person", 0.9, (680, 100, 740, 250))], 0.0, 0)
        e2 = eng.process_frame([TrackedDetection(1, "person", 0.9, (680, 100, 740, 250))], 0.6, 1)
        e3 = eng.process_frame([TrackedDetection(1, "person", 0.9, (200, 100, 260, 250))], 1.0, 2)
        # Ở lâu 2.0s trong vùng cấm -> phải báo đúng 1 lần (cooldown 4s)
        e4 = eng.process_frame([TrackedDetection(2, "person", 0.9, (700, 100, 760, 250))], 2.0, 3)
        e5 = eng.process_frame([TrackedDetection(2, "person", 0.9, (700, 100, 760, 250))], 3.7, 4)
        e6 = eng.process_frame([TrackedDetection(2, "person", 0.9, (700, 100, 760, 250))], 4.2, 5)
        ok_rules = (
            len(e1) == 0
            and len(e2) == 0
            and any(e.event_type.startswith("line_") for e in e3)
            and len(e4) == 0
            and len([e for e in e5 if e.event_type == "zone_intrusion"]) == 1
            and len(e6) == 0
        )
        results.append({"case": "dwell_time_and_cooldown_filter", "passed": ok_rules})

        # Ca 3, 4, 5: Chạy trọn pipeline trên 3 video mẫu (Retail, Parking, Warehouse)
        for sample in samples:
            video = {**sample, "rules": sample["default_rules"]}
            out = pipeline.run(
                job_id=f"EVAL-{sample['scenario_type']}",
                video=video,
                engine="motion_tracker",
                target_fps=7.5,
                confidence_threshold=0.35,
            )
            m = out["metrics"]
            passed = (
                Path(out["annotated_video_path"]).is_file()
                and m["unique_tracks"] >= 2
                and (m["total_in"] + m["total_out"]) >= 2
                and m["total_intrusions"] >= 1
                and all(Path(e["snapshot_path"]).is_file() for e in out["events"])
            )
            results.append(
                {
                    "case": f"sample_{sample['scenario_type']}",
                    "passed": passed,
                    "metrics": {
                        "unique_tracks": m["unique_tracks"],
                        "total_in": m["total_in"],
                        "total_out": m["total_out"],
                        "total_intrusions": m["total_intrusions"],
                        "events": len(out["events"]),
                    },
                }
            )

    report_path = (
        Path(__file__).resolve().parents[1] / "backend" / "runtime" / "evaluation-report.json"
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    all_passed = all(r["passed"] for r in results)
    payload = {"all_passed": all_passed, "cases": len(results), "results": results}
    report_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"all_passed": all_passed, "cases": len(results), "report": str(report_path)}))
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
