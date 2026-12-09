"""Đánh giá trên tương tác tương lai mô phỏng; giữ cùng bộ ứng viên cho mọi phương pháp."""

import json
from pathlib import Path

import numpy as np
from recommendation.config import Settings
from recommendation.domain.ranking import recommend
from recommendation.providers.dataset import load_dataset
from recommendation.providers.model import fit_model


def evaluate(dataset, model, top_k=5):
    metrics = {}
    cold_ids = {item_id for item_id, count in zip(model.ids, model.counts) if count == 0}
    for mode in ("popular", "content", "collaborative", "hybrid"):
        hits, recalls, reciprocal, cold_recalls, returned = [], [], [], [], set()
        user_rows = []
        for user_id, future in dataset.future.groupby("user_id"):
            training = dataset.training[dataset.training["user_id"] == user_id]
            states = []
            for item_id, history in training.groupby("item_id"):
                states.append(
                    {
                        "item_id": item_id,
                        "views": int((history["event_type"] == "view").any()),
                        "liked": bool((history["event_type"] == "like").any()),
                        "hidden": False,
                    }
                )
            seen = {state["item_id"] for state in states}
            truth = set(future["item_id"]) - seen
            if not truth:
                continue
            result = recommend(model, dataset.items, states, mode, None, True, top_k)
            predicted = [item["item_id"] for item in result["results"]]
            relevant = set(predicted) & truth
            first = next(
                (position for position, item in enumerate(predicted, 1) if item in truth), None
            )
            hits.append(float(bool(relevant)))
            recalls.append(len(relevant) / len(truth))
            reciprocal.append(1 / first if first else 0)
            cold_truth = truth & cold_ids
            if cold_truth:
                cold_recalls.append(len(set(predicted) & cold_truth) / len(cold_truth))
            returned.update(predicted)
            user_rows.append({"user_id": user_id, "truth": sorted(truth), "predicted": predicted})
        metrics[mode] = {
            "users": len(hits),
            "hit_at_k": float(np.mean(hits)),
            "recall_at_k": float(np.mean(recalls)),
            "mrr_at_k": float(np.mean(reciprocal)),
            "catalog_coverage": len(returned) / len(dataset.items),
            "cold_recall_at_k": float(np.mean(cold_recalls)) if cold_recalls else 0,
            "users_with_cold_targets": len(cold_recalls),
            "examples": user_rows[:3],
        }
    return {
        "synthetic": True,
        "scope": "Temporal synthetic demo; not production quality estimate",
        "cutoff": model.cutoff,
        "fingerprint": model.fingerprint,
        "top_k": top_k,
        "catalog_items": len(dataset.items),
        "training_users": model.training_users,
        "training_events": model.training_events,
        "future_events": len(dataset.future),
        "metrics": metrics,
    }


def main():
    settings = Settings()
    dataset = load_dataset(settings.data_directory)
    report = evaluate(dataset, fit_model(dataset))
    target = Path(__file__).resolve().parents[1] / "backend/runtime/evaluation_report.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    for mode, values in report["metrics"].items():
        print(
            f"{mode}: Hit@5={values['hit_at_k']:.3f}, Recall@5={values['recall_at_k']:.3f}, MRR@5={values['mrr_at_k']:.3f}, Coverage={values['catalog_coverage']:.3f}"
        )
    print("Đã lưu báo cáo:", target)


if __name__ == "__main__":
    main()
