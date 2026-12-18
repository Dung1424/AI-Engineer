"""Đánh giá chuẩn RecSys theo mốc thời gian: Hit@5, Recall@5, MRR@5, nDCG@5, Cold-item Recall@5, Coverage và ILD."""

import json
import math
from pathlib import Path

import numpy as np
from recommendation.config import Settings
from recommendation.domain.ranking import recommend
from recommendation.providers.dataset import load_dataset
from recommendation.providers.model import fit_model


def ndcg_at_k(predicted: list, truth: set, k: int) -> float:
    dcg = sum(
        1.0 / math.log2(rank + 1)
        for rank, item_id in enumerate(predicted[:k], start=1)
        if item_id in truth
    )
    ideal_hits = min(len(truth), k)
    if ideal_hits == 0:
        return 0.0
    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    return dcg / idcg


def evaluate(dataset, model, top_k=5):
    metrics = {}
    cold_ids = {item_id for item_id, count in zip(model.ids, model.counts) if count == 0}
    configs = [
        ("popular", "popular", 1.0),
        ("content", "content", 1.0),
        ("collaborative", "collaborative", 1.0),
        ("hybrid", "hybrid", 1.0),
        ("hybrid_mmr", "hybrid", 0.78),
    ]
    for label, mode, lam in configs:
        hits, recalls, reciprocal, ndcgs, cold_recalls, ilds, returned = (
            [],
            [],
            [],
            [],
            [],
            [],
            set(),
        )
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
            result = recommend(
                model,
                dataset.items,
                states,
                mode,
                None,
                True,
                top_k,
                diversity_lambda=lam,
            )
            predicted = [item["item_id"] for item in result["results"]]
            relevant = set(predicted) & truth
            first = next(
                (position for position, item in enumerate(predicted, 1) if item in truth), None
            )
            hits.append(float(bool(relevant)))
            recalls.append(len(relevant) / len(truth))
            reciprocal.append(1 / first if first else 0.0)
            ndcgs.append(ndcg_at_k(predicted, truth, top_k))
            ilds.append(float(result.get("intra_list_diversity", 0.0)))
            cold_truth = truth & cold_ids
            if cold_truth:
                cold_recalls.append(len(set(predicted) & cold_truth) / len(cold_truth))
            returned.update(predicted)
            user_rows.append({"user_id": user_id, "truth": sorted(truth), "predicted": predicted})
        metrics[label] = {
            "users": len(hits),
            "hit_at_k": round(float(np.mean(hits)), 4),
            "recall_at_k": round(float(np.mean(recalls)), 4),
            "mrr_at_k": round(float(np.mean(reciprocal)), 4),
            "ndcg_at_k": round(float(np.mean(ndcgs)), 4),
            "catalog_coverage": round(len(returned) / len(dataset.items), 4),
            "cold_recall_at_k": round(float(np.mean(cold_recalls)), 4) if cold_recalls else 0.0,
            "intra_list_diversity": round(float(np.mean(ilds)), 4),
            "users_with_cold_targets": len(cold_recalls),
            "examples": user_rows[:3],
        }
    return {
        "synthetic": True,
        "scope": "Temporal split RecSys benchmark (Calibrated Hybrid + Cold-Item Adaptive + MMR Diversity)",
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
    print("=== ĐÁNH GIÁ OFFLINE RECSYS (TEMPORAL SPLIT, TOP-5) ===")
    for mode, values in report["metrics"].items():
        print(
            f"  {mode:14}: Hit@5={values['hit_at_k']:.3f} | Recall@5={values['recall_at_k']:.3f} | MRR@5={values['mrr_at_k']:.3f} | nDCG@5={values['ndcg_at_k']:.3f} | Cold@5={values['cold_recall_at_k']:.3f} | Cov={values['catalog_coverage']:.3f} | ILD={values['intra_list_diversity']:.3f}"
        )
    print("Đã lưu báo cáo:", target)


if __name__ == "__main__":
    main()
