from signal_lab.config import BACKEND_ROOT
from signal_lab.domain.errors import AppError
from signal_lab.domain.schemas import FEATURE_INFO
from signal_lab.providers.dataset import parse_dataset
from signal_lab.providers.model import load_bundle, predict


class WorkspaceService:
    def __init__(self, store, manager):
        self.store, self.manager = store, manager

    def workspace(self, owner):
        return {
            "datasets": self.store.list(owner),
            "features": FEATURE_INFO,
            "samples": [
                {"id": "support-load", "title": "Tải hỗ trợ · 720 giờ mô phỏng"},
                {"id": "shifted-load", "title": "Tải thay đổi · kiểm khả năng khái quát"},
            ],
        }

    def sample(self, owner, name):
        names = {
            "support-load": "Tải hỗ trợ · 720 giờ mô phỏng",
            "shifted-load": "Tải thay đổi · kiểm khả năng khái quát",
        }
        if name not in names:
            raise AppError("not_found", "Không có bộ dữ liệu mẫu này.", 404)
        return self.store.add(
            owner, parse_dataset((BACKEND_ROOT / "data" / f"{name}.csv").read_bytes(), names[name])
        )

    def upload(self, owner, title, data):
        return self.store.add(owner, parse_dataset(data, title))

    def start(self, owner, dataset_id, data):
        prior = self.store.prior_run(owner, dataset_id, data)
        if prior:
            return {"run_id": prior, "duplicate": True}
        run_id, created = self.store.reserve(owner, dataset_id, data)
        if created:
            self.manager.submit(run_id)
        return {"run_id": run_id, "duplicate": not created}

    def predict(self, owner, run_id, data):
        prior = self.store.prior_prediction(owner, run_id, data)
        if prior:
            return {"prediction": prior, "duplicate": True}
        artifact, sha, report = self.store.artifact(owner, run_id)
        bundle = load_bundle(artifact, sha, report["dataset_hash"], report["sklearn_version"])
        result = {
            **predict(bundle, data.features.model_dump()),
            "artifact_hash": sha,
            "reference_test_mae": report["test"][report["selected_model"]]["mae"],
        }
        return self.store.add_prediction(owner, run_id, data, result)

    def rows(self, owner, run_id, split, mode, page):
        detail = self.store.detail(owner, run_id, include_rows=True)
        if detail["status"] != "ready":
            raise AppError("run_not_ready", "Lần huấn luyện chưa sẵn sàng.", 409)
        rows = [row for row in detail["rows"] if split == "all" or row["split"] == split]
        if mode == "alerts":
            rows = [row for row in rows if row["is_alert"]]
        elif mode == "false_positives":
            rows = [row for row in rows if row["is_alert"] and row["incident"] == 0]
        elif mode == "false_negatives":
            rows = [row for row in rows if not row["is_alert"] and row["incident"] == 1]
        reviews = {item["record"]: item for item in detail["reviews"]}
        return {
            "rows": [
                {**row, "review": reviews.get(row["record"])}
                for row in rows[(page - 1) * 25 : page * 25]
            ],
            "total": len(rows),
            "page": page,
            "page_size": 25,
            "run_id": run_id,
            "dataset_hash": detail["report"]["dataset_hash"],
            "artifact_hash": detail["artifact_hash"],
        }
