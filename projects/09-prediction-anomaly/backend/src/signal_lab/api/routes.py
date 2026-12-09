import csv
import io
from typing import Literal

from fastapi import APIRouter, File, Form, Query, Request, UploadFile
from fastapi.responses import JSONResponse, Response

from signal_lab.domain.errors import AppError
from signal_lab.domain.schemas import PredictInput, ReviewInput, TrainInput
from signal_lab.providers.dataset import MAX_BYTES

router = APIRouter(prefix="/api")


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


@router.put("/runs/{run_id}/rows/{record}/review")
def review(run_id: str, record: int, data: ReviewInput, request: Request):
    return request.app.state.store.review(request.state.owner_id, run_id, record, data)


@router.get("/runs/{run_id}/export")
def export(run_id: str, request: Request, format: Literal["json", "csv"] = "json"):
    detail = request.app.state.store.detail(request.state.owner_id, run_id, include_rows=True)
    if detail["status"] != "ready":
        raise AppError("run_not_ready", "Cần model sẵn sàng để xuất kết quả.", 409)
    if format == "json":
        return JSONResponse(
            detail,
            headers={"Content-Disposition": f'attachment; filename="model-run-{run_id}.json"'},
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
            "baseline",
            "absolute_error",
            "raw_score",
            "threshold",
            "is_alert",
            "incident",
        ]
    )
    for row in detail["rows"]:
        writer.writerow(
            [
                row[key]
                for key in (
                    "record",
                    "observed_at",
                    "split",
                    "actual",
                    "predicted",
                    "baseline",
                    "absolute_error",
                    "raw_score",
                )
            ]
            + [detail["report"]["threshold"], row["is_alert"], row["incident"]]
        )
    return Response(
        output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="model-run-{run_id}.csv"'},
    )


@router.delete("/datasets/{dataset_id}", status_code=204)
def remove(dataset_id: str, request: Request):
    request.app.state.store.remove(request.state.owner_id, dataset_id)
