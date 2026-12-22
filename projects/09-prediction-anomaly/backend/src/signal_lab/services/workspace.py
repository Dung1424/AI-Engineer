import sklearn

from signal_lab.config import BACKEND_ROOT
from signal_lab.domain.errors import AppError
from signal_lab.domain.schemas import FEATURE_INFO
from signal_lab.providers.cloudflare import CloudflareOpsAdvisor
from signal_lab.providers.dataset import parse_batch_csv, parse_dataset
from signal_lab.providers.model import ENGINE, load_bundle, predict, predict_batch

SAMPLE_TITLES = {
    "support-load": "Tải hỗ trợ · 720 giờ ổn định",
    "shifted-load": "Tải thay đổi · kiểm tra Data Drift (PSI)",
    "flash-sale-incidents": "Flash Sale · 720 giờ có chuỗi sự cố thanh toán",
}


class WorkspaceService:
    def __init__(self, store, manager, advisor=None):
        self.store = store
        self.manager = manager
        self.advisor = advisor or CloudflareOpsAdvisor()

    def workspace(self, owner):
        return {
            "datasets": self.store.list(owner),
            "features": FEATURE_INFO,
            "samples": [{"id": key, "title": title} for key, title in SAMPLE_TITLES.items()],
            "engine": {
                "name": ENGINE,
                "sklearn_version": sklearn.__version__,
                "models": [
                    "HistGradientBoostingRegressor",
                    "RandomForestRegressor",
                    "SeasonalNaiveRegressor",
                    "IsolationForest",
                ],
                "drift_method": "PSI (Population Stability Index)",
            },
            "ai": self.advisor.status(),
        }

    def sample(self, owner, name):
        if name not in SAMPLE_TITLES:
            raise AppError("not_found", "Không có bộ dữ liệu mẫu này.", 404)
        return self.store.add(
            owner,
            parse_dataset(
                (BACKEND_ROOT / "data" / f"{name}.csv").read_bytes(), SAMPLE_TITLES[name]
            ),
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

    def batch_predict(self, owner, run_id, data):
        rows = parse_batch_csv(data)
        artifact, sha, report = self.store.artifact(owner, run_id)
        bundle = load_bundle(artifact, sha, report["dataset_hash"], report["sklearn_version"])
        result = predict_batch(bundle, rows)
        return {
            **result,
            "run_id": run_id,
            "artifact_hash": sha,
            "dataset_hash": report["dataset_hash"],
        }

    def ops_brief(self, owner, run_id, mode="auto"):
        detail = self.store.detail(owner, run_id)
        if detail["status"] != "ready" or not detail.get("report"):
            raise AppError(
                "run_not_ready", "Cần hoàn tất huấn luyện trước khi tạo khuyến nghị.", 409
            )
        return self.advisor.summarize(detail["report"], mode=mode)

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
