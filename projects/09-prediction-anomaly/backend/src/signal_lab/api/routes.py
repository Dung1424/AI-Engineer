import csv
import io
from typing import Literal

from fastapi import APIRouter, File, Form, Query, Request, UploadFile
from fastapi.responses import JSONResponse, Response

from signal_lab.domain.errors import AppError
from signal_lab.domain.schemas import BriefInput, PredictInput, ReviewInput, TrainInput
from signal_lab.providers.cloudflare import deterministic_ops_brief
from signal_lab.providers.dataset import MAX_BYTES

router = APIRouter(prefix="/api")

MODEL_LABELS = {
    "baseline_mean": "Baseline trung bình",
    "baseline_naive": "Baseline giờ liền trước (Naive)",
    "random_forest": "Random Forest",
    "hist_gradient_boosting": "HistGradientBoosting",
}


def _render_markdown_report(detail):
    report = detail["report"]
    selected = report["selected_model"]
    alerts = report["alert_evaluation"]["test"]
    drift = report.get("drift") or {}
    ops = deterministic_ops_brief(report)
    lines = [
        f"# Báo cáo Đánh giá Mô hình & Giám sát Bất thường (Run `{detail['id'][:8]}`)",
        "",
        f"- **Mô hình được chọn (theo Validation MAE):** {MODEL_LABELS.get(selected, selected)}",
        f"- **Engine / scikit-learn:** `{report['engine']}` / `{report['sklearn_version']}`",
        f"- **Khoảng tin cậy 90% (P10–P90):** ±{report.get('interval_half_width', 0):.2f} yêu cầu/giờ (độ bao phủ tập test: {(report.get('interval_coverage_test') or 0) * 100:.1f}%)",
        f"- **Khuyến nghị vận hành:** **{ops['verdict_label']}** — {ops['summary']}",
        "",
        "## 1. Bảng đua mô hình (Tập Test)",
        "",
        "| Ứng viên | Validation MAE | Test MAE | Test RMSE | Test R² |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for name, metric in report["test"].items():
        val_m = report["validation"][name]
        r2 = f"{metric['r2']:.3f}" if metric["r2"] is not None else "—"
        mark = " **(Chọn)**" if name == selected else ""
        lines.append(
            f"| {MODEL_LABELS.get(name, name)}{mark} | {val_m['mae']:.2f} | {metric['mae']:.2f} | {metric['rmse']:.2f} | {r2} |"
        )
    lines.extend(
        [
            "",
            "## 2. Giám sát trôi dữ liệu (Data Drift · PSI)",
            "",
            f"{drift.get('summary', '')}",
            "",
            "| Đặc trưng | PSI | Trạng thái | Median Train | Median Test |",
            "| --- | ---: | --- | ---: | ---: |",
        ]
    )
    status_vn = {"stable": "Ổn định", "moderate": "Dịch chuyển nhẹ", "drift": "Trôi mạnh (Retrain)"}
    for item in drift.get("features", []):
        lines.append(
            f"| `{item['name']}` | {item['psi']:.4f} | {status_vn.get(item['status'], item['status'])} | {item['train_median']:.3f} | {item['current_median']:.3f} |"
        )
    lines.extend(
        [
            "",
            f"## 3. Đánh giá cảnh báo bất thường (Ngưỡng đuôi {report['tail_percent']}%)",
            "",
            f"- **TP:** {alerts['tp']} · **FP (báo nhầm):** {alerts['fp']} · **FN (bỏ sót):** {alerts['fn']} · **TN:** {alerts['tn']}",
            "",
            "| Đuôi (%) | Ngưỡng | Cảnh báo | Precision | Recall | F1 | FP | FN |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in report.get("threshold_curve", []):
        p = f"{row['precision'] * 100:.1f}%" if row["precision"] is not None else "—"
        r = f"{row['recall'] * 100:.1f}%" if row["recall"] is not None else "—"
        f1 = f"{row['f1'] * 100:.1f}%" if row.get("f1") is not None else "—"
        lines.append(
            f"| {row['tail_percent']}% | {row['threshold']:.4f} | {row['alert_count']} | {p} | {r} | {f1} | {row['fp']} | {row['fn']} |"
        )
    if report.get("warnings"):
        lines.extend(["", "## 4. Cảnh báo & Lưu ý"])
        for w in report["warnings"]:
            lines.append(f"- {w}")
    return "\n".join(lines) + "\n"


@router.get("/workspace")
def workspace(request: Request):
    return request.app.state.workspace.workspace(request.state.owner_id)


@router.post("/samples/{sample_id}", status_code=201)
def sample(sample_id: str, request: Request):
    return request.app.state.workspace.sample(request.state.owner_id, sample_id)


@router.post("/datasets/upload", status_code=201)
def upload(
    request: Request,
    title: str = Form(..., min_length=1, max_length=100),
    file: UploadFile = File(...),
):
    return request.app.state.workspace.upload(
        request.state.owner_id, title, file.file.read(MAX_BYTES + 1)
    )


@router.get("/datasets/{dataset_id}")
def dataset(dataset_id: str, request: Request, page: int = Query(default=1, ge=1, le=40)):
    payload = request.app.state.store.dataset(request.state.owner_id, dataset_id)
    payload["rows"] = payload["rows"][(page - 1) * 25 : page * 25]
    return {
        "dataset": payload,
        "page": page,
        "page_size": 25,
        "runs": request.app.state.store.runs(request.state.owner_id, dataset_id),
    }


@router.post("/datasets/{dataset_id}/runs", status_code=202)
def start(dataset_id: str, data: TrainInput, request: Request):
    return request.app.state.workspace.start(request.state.owner_id, dataset_id, data)


@router.get("/runs/{run_id}")
def run(run_id: str, request: Request):
    return request.app.state.store.detail(request.state.owner_id, run_id)


@router.get("/runs/{run_id}/rows")
def rows(
    run_id: str,
    request: Request,
    split: Literal["train", "validation", "test", "all"] = "test",
    mode: Literal["all", "alerts", "false_positives", "false_negatives"] = "all",
    page: int = Query(default=1, ge=1, le=40),
):
    return request.app.state.workspace.rows(request.state.owner_id, run_id, split, mode, page)


@router.post("/runs/{run_id}/predictions", status_code=201)
def predict(run_id: str, data: PredictInput, request: Request):
    return request.app.state.workspace.predict(request.state.owner_id, run_id, data)


@router.post("/runs/{run_id}/batch-predict", status_code=200)
def batch_predict(run_id: str, request: Request, file: UploadFile = File(...)):
    return request.app.state.workspace.batch_predict(
        request.state.owner_id, run_id, file.file.read(MAX_BYTES + 1)
    )


@router.post("/runs/{run_id}/brief", status_code=200)
def brief(run_id: str, data: BriefInput, request: Request):
    return request.app.state.workspace.ops_brief(request.state.owner_id, run_id, mode=data.mode)


@router.put("/runs/{run_id}/rows/{record}/review")
def review(run_id: str, record: int, data: ReviewInput, request: Request):
    return request.app.state.store.review(request.state.owner_id, run_id, record, data)


@router.get("/runs/{run_id}/export")
def export(
    run_id: str,
    request: Request,
    format: Literal["json", "csv", "markdown"] = "json",
):
    detail = request.app.state.store.detail(request.state.owner_id, run_id, include_rows=True)
    if detail["status"] != "ready":
        raise AppError("run_not_ready", "Cần model sẵn sàng để xuất kết quả.", 409)
    if format == "json":
        return JSONResponse(
            detail,
            headers={"Content-Disposition": f'attachment; filename="model-run-{run_id}.json"'},
        )
    if format == "markdown":
        return Response(
            _render_markdown_report(detail),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="model-run-{run_id}.md"'},
        )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "record",
            "observed_at",
            "split",
            "actual",
            "predicted",
            "lower_bound",
            "upper_bound",
            "baseline",
            "absolute_error",
            "raw_score",
            "threshold",
            "is_alert",
            "severity",
            "incident",
        ]
    )
    for row in detail["rows"]:
        writer.writerow(
            [
                row.get(key)
                for key in (
                    "record",
                    "observed_at",
                    "split",
                    "actual",
                    "predicted",
                    "lower_bound",
                    "upper_bound",
                    "baseline",
                    "absolute_error",
                    "raw_score",
                )
            ]
            + [
                detail["report"]["threshold"],
                row["is_alert"],
                row.get("severity", "normal"),
                row["incident"],
            ]
        )
    return Response(
        output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="model-run-{run_id}.csv"'},
    )


@router.delete("/datasets/{dataset_id}", status_code=204)
def remove(dataset_id: str, request: Request):
    request.app.state.store.remove(request.state.owner_id, dataset_id)
